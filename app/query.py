from typing import List, Dict

from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_community.llms import Ollama
from langchain.prompts import ChatPromptTemplate
from chromadb import HttpClient

from .config import settings
from .ingest import get_collection_name


def get_vector_store(document_id: str) -> Chroma:
    """
    Connect to the Chroma collection for a specific document.
    """
    embeddings = OllamaEmbeddings(model=settings.OLLAMA_MODEL)
    chroma_client = HttpClient(
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT,
    )
    collection_name = get_collection_name(document_id)

    return Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        client=chroma_client,
    )


def retrieve_chunks(document_id: str, query: str) -> List[Dict]:
    """
    Retrieve the top-k most relevant chunks for a query from Chroma.
    """
    vector_store = get_vector_store(document_id)
    docs = vector_store.similarity_search(query, k=settings.TOP_K)

    results: List[Dict] = []
    for d in docs:
        meta = d.metadata or {}
        results.append(
            {
                "content": d.page_content,
                "page_number": meta.get("page_number"),
                "chunk_id": meta.get("chunk_id"),
                "document_name": meta.get("document_name"),
            }
        )
    return results


def generate_answer(query: str, contexts: List[Dict]) -> Dict:
    """
    Run the RAG pipeline:
    1. User query -> retrieve top-k chunks
    2. Chunks + query -> send to local Ollama LLM
    3. Return answer plus source metadata
    """
    context_texts = []
    for c in contexts:
        page = c.get("page_number", "?")
        context_texts.append(f"[Page {page}] {c['content']}")

    joined_context = "\n\n".join(context_texts) if context_texts else "No context found."

    prompt_template = ChatPromptTemplate.from_template(
        """
You are an offline, privacy-preserving assistant helping a user understand a PDF document.
You must answer ONLY using the context provided. If the answer is not clearly in the context,
say that the document does not contain the requested information.

Context from the document:
{context}

User question:
{question}

Answer in a clear, concise way.
"""
    )

    prompt = prompt_template.format(context=joined_context, question=query)

    llm = Ollama(model=settings.OLLAMA_MODEL)
    answer = llm.invoke(prompt)

    return {
        "answer": answer,
        "sources": contexts,
    }


def rag_query(document_id: str, query: str) -> Dict:
    """
    High-level helper to perform a full RAG query:
    - Retrieve relevant chunks
    - Ask the LLM
    """
    contexts = retrieve_chunks(document_id, query)
    return generate_answer(query, contexts)

