from typing import List
from pydantic import BaseModel


class TranslationRequest(BaseModel):
    case_id: str
    file_id: str
    target_lang: str = "en"


class TranslationResponse(BaseModel):
    total_chunks: int
    translated_chunks: int
    failed_chunks: int
    failed_chunk_indices: List[int]
    pdf_filename: str


class TranslatedChunk(BaseModel):
    chunk_index: int
    original_text: str
    translated_text: str