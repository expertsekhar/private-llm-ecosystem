"""Transparent, heuristic answer-quality checks.

These are screening signals, not semantic proof of factuality or safety.
Use human-reviewed datasets and model-based evaluation as additional layers.
"""
import re

def citation_coverage(answer: str, source_names: list[str]) -> float:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\\s+", answer) if s.strip()]
    factual = [s for s in sentences if len(re.findall(r"\\w+", s)) >= 4]
    if not factual:
        return 1.0
    cited = sum(any(name.lower() in sentence.lower() for name in source_names)
                for sentence in factual)
    return cited / len(factual)

def lexical_context_overlap(answer: str, context: str) -> float:
    """Fraction of non-trivial answer tokens also present in context (rough heuristic)."""
    stop = {"this", "that", "with", "from", "have", "will", "your", "they", "them",
            "their", "there", "about", "which", "when", "what", "where", "were",
            "been", "being", "into", "also", "only", "than", "then", "such"}
    tokens = {t.lower() for t in re.findall(r"[A-Za-z0-9_]{3,}", answer)} - stop
    if not tokens:
        return 1.0
    context_tokens = {t.lower() for t in re.findall(r"[A-Za-z0-9_]{3,}", context)}
    return len(tokens & context_tokens) / len(tokens)

def contains_abstention(answer: str) -> bool:
    text = answer.lower()
    phrases = ("i don't know", "i do not know", "not enough information",
               "could not find", "cannot determine", "can't determine")
    return any(phrase in text for phrase in phrases)
