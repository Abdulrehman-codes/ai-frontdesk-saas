"""
Simple guardrail checks applied before streaming the final response.
"""

OUT_OF_SCOPE_PHRASES = [
    "I don't know",
    "As an AI",
    "I cannot provide",
]

HALLUCINATION_SIGNALS = [
    "I think the price is",
    "I believe the hours are",
    "probably around",
]


def check_response(response: str) -> dict:
    issues = []
    for phrase in HALLUCINATION_SIGNALS:
        if phrase.lower() in response.lower():
            issues.append(f"Possible hallucination signal: '{phrase}'")
    return {"issues": issues, "passed": len(issues) == 0}
