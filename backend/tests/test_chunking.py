from app.services.chunking_service import split_text

sample_text = " ".join(
    [f"Sentence number {i} explains an important IntelliChat feature."
     for i in range(1, 16)]
)

chunks = split_text(
    text=sample_text,
    chunk_size=150,
    chunk_overlap=70
)

for index, chunk in enumerate(chunks):
    print(f"\nChunk {index + 1} ({len(chunk)} characters):")
    print(chunk)