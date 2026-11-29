from datetime import datetime, timedelta

from ai_assistant import CareAssistant
from pawpal_system import Owner, Pet, Recurrence, Scheduler, Task
import pytest

import gemini_assistant


def test_assistant_reports_conflicts_with_evidence() -> None:
    owner = Owner("Alex")
    pet = Pet("Pip", "Cat")
    owner.add_pet(pet)
    scheduler = Scheduler()
    scheduler.tasks.append(
        Task("Walk", datetime(2026, 5, 1, 9), pet, duration=timedelta(hours=1))
    )
    scheduler.tasks.append(
        Task("Grooming", datetime(2026, 5, 1, 9, 30), pet)
    )

    advice = CareAssistant().answer(
        "Are there any conflicts?",
        owner,
        scheduler,
        datetime(2026, 5, 1),
        datetime(2026, 5, 2),
    )

    assert advice.intent == "conflicts"
    assert "1 schedule conflict" in advice.answer
    assert advice.confidence >= 0.95
    assert any(
        "Walk for Pip overlaps Grooming for Pip" in item
        for item in advice.evidence
    )
    assert any("veterinarian" in item for item in advice.limitations)


def test_assistant_filters_by_pet_name() -> None:
    owner = Owner("Alex")
    pip = Pet("Pip", "Cat")
    mochi = Pet("Mochi", "Dog")
    owner.add_pet(pip)
    owner.add_pet(mochi)
    scheduler = Scheduler()
    scheduler.add_task(Task("Pip food", datetime(2026, 5, 1, 8), pip))
    scheduler.add_task(Task("Mochi walk", datetime(2026, 5, 1, 9), mochi))

    advice = CareAssistant().answer(
        "Summarize Pip's schedule",
        owner,
        scheduler,
        datetime(2026, 5, 1),
        datetime(2026, 5, 2),
    )

    assert "Pip food for Pip on May 01 at 08:00 AM" in advice.answer
    assert all("Pip" in item for item in advice.evidence)


def test_gemini_missing_key_fails_with_clear_fallback(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        gemini_assistant.generate_gemini_explanation(
            "Summarize the schedule",
            "There are no conflicts.",
            ("Conflict detector: 0 overlaps.",),
        )
