from typing import List, Any
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from utils.config import QDRANT_URL, SOURCE_COLLECTION
from utils.logger import logger

qdrant_client = QdrantClient(url=QDRANT_URL)


def extract_filename_and_extension(chunks: List[Any]) -> tuple[str, str]:
    """Extract original filename and extension from the first chunk's metadata.source_path"""
    if not chunks:
        return "unknown_file", "pdf"  # Default to pdf if no chunks
    
    first_chunk = chunks[0]
    metadata = first_chunk.payload.get("metadata", {})
    source_path = metadata.get("source_path", "")
    
    if source_path:
        # Extract filename from path (last part after /)
        filename_with_ext = source_path.split("/")[-1]
        
        # Split filename and extension
        if '.' in filename_with_ext:
            filename, extension = filename_with_ext.rsplit('.', 1)
            return filename, extension.lower()
        else:
            return filename_with_ext, "pdf"  # Default to pdf if no extension
    
    return "unknown_file", "pdf"  # Default to pdf if no source_path


def extract_filename_from_chunks(chunks: List[Any]) -> str:
    """Extract original filename from the first chunk's metadata.source_path"""
    filename, _ = extract_filename_and_extension(chunks)
    return filename


def fetch_all_chunks_by_file_id(file_id: str) -> List[Any]:
    logger.info(f"Fetching chunks for file_id: {file_id}")
   
    all_points = []
    offset = None
   
    while True:
        scroll_result = qdrant_client.scroll(
            collection_name=SOURCE_COLLECTION,
            scroll_filter=Filter(
                must=[
                    FieldCondition(
                        key="file_id",
                        match=MatchValue(value=file_id)
                    )
                ]
            ),
            limit=100,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )
       
        points, next_offset = scroll_result
        all_points.extend(points)
       
        if next_offset is None:
            break
       
        offset = next_offset
   
    logger.info(f"Found {len(all_points)} chunks for file_id: {file_id}")
   
    return sorted(all_points, key=lambda point: point.payload.get("chunk_index", 0))