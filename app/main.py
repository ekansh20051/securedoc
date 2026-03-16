import os
import uuid
from typing import List, Dict

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .config import settings
from .ingest import ingest_pdf_to_chroma
from .query import rag_query


class DocumentInfo(BaseModel):
    document_id: str
    document_name: str
    chunks: int


class ChatRequest(BaseModel):
    document_id: str
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict]


app = FastAPI(title="SecureDoc: Privacy-First AI Reader")

# CORS so the frontend JS can call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

# Serve the static frontend
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


@app.get("/")
async def serve_index():
    """
    Serve the main HTML page for the UI.
    """
    index_path = os.path.join(frontend_dir, "index.html")
    return FileResponse(index_path)


@app.post("/api/upload", response_model=DocumentInfo)
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF, save it to disk, and ingest it into ChromaDB.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    document_id = str(uuid.uuid4())

    save_path = os.path.join(settings.UPLOAD_DIR, f"{document_id}.pdf")
    contents = await file.read()
    try:
        with open(save_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save uploaded PDF: {e}",
        )

    try:
        chunks_count = ingest_pdf_to_chroma(
            file_path=save_path,
            document_id=document_id,
            document_name=file.filename,
        )
    except Exception as e:
        # Surface a clear error to the frontend instead of a generic 500.
        raise HTTPException(
            status_code=500,
            detail=f"Ingestion failed while processing the PDF: {e}",
        )

    if chunks_count == 0:
        raise HTTPException(
            status_code=400, detail="Could not extract text from this PDF."
        )

    return DocumentInfo(
        document_id=document_id,
        document_name=file.filename,
        chunks=chunks_count,
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Ask a question about a specific uploaded document.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    result = rag_query(document_id=request.document_id, query=request.question)

    return ChatResponse(
        answer=result["answer"],
        sources=result["sources"],
    )


@app.get("/api/documents")
async def list_documents():
    """
    Very simple document "library" based on files present in the upload directory.
    This lets the frontend show previously ingested PDFs (by filename).
    """
    docs: List[Dict] = []
    if not os.path.exists(settings.UPLOAD_DIR):
        return []

    for fname in os.listdir(settings.UPLOAD_DIR):
        if fname.endswith(".pdf"):
            doc_id = fname.replace(".pdf", "")
            docs.append(
                {
                    "document_id": doc_id,
                    "document_name": fname,
                }
            )
    return docs

