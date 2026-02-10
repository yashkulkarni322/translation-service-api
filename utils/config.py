import os
from pathlib import Path


QDRANT_URL = os.getenv("QDRANT_URL", "http://192.168.1.13:6333")
TRANSLATION_API_URL = os.getenv("TRANSLATION_API_URL", "http://192.168.1.14:8095/translate/batch")
SOURCE_COLLECTION = os.getenv("SOURCE_COLLECTION", "pi_scout_case_docs")
BASE_OUTPUT_DIR = Path(os.getenv("BASE_OUTPUT_DIR", "/data/scout/pi-scout-data/scout-drop-dev"))

MIN_SENTENCE_LENGTH = int(os.getenv("MIN_SENTENCE_LENGTH", "5"))
SENTENCES_PER_BATCH = int(os.getenv("SENTENCES_PER_BATCH", "128"))
CONCURRENT_BATCHES = int(os.getenv("CONCURRENT_BATCHES", "2"))
MAX_SENTENCE_LENGTH = int(os.getenv("MAX_SENTENCE_LENGTH", "500"))
TRANSLATION_TIMEOUT = float(os.getenv("TRANSLATION_TIMEOUT", "120.0"))
DEFAULT_SOURCE_LANG = os.getenv("DEFAULT_SOURCE_LANG", "kn")

API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8037"))