import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """
    Central configuration for the SecureDoc app.
    Values can be overridden via a .env file.
    """

    # LLM / embeddings
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2")

    # Chunking
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "1000"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "200"))

    # Retrieval
    TOP_K: int = int(os.getenv("TOP_K", "5"))

    # Storage paths
    # Default is relative to the /app working directory inside the container,
    # which resolves to /app/data/uploads.
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "data/uploads")

    # Chroma settings (connecting to the Chroma server container).
    # The Chroma container listens on port 8000 internally; the host may map it to 8001.
    # The app connects on the internal Docker network, so the correct port is 8000.
    CHROMA_HOST: str = os.getenv("CHROMA_HOST", "chromadb")
    CHROMA_PORT: int = int(os.getenv("CHROMA_PORT", "8000"))
    CHROMA_COLLECTION_PREFIX: str = os.getenv(
        "CHROMA_COLLECTION_PREFIX", "securedoc_collection_"
    )


settings = Settings()

