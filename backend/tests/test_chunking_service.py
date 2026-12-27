import pytest
import tiktoken

from app.services.chunking_service import (
    split_text,
    split_text_by_tokens
)


# Existing character-based chunking tests

def test_empty_text():
    assert split_text("") == []


def test_section_headings_are_preserved():
    text = (
        "Security\n\n"
        "Document retrieval filters results by user ID.\n\n"
        "Embedding Generation\n\n"
        "IntelliChat generates 384-dimensional embeddings."
    )

    chunks = split_text(text)

    assert len(chunks) == 2
    assert chunks[0].startswith("Security")
    assert chunks[1].startswith("Embedding Generation")


def test_chunk_size_limit():
    text = " ".join(
        [f"Sentence number {i} explains IntelliChat."
         for i in range(1, 16)]
    )

    chunks = split_text(
        text,
        chunk_size=150,
        chunk_overlap=70
    )

    assert all(len(chunk) <= 150 for chunk in chunks)


def test_invalid_chunk_size():
    with pytest.raises(ValueError):
        split_text("Some text", chunk_size=0)


def test_invalid_overlap():
    with pytest.raises(ValueError):
        split_text("Some text", chunk_size=100, chunk_overlap=100)


# New token-based chunking tests

def test_token_chunking_empty_text():
    assert split_text_by_tokens("") == []


def test_token_chunk_size_limit():
    text = " ".join(["IntelliChat"] * 1000)

    chunks = split_text_by_tokens(
        text,
        chunk_size=100,
        chunk_overlap=20
    )

    encoding = tiktoken.get_encoding("cl100k_base")

    assert len(chunks) > 1

    assert all(
        len(encoding.encode(chunk)) <= 100
        for chunk in chunks
    )


def test_token_chunking_overlap():
    text = " ".join(["IntelliChat"] * 500)

    chunks = split_text_by_tokens(
        text,
        chunk_size=100,
        chunk_overlap=20
    )

    encoding = tiktoken.get_encoding("cl100k_base")

    first_chunk_tokens = encoding.encode(chunks[0])
    second_chunk_tokens = encoding.encode(chunks[1])

    assert first_chunk_tokens[-20:] == second_chunk_tokens[:20]


def test_token_chunking_small_text():
    text = "IntelliChat uses PostgreSQL and pgvector."

    chunks = split_text_by_tokens(text)

    assert len(chunks) == 1
    assert chunks[0] == text


def test_token_invalid_chunk_size():
    with pytest.raises(ValueError):
        split_text_by_tokens("Some text", chunk_size=0)


def test_token_invalid_overlap():
    with pytest.raises(ValueError):
        split_text_by_tokens(
            "Some text",
            chunk_size=100,
            chunk_overlap=100
        )