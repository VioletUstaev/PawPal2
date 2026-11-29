"""Optional Gemini-backed wording for PawPal's deterministic schedule evidence."""

from __future__ import annotations

import os


def generate_gemini_explanation(
    question: str,
    deterministic_answer: str,
    evidence: tuple[str, ...],
) -> str:
    """Generate a short, grounded explanation or return it as an error."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set.")

    try:
        from google import genai
    except ImportError as error:
        raise RuntimeError(
            "The google-genai package is not installed."
        ) from error

    evidence_text = "\n".join(f"- {item}" for item in evidence)
    prompt = (
        "You are a pet-care schedule assistant. Use only the supplied schedule "
        "evidence. Do not diagnose, prescribe medication, or invent tasks.\n\n"
        f"User question: {question}\n"
        f"Deterministic answer: {deterministic_answer}\n"
        f"Evidence:\n{evidence_text}\n\n"
        "Write 2-4 concise sentences. Explain the answer plainly and add a "
        "reminder to review schedule changes with the owner."
    )

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=prompt,
    )
    text = getattr(response, "text", None)
    if not text or not text.strip():
        raise RuntimeError("Gemini returned no text.")
    return text.strip()
