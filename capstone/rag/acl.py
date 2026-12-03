"""Fail-closed document visibility checks for RAG retrieval."""
from collections.abc import Iterable

def can_read_document(user_groups: Iterable[str], document_groups: Iterable[str],
                      classification: str = "internal",
                      allowed_classifications: Iterable[str] = ("public", "internal")) -> bool:
    """A document is visible only when classification and group policy both allow it."""
    user = set(user_groups)
    required = set(document_groups)
    permitted = set(allowed_classifications)
    if classification not in permitted:
        return False
    if not required:
        return classification == "public"
    return bool(user.intersection(required))

def filter_visible(records: list[dict], user_groups: Iterable[str],
                   allowed_classifications: Iterable[str] = ("public", "internal")) -> list[dict]:
    return [
        record for record in records
        if can_read_document(
            user_groups,
            record.get("metadata", {}).get("access_groups", []),
            record.get("metadata", {}).get("classification", "internal"),
            allowed_classifications,
        )
    ]
