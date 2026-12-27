import tiktoken
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent)
)
from app.services.chunking_service import (
    split_text,
    split_text_by_tokens
)


text = """
IntelliChat Document Management

IntelliChat supports PDF, DOCX, and TXT document uploads. The document processing service extracts text from uploaded files. PDF extraction uses PyMuPDF, while DOCX extraction uses python-docx.

Document Chunking

After extracting text, IntelliChat divides documents into smaller chunks. The current chunk size is 500 characters, with an overlap of 100 characters. Overlapping chunks help preserve context between adjacent sections.

Embedding Generation

IntelliChat uses the sentence-transformers all-MiniLM-L6-v2 model to generate dense text embeddings. Each embedding contains 384 dimensions. These embeddings represent the semantic meaning of text.

Database Storage

PostgreSQL stores document metadata and extracted text chunks. The pgvector extension stores and searches vector embeddings. Each document is associated with its owner through a user ID.

Retrieval System

Semantic search compares query embeddings with stored embeddings using cosine distance. Keyword search uses PostgreSQL full-text search with a GIN index. Hybrid search combines semantic and keyword results using Reciprocal Rank Fusion.

Answer Generation

The RAG service retrieves relevant document chunks and passes them to Gemini. Gemini generates an answer using the retrieved context. The response includes source information identifying the documents used.

Security

Document retrieval filters results by the authenticated user's ID. This prevents users from accessing documents uploaded by other users.
"""


encoding = tiktoken.get_encoding("cl100k_base")


def calculate_metrics(name, chunks):

    character_counts = [len(chunk) for chunk in chunks]

    token_counts = [
        len(encoding.encode(chunk))
        for chunk in chunks
    ]

    print(f"\n{name}")
    print("-" * 40)

    print("Total chunks:", len(chunks))

    print(
        "Average characters:",
        round(sum(character_counts) / len(chunks), 2)
    )

    print("Maximum characters:", max(character_counts))

    print(
        "Average tokens:",
        round(sum(token_counts) / len(chunks), 2)
    )

    print("Maximum tokens:", max(token_counts))

    for index, chunk in enumerate(chunks, start=1):
        print(f"\nChunk {index}:")
        print(chunk[:150].replace("\n", " "))
        print("Characters:", len(chunk))
        print("Tokens:", len(encoding.encode(chunk)))


# Character-based chunking
character_chunks = split_text(
    text,
    chunk_size=500,
    chunk_overlap=100
)

# Token-based chunking
token_chunks = split_text_by_tokens(
    text,
    chunk_size=50,
    chunk_overlap=10
)

calculate_metrics("CHARACTER-BASED CHUNKING", character_chunks)

calculate_metrics("TOKEN-BASED CHUNKING", token_chunks)