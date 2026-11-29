"""Run a small backend-only PawPal+ demonstration."""

import os
from datetime import datetime, timedelta

from ai_assistant import CareAssistant
from gemini_assistant import generate_gemini_explanation
from pawpal_system import Owner, Pet, Recurrence, Scheduler, Task


def main() -> None:
    owner = Owner("Jordan")
    pet = Pet("Milo", "Dog")
    owner.add_pet(pet)

    scheduler = Scheduler()
    scheduler.add_task(
        Task(
            "Morning walk",
            datetime(2026, 11, 2, 8, 0),
            pet,
            duration=timedelta(minutes=45),
            recurrence=Recurrence.DAILY,
        )
    )
    scheduler.add_task(
        Task("Vet checkup", datetime(2026, 11, 2, 10, 0), pet)
    )

    print(f"Owner: {owner.name} ({len(owner.pets)} pet)")
    print("Tasks in chronological order:")
    for task in scheduler.sorted_tasks():
        print(f"- {task.scheduled_at:%Y-%m-%d %H:%M}: {task.description} ({task.pet.name})")

    start = datetime(2026, 11, 2)
    end = start + timedelta(days=3)
    print(f"Occurrences from {start:%Y-%m-%d} through {end:%Y-%m-%d}:")
    for occurrence in scheduler.occurrences_between(start, end):
        print(f"- {occurrence.starts_at:%Y-%m-%d %H:%M}: {occurrence.task.description}")

    conflicts = scheduler.find_conflicts(start, end)
    print(f"Conflicts found: {len(conflicts)}")
    for conflict in conflicts:
        print(
            f"- {conflict.first.task.description} overlaps "
            f"{conflict.second.task.description} at {conflict.second.starts_at:%Y-%m-%d %H:%M}"
        )

    advice = CareAssistant().answer(
        "Summarize the schedule and plan conflicts",
        owner,
        scheduler,
        start,
        end,
    )
    print(f"\nCare assistant ({advice.confidence:.0%} confidence):")
    if os.getenv("GEMINI_API_KEY"):
        try:
            answer = generate_gemini_explanation(
                "Summarize the schedule and plan conflicts",
                advice.answer,
                advice.evidence,
            )
        except RuntimeError:
            answer = advice.answer
    else:
        answer = advice.answer
    print(f"- {answer}")
    for item in advice.evidence:
        print(f"- Evidence: {item}")


if __name__ == "__main__":
    main()
