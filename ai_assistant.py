"""Local, explainable assistant behavior for PawPal+."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable

from pawpal_system import Owner, Scheduler, TaskConflict, TaskOccurrence


@dataclass(frozen=True, slots=True)
class CareAdvice:
    intent: str
    answer: str
    confidence: float
    evidence: tuple[str, ...]
    suggested_actions: tuple[str, ...]
    limitations: tuple[str, ...]


class CareAssistant:
    """A deterministic retrieval and planning assistant with visible evidence."""

    def classify_intent(self, question: str) -> str:
        text = question.casefold()
        if any(word in text for word in ("conflict", "overlap", "clash")):
            return "conflicts"
        if any(word in text for word in ("plan", "prepare", "today", "tomorrow", "next")):
            return "plan"
        if any(word in text for word in ("summary", "summarize", "schedule", "what")):
            return "summary"
        return "summary"

    def answer(
        self,
        question: str,
        owner: Owner,
        scheduler: Scheduler,
        window_start: datetime,
        window_end: datetime,
    ) -> CareAdvice:
        intent = self.classify_intent(question)
        occurrences = scheduler.occurrences_between(window_start, window_end)
        conflicts = scheduler.find_conflicts(window_start, window_end)
        text = question.casefold()

        mentioned_pets = [
            pet for pet in owner.pets if pet.name.casefold() in text
        ]
        if mentioned_pets:
            occurrences = [
                item for item in occurrences
                if item.task.pet in mentioned_pets
            ]
            conflicts = [
                item for item in conflicts
                if (
                    item.first.task.pet in mentioned_pets
                    or item.second.task.pet in mentioned_pets
                )
            ]

        if intent == "conflicts":
            return self._conflict_answer(conflicts)
        if intent == "plan":
            return self._plan_answer(window_start, window_end, occurrences)
        return self._summary_answer(owner, occurrences, conflicts)

    def _summary_answer(
        self,
        owner: Owner,
        occurrences: Iterable[TaskOccurrence],
        conflicts: Iterable[TaskConflict],
    ) -> CareAdvice:
        occurrence_list = list(occurrences)
        conflict_list = list(conflicts)
        pet_names = ", ".join(pet.name for pet in owner.pets)
        if occurrence_list:
            appointment_details = [
                f"{item.task.description} for {item.task.pet.name} on "
                f"{item.starts_at:%b %d at %I:%M %p}"
                for item in occurrence_list[:5]
            ]
            answer = (
                f"{len(occurrence_list)} upcoming care task(s) for "
                f"{pet_names or 'your pets'}: "
                + "; ".join(appointment_details)
            )
            if len(occurrence_list) > len(appointment_details):
                answer += f"; and {len(occurrence_list) - len(appointment_details)} more."
            else:
                answer += "."
        else:
            answer = "No upcoming care tasks were found in the selected window."
        evidence = tuple(
            f"{item.starts_at:%Y-%m-%d %H:%M}: "
            f"{item.task.description} for {item.task.pet.name}"
            for item in occurrence_list[:8]
        )
        if conflict_list:
            evidence += (f"{len(conflict_list)} schedule conflict(s) detected.",)
        return CareAdvice(
            intent="summary",
            answer=answer,
            confidence=0.95 if occurrence_list else 0.75,
            evidence=evidence or ("No matching schedule data in the selected window.",),
            suggested_actions=(
                ("Review the listed care tasks and resolve conflicts." if conflict_list
                 else "Review the upcoming schedule and add missing care tasks."),
            ),
            limitations=self._limitations(),
        )

    def _conflict_answer(
        self,
        conflicts: Iterable[TaskConflict],
    ) -> CareAdvice:
        conflict_list = list(conflicts)
        if not conflict_list:
            return CareAdvice(
                intent="conflicts",
                answer="No overlapping care tasks were found in the upcoming window.",
                confidence=0.95,
                evidence=("Conflict detector: 0 overlaps.",),
                suggested_actions=("No schedule changes are suggested.",),
                limitations=self._limitations(),
            )

        evidence = tuple(
            f"{item.first.task.description} for {item.first.task.pet.name} "
            f"overlaps {item.second.task.description} for "
            f"{item.second.task.pet.name} "
            f"on {item.first.starts_at:%Y-%m-%d %H:%M}"
            for item in conflict_list
        )
        return CareAdvice(
            intent="conflicts",
            answer=f"{len(conflict_list)} schedule conflict(s) need attention.",
            confidence=0.98,
            evidence=evidence,
            suggested_actions=(
                "Move or shorten one overlapping task.",
                "Confirm that the new time still fits your pet's care routine.",
            ),
            limitations=self._limitations(),
        )

    def _plan_answer(
        self,
        window_start: datetime,
        window_end: datetime,
        occurrences: Iterable[TaskOccurrence],
    ) -> CareAdvice:
        by_day: dict[str, list[TaskOccurrence]] = {}
        for item in occurrences:
            by_day.setdefault(item.starts_at.strftime("%Y-%m-%d"), []).append(item)

        if not by_day:
            answer = "There are no care tasks in the requested planning window."
            evidence = (
                f"No occurrences found between "
                f"{window_start:%Y-%m-%d %H:%M} and {window_end:%Y-%m-%d %H:%M}.",
            )
        else:
            earliest = min(by_day)
            ordered = sorted(by_day[earliest], key=lambda item: item.starts_at)
            answer = (
                f"The earliest planned day is {earliest}. "
                f"Start with {ordered[0].task.description} for "
                f"{ordered[0].task.pet.name}."
            )
            evidence = tuple(
                f"{day}: " + "; ".join(
                    f"{item.starts_at:%H:%M} {item.task.description}"
                    for item in sorted(items, key=lambda value: value.starts_at)
                )
                for day, items in sorted(by_day.items())[:5]
            )

        return CareAdvice(
            intent="plan",
            answer=answer,
            confidence=0.88,
            evidence=evidence,
            suggested_actions=(
                "Check that food, medication, walking, and veterinary needs are covered.",
                "Use the schedule editor to adjust any task before acting.",
            ),
            limitations=self._limitations(),
        )

    @staticmethod
    def _limitations() -> tuple[str, ...]:
        return (
            "This local assistant summarizes scheduled data; it does not verify real-world completion.",
            "It is not a veterinarian and cannot diagnose illness or prescribe medication.",
            "Always confirm urgent or medical concerns with a qualified professional.",
        )
