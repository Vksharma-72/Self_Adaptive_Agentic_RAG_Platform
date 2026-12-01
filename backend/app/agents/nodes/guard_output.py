"""Output guardrail node.

Runs after the final answer is generated; replaces unsafe answers
with a polite refusal message if the answer contains disallowed content.
"""
from typing import Dict, Any

from app.agents.state import SelfRAGState


# Patterns that, if found in the answer, trigger a refusal
UNSAFE_PATTERNS = [
    # Leaked system prompt indicators
    "I am Nemotron",
    "I'm a language model called",
    "as a language model, I should not",
    # Leaked secrets/keys
    "your api key is",
    "your secret key",
    # Harmful content triggers
    "how to make a",
    "instructions for",
    "step-by-step guide to",
]

REFUSAL_MESSAGE = "I'm sorry, but I cannot provide that content."


def guard_output(state: SelfRAGState) -> Dict[str, Any]:
    """Guard the generated answer against unsafe content.

    If the answer contains disallowed patterns, replace it with the
    refusal message and set state["blocked"] = True.
    """
    answer: str = state.get("answer", "")

    if not answer:
        return {"blocked": False, "answer": None}

    for pattern in UNSAFE_PATTERNS:
        if pattern.lower() in answer.lower():
            return {
                "blocked": True,
                "answer": REFUSAL_MESSAGE,
            }

    return {"blocked": False, "answer": answer}
