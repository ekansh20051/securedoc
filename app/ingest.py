import os
from typing import List, Dict

import pdfplumber
from langchain_community.embeddings import OllamaEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from chromadb import HttpClient

from .config import settings


def load_pdf_pages(file_path: str) -> List[Dict]:
    """
    Load a PDF and return a list of page dicts with text and page number.
    """
    pages = []
    with pdfplumber.open(file_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append({"page_number": i, "text": text})
    return pages


def chunk_pdf(file_path: str) -> List[Dict]:
    """
    Convert PDF pages into smaller overlapping text chunks suitable for embeddings.
    Keeps track of which page each chunk came from.
    """
    pages = load_pdf_pages(file_path)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        length_function=len,
    )

    chunks: List[Dict] = []
    for page in pages:
        page_text = page["text"]
        page_number = page["page_number"]
        pieces = splitter.split_text(page_text)
        for idx, piece in enumerate(pieces):
            chunks.append(
                {
                    "content": piece,
                    "page_number": page_number,
                    "chunk_id": f"page_{page_number}_chunk_{idx}",
                }
            )
    return chunks


def get_collection_name(document_id: str) -> str:
    """
    Build a Chroma collection name for a given document ID.
    """
    return f"{settings.CHROMA_COLLECTION_PREFIX}{document_id}"


def ingest_pdf_to_chroma(file_path: str, document_id: str, document_name: str) -> int:
    """
    Full ingestion pipeline:
    1. PDF -> chunks
    2. Chunks -> embeddings (local Ollama embeddings)
    3. Embeddings -> stored in ChromaDB (remote Chroma server)

    Returns:
        Number of chunks stored.
    """
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    chunks = chunk_pdf(file_path)
    if not chunks:
        return 0

    texts = [c["content"] for c in chunks]
    metadatas = [
        {
            "page_number": c["page_number"],
            "chunk_id": c["chunk_id"],
            "document_id": document_id,
            "document_name": document_name,
        }
        for c in chunks
    ]

    embeddings = OllamaEmbeddings(model=settings.OLLAMA_MODEL)

    # Use Chroma in client/server mode via HTTP
    collection_name = get_collection_name(document_id)

    # Connect to the Chroma server running in its own Docker container
    chroma_client = HttpClient(
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT,
    )

    Chroma.from_texts(
        texts=texts,
        embedding=embeddings,
        metadatas=metadatas,
        collection_name=collection_name,
        client=chroma_client,
    )

    return len(chunks)

