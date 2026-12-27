import re
from langchain_text_splitters import RecursiveCharacterTextSplitter
import tiktoken

def is_heading(paragraph: str) -> bool:
    """
    Identify short, standalone headings.
    """

    paragraph = paragraph.strip()

    if not paragraph or len(paragraph) > 100:
        return False

    if re.search(r"[.!?]$", paragraph):
        return False

    return True


def split_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 100
) -> list[str]:

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "Overlap must be non-negative and smaller than chunk size."
        )

    text = text.strip()

    if not text:
        return []

    # Step 1: Separate paragraphs.
    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", text)
        if paragraph.strip()
    ]

    # Step 2: Group headings with their content.
    sections = []
    current_section = []

    for paragraph in paragraphs:

        if is_heading(paragraph):

            if current_section:
                sections.append("\n\n".join(current_section))

            current_section = [paragraph]

        else:
            current_section.append(paragraph)

    if current_section:
        sections.append("\n\n".join(current_section))

    # Step 3: Split oversized sections.
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        keep_separator="end"
    )

    chunks = []

    for section in sections:
        chunks.extend(splitter.split_text(section))

    return chunks

def split_text_by_tokens(
    text: str,
    chunk_size: int = 300,
    chunk_overlap: int = 50,
    encoding_name: str = "cl100k_base"
) -> list[str]:
    """
    Split text into chunks based on token count.
    """

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "Overlap must be non-negative and smaller than chunk size."
        )

    text = text.strip()

    if not text:
        return []

    encoding = tiktoken.get_encoding(encoding_name)

    tokens = encoding.encode(text)

    chunks = []

    start = 0

    while start < len(tokens):

        end = min(start + chunk_size, len(tokens))

        chunk_tokens = tokens[start:end]

        chunk_text = encoding.decode(chunk_tokens)

        if chunk_text.strip():
            chunks.append(chunk_text)

        if end == len(tokens):
            break

        start = end - chunk_overlap

    return chunks