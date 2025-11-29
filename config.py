from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # Model Configuration
    MODEL_PATH: str = "google/gemma-3-1b-it"  # Hugging Face model repository
    MODEL_CACHE_DIR: str = "/root/.cache/huggingface"  # Cache directory for Docker
    USE_GPU: bool = True
    HF_TOKEN: str  # Mandatory for gated models like Gemma
    EMBEDDING_MODEL_NAME: str = (
        "BAAI/bge-small-en-v1.5"  # Embedding model for HuggingFaceEmbedding
    )
    # Generation Parameters
    MAX_NEW_TOKENS: int = 512
    MAX_NEW_TOKENS_ANALYSIS: int = 512
    MAX_NEW_TOKENS_PROFILE_SUMMARY: int = 200
    MAX_NEW_TOKENS_FULL_CV: int = 2048
    MAX_NEW_TOKENS_FULL_SECTION: int = 512
    MAX_NEW_TOKENS_LLAMA: int = 512
    TEMPERATURE: float = 0.1
    TOP_P: float = 0.9
    MAX_INPUT_LENGTH: int = 2048
    # Text Processing
    CHUNK_SIZE: int = 800  # General chunk size (legacy, for backward compatibility)
    CHUNK_OVERLAP: int = 100  # General chunk overlap (legacy)
    CHUNK_SIZE_LLAMAINDEX: int = 1024  # For LlamaIndex chunking
    CHUNK_OVERLAP_LLAMAINDEX: int = 200  # For LlamaIndex chunking
    CHUNK_SIZE_TEXT_SPLITTER: int = 1000  # For RecursiveCharacterTextSplitter
    CHUNK_OVERLAP_TEXT_SPLITTER: int = 200  # For RecursiveCharacterTextSplitter
    QUANTIZATION: str = "none"
    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    DEBUG: bool = False
    LANGSMITH_TRACING: bool = True
    LANGSMITH_API_KEY: Optional[str] = None
    LANGSMITH_PROJECT: str = "cv-builder"
    LANGSMITH_ENDPOINT: str = "https://api.smith.langchain.com"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

from huggingface_hub import login

# Authenticate with Hugging Face
if settings.HF_TOKEN:
    login(settings.HF_TOKEN)
else:
    raise ValueError("HF_TOKEN is required for accessing gated models on Hugging Face")
