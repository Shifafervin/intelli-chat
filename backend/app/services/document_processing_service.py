import json
from pathlib import Path
import pymupdf
from docx import Document as DocxDocument


def extract_text(file_path: str, file_type: str) -> str:
    """
    Extract text from PDF, DOCX, TXT, Markdown and JSON documents.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("Document file not found.")

    file_type = file_type.lower().lstrip(".")

    if file_type == "pdf":

        text_parts = []

        with pymupdf.open(path) as pdf:
            for page in pdf:
                text_parts.append(page.get_text())

        extracted_text = "\n".join(text_parts)

    elif file_type == "docx":

        document = DocxDocument(path)

        extracted_text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

    elif file_type in {"txt", "md"}:

        extracted_text = path.read_text(
            encoding="utf-8-sig"
        )

    elif file_type == "json":

        with path.open("r", encoding="utf-8-sig") as json_file:
            data = json.load(json_file)

        extracted_text = json.dumps(
            data,
            indent=2,
            ensure_ascii=False
        )

    else:
        raise ValueError("Unsupported document format.")

    extracted_text = extracted_text.strip()

    if not extracted_text:
        raise ValueError(
            "No extractable text found in the document."
        )

    return extracted_text