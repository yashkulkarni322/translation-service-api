import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
import uvicorn
from schemas.models import TranslationRequest, TranslationResponse
from services.qdrant_service import fetch_all_chunks_by_file_id, extract_filename_and_extension
from services.translation_service import translate_all_chunks
from services.pdf_service import create_translated_file, generate_translated_filename
from utils.config import BASE_OUTPUT_DIR
from utils.logger import logger

app = FastAPI()


@app.post("/translate")
def translate_file_chunks(request: TranslationRequest):
    try:
        logger.info(f"\n{'='*80}")
        logger.info(f"New translation request")
        logger.info(f"   Case ID: {request.case_id}")
        logger.info(f"   File ID: {request.file_id}")
        logger.info(f"   Target Language: {request.target_lang}")
        logger.info(f"{'='*80}\n")
       
        chunks = fetch_all_chunks_by_file_id(request.file_id)
       
        if not chunks:
            logger.warning(f"No chunks found for file_id: {request.file_id}")
            raise HTTPException(status_code=404, detail="No chunks found for the given file_id")
       
        # Extract original filename and extension from chunks metadata
        original_filename, file_extension = extract_filename_and_extension(chunks)
        logger.info(f"Extracted original filename: {original_filename}")
        logger.info(f"Detected file extension: {file_extension}")
       
        total_chunks = len(chunks)
       
        translated_chunks, failed_indices = translate_all_chunks(chunks, request.target_lang)
       
        file_path = create_translated_file(
            request.case_id,
            request.file_id,
            original_filename,
            file_extension,
            request.target_lang,
            translated_chunks
        )
       
        logger.info(f"\n{'='*80}")
        logger.info(f"Translation Summary:")
        logger.info(f"   Total chunks: {total_chunks}")
        logger.info(f"   Translated: {len(translated_chunks)}")
        logger.info(f"   Failed: {len(failed_indices)}")
        if failed_indices:
            logger.warning(f"   Failed indices: {failed_indices}")
        logger.info(f"{'='*80}\n")
       
        filename = generate_translated_filename(original_filename, file_extension)
        file_full_path = Path(file_path)
       
        if not file_full_path.exists():
            logger.error(f"File not found: {file_full_path}")
            raise HTTPException(status_code=500, detail="File was created but not found")
       
        logger.info(f"Returning {file_extension.upper()} file: {filename}")
        
        # Set appropriate media type based on file extension
        media_type = 'text/plain' if file_extension == 'txt' else 'application/pdf'
       
        return FileResponse(
            path=str(file_full_path),
            filename=filename,
            media_type=media_type,
            headers={
                "X-Total-Chunks": str(total_chunks),
                "X-Translated-Chunks": str(len(translated_chunks)),
                "X-Failed-Chunks": str(len(failed_indices)),
                "X-File-Extension": file_extension,
            }
        )
       
    except HTTPException:
        raise
    except Exception as error:
        logger.error(f"Unexpected error: {str(error)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Translation failed: {str(error)}")


@app.get("/health")
def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    api_host = os.getenv("API_HOST", "0.0.0.0")
    api_port = int(os.getenv("API_PORT", "8037"))
    
    uvicorn.run(app, host=api_host, port=api_port)