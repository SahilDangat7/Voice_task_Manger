import re
from typing import List, Dict

def clean_text(text: str) -> str:
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n[ \t]+', '\n', text)
    return text.strip()

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[Dict]:
    text = clean_text(text)
    paragraphs = text.split('\n\n')

    chunks = []
    current_chunk = ""
    current_start = 0
    char_pos = 0
    chunk_index = 0

    for para in paragraphs:
        para = para.strip()
        if not para:
            char_pos += 2
            continue

        if len(current_chunk) + len(para) + 2 <= chunk_size:
            current_chunk += ("\n\n" if current_chunk else "") + para
        else:
            if current_chunk.strip():
                chunks.append({
                    "text": current_chunk.strip(),
                    "chunk_index": chunk_index,
                    "char_start": current_start,
                    "char_end": current_start + len(current_chunk),
                    "word_count": len(current_chunk.split()),
                })
                chunk_index += 1

                words = current_chunk.split()
                overlap_words = words[-overlap:] if len(words) > overlap else words
                current_chunk = " ".join(overlap_words) + "\n\n" + para
                current_start = char_pos - len(" ".join(overlap_words))

            else:
                current_chunk = para
                current_start = char_pos

        char_pos += len(para) + 2

    if current_chunk.strip():
        chunks.append({
            "text": current_chunk.strip(),
            "chunk_index": chunk_index,
            "char_start": current_start,
            "char_end": current_start + len(current_chunk),
            "word_count": len(current_chunk.split()),
        })
    return chunks

def chunk_by_sentences(text: str, max_sentences: int = 5, overlap: int = 1) -> List[Dict]:
    text = clean_text(text)
    sentences = re.split(r'(?<=[.!?])\s+', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    chunks = []
    i = 0
    chunk_index = 0

    while i < len(sentences):
        chunk_sentences = sentences[i:i + max_sentences]
        chunk_text_val = " ".join(chunk_sentences)
        chunks.append({
            "text": chunk_text_val,
            "chunk_index": chunk_index,
            "sentence_start": i,
            "sentence_end": i + len(chunk_sentences),
            "word_count": len(chunk_text_val.split()),
        })
        chunk_index += 1
        i += max_sentences - overlap

    return chunks

