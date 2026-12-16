from typing import List, Tuple

KEYWORDS = {
    "change": [
        "change", "changed", "difference", "differ", "before", "after", "grown", "growth",
        "increase", "decrease", "expansion", "expanded", "shrunk", "shrink", "loss",
        "gained", "compare", "between",
    ],
    "caption": ["describe", "caption", "summarize", "summary", "overview", "what is in"],
    "extraction": [
        "extract", "segment", "built-up", "built up", "water body", "water bodies",
        "mask", "delineate", "map the",
    ],
    "vqa": ["how many", "count", "is there", "are there", "what", "which", "where", "does", "present"],
}


def classify(question: str, modalities: List[str]) -> Tuple[str, float]:
    text = question.lower()
    scores = {task: sum(1 for word in words if word in text) for task, words in KEYWORDS.items()}
    if len(modalities) == 2:
        if set(modalities) == {"optical", "sar"}:
            scores["extraction"] += 1
        elif modalities[0] == modalities[1]:
            scores["change"] += 1
    total = sum(scores.values())
    if total == 0:
        return "vqa", 0.5
    task = max(scores, key=scores.get)
    share = scores[task] / total
    strength = min(1.0, 0.6 + 0.2 * scores[task])
    return task, round(share * strength, 2)
