from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import httpx
import re
from langdetect import detect, LangDetectException
from utils.config import (
    TRANSLATION_API_URL,
    MIN_SENTENCE_LENGTH,
    SENTENCES_PER_BATCH,
    CONCURRENT_BATCHES,
    MAX_SENTENCE_LENGTH,
    TRANSLATION_TIMEOUT,
    DEFAULT_SOURCE_LANG
)
from schemas.models import TranslatedChunk
from utils.logger import logger


def detect_language(text: str) -> str:
    try:
        detected_lang = detect(text)
        logger.info(f"Detected language: {detected_lang}")
        return detected_lang
    except LangDetectException:
        logger.warning(f"Language detection failed, defaulting to {DEFAULT_SOURCE_LANG}")
        return DEFAULT_SOURCE_LANG


def split_into_sentences(text: str) -> List[str]:
    logger.info(f"Splitting text into sentences (length: {len(text)} chars)")
    sentences = re.split(r'[।.]\s*|\n+', text)
    filtered = [s.strip() for s in sentences if s.strip() and len(s.strip()) > MIN_SENTENCE_LENGTH]
    logger.info(f"Found {len(filtered)} valid sentences")
    return filtered


def call_batch_translation_api(texts: List[str], source_lang: str, target_lang: str) -> List[str]:
    payload = {
        "texts": texts,
        "source_lang": source_lang,
        "target_lang": target_lang,
    }
   
    logger.info(f"Sending {len(texts)} sentences to translation API (source: {source_lang})")
    for idx, text in enumerate(texts, 1):
        logger.info(f"   Input {idx}: '{text[:100]}...'")
   
    with httpx.Client(timeout=TRANSLATION_TIMEOUT) as client:
        response = client.post(TRANSLATION_API_URL, json=payload)
       
        if response.status_code != 200:
            logger.error(f"API error {response.status_code}: {response.text}")
            response.raise_for_status()
       
        result = response.json()
        logger.info(f"API Response: total_count={result.get('total_count')}, time={result.get('total_time_ms')}ms")
       
        translations = [item["translated_text"] for item in result["translations"]]
       
        logger.info(f"Received {len(translations)} translations")
        for idx, trans in enumerate(translations, 1):
            logger.info(f"   Output {idx}: '{trans[:100]}...'")
       
        return translations


def translate_chunk_text(text: str, target_lang: str, chunk_index: int) -> str:
    logger.info(f"Translating chunk {chunk_index} (text length: {len(text)} chars)")
    logger.info(f"Original text preview: '{text[:200]}...'")
   
    sentences = split_into_sentences(text)
   
    if not sentences:
        logger.warning(f"Chunk {chunk_index} has no valid sentences")
        return "[Empty content]"
   
    detected_lang = detect_language(sentences[0])
   
    if detected_lang == target_lang:
        logger.info(f"Chunk {chunk_index} already in target language ({target_lang}), skipping translation")
        return " ".join(sentences)
   
    truncated_sentences = [
        s[:MAX_SENTENCE_LENGTH] if len(s) > MAX_SENTENCE_LENGTH else s
        for s in sentences
    ]
    truncated_count = sum(1 for s in sentences if len(s) > MAX_SENTENCE_LENGTH)
    if truncated_count > 0:
        logger.warning(f"Truncated {truncated_count} long sentences in chunk {chunk_index}")
   
    batches = []
    for i in range(0, len(truncated_sentences), SENTENCES_PER_BATCH):
        batches.append(truncated_sentences[i:i + SENTENCES_PER_BATCH])
   
    total_batches = len(batches)
    logger.info(f"Chunk {chunk_index}: {len(sentences)} sentences -> {total_batches} batches of up to {SENTENCES_PER_BATCH}")
   
    translated_sentences = [None] * total_batches
   
    for start in range(0, total_batches, CONCURRENT_BATCHES):
        concurrent_batch_slice = list(range(start, min(start + CONCURRENT_BATCHES, total_batches)))
        logger.info(f"Chunk {chunk_index} - Sending batches {[b+1 for b in concurrent_batch_slice]}/{total_batches} concurrently")
       
        with ThreadPoolExecutor(max_workers=CONCURRENT_BATCHES) as executor:
            future_to_idx = {}
            for batch_idx in concurrent_batch_slice:
                future = executor.submit(
                    call_batch_translation_api,
                    batches[batch_idx],
                    detected_lang,
                    target_lang
                )
                future_to_idx[future] = batch_idx
           
            for future in as_completed(future_to_idx):
                batch_idx = future_to_idx[future]
                batch_num = batch_idx + 1
                try:
                    translations = future.result()
                    if len(translations) != len(batches[batch_idx]):
                        logger.error(f"Batch {batch_num}: sent {len(batches[batch_idx])}, got {len(translations)}")
                        translated_sentences[batch_idx] = ["[Translation error]" for _ in batches[batch_idx]]
                    else:
                        translated_sentences[batch_idx] = translations
                        logger.info(f"Batch {batch_num}/{total_batches} translated successfully")
                except Exception as error:
                    logger.error(f"Batch {batch_num} failed: {str(error)}")
                    translated_sentences[batch_idx] = ["[Translation failed]" for _ in batches[batch_idx]]
   
    all_translations = []
    for batch_result in translated_sentences:
        all_translations.extend(batch_result)
   
    final_text = " ".join(all_translations)
    logger.info(f"Chunk {chunk_index} translation complete (result: {len(final_text)} chars)")
    logger.info(f"Final translated text: '{final_text[:200]}...'")
   
    return final_text


def translate_chunk(point: Any, target_lang: str, chunk_num: int, total_chunks: int) -> Dict[str, Any]:
    chunk_index = point.payload.get("chunk_index")
    page_content = point.payload.get("page_content", "")
   
    logger.info(f"\n{'='*80}")
    logger.info(f"Processing chunk {chunk_num}/{total_chunks} (index: {chunk_index})")
    logger.info(f"{'='*80}")
   
    try:
        translated_text = translate_chunk_text(page_content, target_lang, chunk_index)
        logger.info(f"Chunk {chunk_num}/{total_chunks} completed successfully")
        logger.info(f"Text to be written to PDF: '{translated_text[:200]}...'")
       
        return {
            "chunk_index": chunk_index,
            "translated_chunk": TranslatedChunk(
                chunk_index=chunk_index,
                original_text=page_content,
                translated_text=translated_text
            ),
            "success": True
        }
       
    except Exception as error:
        logger.error(f"Chunk {chunk_num}/{total_chunks} (index {chunk_index}) failed: {str(error)}")
       
        return {
            "chunk_index": chunk_index,
            "translated_chunk": None,
            "success": False
        }


def translate_all_chunks(chunks: List[Any], target_lang: str) -> tuple[List[TranslatedChunk], List[int]]:
    total_chunks = len(chunks)
    logger.info(f"\n{'='*80}")
    logger.info(f"Starting translation of {total_chunks} chunks")
    logger.info(f"{'='*80}\n")
   
    translated_chunks = []
    failed_indices = []
   
    for idx, point in enumerate(chunks, 1):
        result = translate_chunk(point, target_lang, idx, total_chunks)
       
        if result["success"]:
            translated_chunks.append(result["translated_chunk"])
        else:
            failed_indices.append(result["chunk_index"])
   
    translated_chunks.sort(key=lambda chunk: chunk.chunk_index)
   
    logger.info(f"\n{'='*80}")
    logger.info(f"Translation complete: {len(translated_chunks)}/{total_chunks} successful, {len(failed_indices)} failed")
    logger.info(f"{'='*80}\n")
   
    return translated_chunks, failed_indices