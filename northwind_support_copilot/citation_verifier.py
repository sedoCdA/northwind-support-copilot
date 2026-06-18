import re
from typing import List, Dict, Any

class CitationVerifier:
    """
    Verifies citations in LLM responses and calculates confidence based on
    citation coverage and structural checks.
    """
    def __init__(self):
        # Regex to find citations like [filename.pdf]
        self.citation_pattern = re.compile(r'\[([^\]]+\.pdf)\]')
        
        self.uncertainty_phrases = [
            "i don't have", "i don't know", "not sure", "unclear", 
            "[uncertain]", "cannot find", "no information", 
            "does not mention", "does not state"
        ]

    def verify(self, answer_text: str, retrieved_sources: List[str]) -> Dict[str, Any]:
        """
        Extract citations, verify them against retrieved sources, and compute confidence.
        """
        # Extract all citations mentioned in the text
        extracted_citations = self.citation_pattern.findall(answer_text)
        
        # Unique valid citations
        valid_citations = list(set([c for c in extracted_citations if c in retrieved_sources]))
        invalid_citations = list(set([c for c in extracted_citations if c not in retrieved_sources]))
        
        # Check for uncertainty
        contains_uncertainty = any(phrase in answer_text.lower() for phrase in self.uncertainty_phrases)
        
        # Calculate coverage (rough heuristic: how many sentences have citations?)
        sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', answer_text) if s.strip()]
        if not sentences:
            coverage = 0.0
        else:
            cited_sentences = sum(1 for s in sentences if self.citation_pattern.search(s))
            coverage = cited_sentences / len(sentences)
            
        # Confidence logic
        confidence = 0.5  # Base confidence
        
        if contains_uncertainty:
            confidence = 0.4
        elif invalid_citations:
            # Hallucinated a source that wasn't retrieved
            confidence = 0.3
        elif valid_citations:
            if coverage >= 0.5:
                confidence = 0.9  # High coverage of valid citations
            else:
                confidence = 0.7  # Partial coverage
        else:
            # No citations at all
            confidence = 0.4
            
        return {
            "valid_citations": valid_citations,
            "invalid_citations": invalid_citations,
            "contains_uncertainty": contains_uncertainty,
            "coverage": coverage,
            "confidence": confidence
        }
