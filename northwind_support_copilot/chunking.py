import re
from typing import List

class RecursiveChunker:
    """
    Splits text recursively: paragraphs -> sentences -> words.
    Attempts to keep chunks around a target size (in words), with overlap.
    Preserves recent section headers.
    """
    def __init__(self, target_words=150, overlap_words=50):
        self.target_words = target_words
        self.overlap_words = overlap_words
        
    def _split_into_paragraphs(self, text: str) -> List[str]:
        return [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
        
    def _split_into_sentences(self, text: str) -> List[str]:
        # Simple sentence splitter
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
        
    def chunk(self, text: str) -> List[str]:
        paragraphs = self._split_into_paragraphs(text)
        
        chunks = []
        current_chunk_words = []
        
        # Simple heuristic to track headers: all caps or short lines
        current_header = ""
        
        for p in paragraphs:
            if len(p.split()) < 10 and (p.isupper() or p.endswith(':')):
                current_header = p
                continue
                
            sentences = self._split_into_sentences(p)
            for s in sentences:
                words = s.split()
                if not words:
                    continue
                    
                # If adding this sentence exceeds target significantly, finish the current chunk
                if len(current_chunk_words) + len(words) > self.target_words and len(current_chunk_words) > 0:
                    chunk_text = " ".join(current_chunk_words)
                    if current_header and not chunk_text.startswith(current_header):
                        chunk_text = f"{current_header}\n{chunk_text}"
                    chunks.append(chunk_text)
                    
                    # Keep overlap
                    overlap_point = max(0, len(current_chunk_words) - self.overlap_words)
                    current_chunk_words = current_chunk_words[overlap_point:]
                
                current_chunk_words.extend(words)
        
        if current_chunk_words:
            chunk_text = " ".join(current_chunk_words)
            if current_header and not chunk_text.startswith(current_header):
                chunk_text = f"{current_header}\n{chunk_text}"
            chunks.append(chunk_text)
            
        # Filter out very short chunks
        valid_chunks = [c for c in chunks if len(c) > 20]
        return valid_chunks
