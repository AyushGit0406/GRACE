import json
import re
import httpx
from app.core.config import settings

# Relations that are too vague to be useful in a knowledge graph
BLOCKLIST_RELATIONS = {
    "is", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did",
    "a", "an", "the",
}

# Patterns to detect noise lines in documents (page numbers, QR codes, etc.)
NOISE_PATTERNS = [
    r"^\d+$",                    # pure page numbers: "12", "45"
    r"^page\s+\d+",              # "Page 3"
    r"^\s*[\|│]\s*$",            # table separator lines
    r"^[^a-zA-Z]{10,}$",        # lines with no letters (symbols, QR artifacts)
    r"^(fig|figure|table)\s*\d", # figure/table labels without content
]


def clean_text_for_kg(text: str) -> str:
    """
    Remove noise from document text before triple extraction.
    Skips page numbers, QR artifacts, symbol-only lines, and very short lines.
    """
    lines = text.split("\n")
    clean_lines = []

    for line in lines:
        stripped = line.strip()

        # Skip empty lines
        if not stripped:
            continue

        # Skip very short lines (likely headers, page numbers, artifacts)
        if len(stripped) < 20:
            continue

        # Skip lines matching noise patterns
        is_noise = any(re.match(pattern, stripped, re.IGNORECASE) for pattern in NOISE_PATTERNS)
        if is_noise:
            continue

        # Skip lines where less than 40% of characters are letters
        # (catches symbol-heavy lines from QR codes, tables, etc.)
        letter_ratio = sum(c.isalpha() for c in stripped) / len(stripped)
        if letter_ratio < 0.4:
            continue

        clean_lines.append(stripped)

    return " ".join(clean_lines)


def extract_triples(text: str) -> list[dict]:
    """
    Use the LLM to extract factual triples from text.
    Returns a list of {subject, relation, object} dicts.
    Filters out vague or low-quality triples.
    """
    # Clean the text first
    clean = clean_text_for_kg(text)

    # Limit to first 2000 chars per chunk to avoid overloading the model
    # Triple extraction is called per chunk, not the whole document at once
    clean = clean[:2000]

    if not clean:
        return []

    prompt = f"""Extract factual knowledge triples from the text below.

Rules:
- Subject and object must be specific named entities, concepts, or noun phrases. Never use pronouns (he, she, it, they).
- Relation must be a concrete verb phrase (causes, increases, produced_by, contradicts, located_in, etc.). Never use just "is" or "has".
- Only extract triples that are directly stated in the text. Do not infer.
- Output a JSON array only. No explanation, no markdown, no extra text.

Example output:
[{{"subject": "Vitamin D", "relation": "prevents", "object": "rickets"}}, {{"subject": "Amazon", "relation": "founded_in", "object": "1994"}}]

Text:
{clean}

Output:"""

    try:
        response = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0},  # deterministic extraction
            },
            timeout=120,
        )
        raw = response.json().get("response", "").strip()

        # Parse JSON — strip markdown fences if the model added them
        raw = re.sub(r"```json|```", "", raw).strip()
        triples = json.loads(raw)

        # Filter out vague triples
        filtered = []
        for t in triples:
            subj = t.get("subject", "").strip()
            rel = t.get("relation", "").strip().lower()
            obj = t.get("object", "").strip()

            # Must have all three fields
            if not subj or not rel or not obj:
                continue

            # Subject and object must be meaningful (more than 2 chars)
            if len(subj) < 3 or len(obj) < 3:
                continue

            # Relation must not be in the blocklist
            if rel in BLOCKLIST_RELATIONS:
                continue

            filtered.append({
                "subject": subj,
                "relation": rel,
                "object": obj,
            })

        return filtered

    except Exception as e:
        print(f"Triple extraction error: {e}")
        return []