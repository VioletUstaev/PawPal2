"""Core domain models and scheduling logic for PawPal+."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum


class Recurrence(Enum):
    NONE = "none"
    DAILY = "daily"


@dataclass(slots=True)
class Pet:
    name: str
    species: str

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        self.species = self.species.strip()
        if not self.name:
            raise ValueError("Pet name cannot be empty.")
        if not self.species:
            raise ValueError("Pet species cannot be empty.")


@dataclass(slots=True)
class Owner:
    name: str
    pets: list[Pet] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Owner name cannot be empty.")

    def add_pet(self, pet: Pet) -> None:
        if any(existing.name.casefold() == pet.name.casefold() for existing in self.pets):
            raise ValueError(f"A pet named {pet.name!r} already belongs to this owner.")
        self.pets.append(pet)


@dataclass(frozen=True, slots=True)
class TaskOccurrence:
    task: Task
    starts_at: datetime

    @property
    def ends_at(self) -> datetime:
        return self.starts_at + self.task.duration


@dataclass(frozen=True, slots=True)
class TaskConflict:
    first: TaskOccurrence
    second: TaskOccurrence


@dataclass(slots=True)
class Task:
    description: str
    scheduled_at: datetime
    pet: Pet
    duration: timedelta = timedelta(minutes=30)
    recurrence: Recurrence = Recurrence.NONE

    def __post_init__(self) -> None:
        self.description = self.description.strip()
        if not self.description:
            raise ValueError("Task description cannot be empty.")
        if not isinstance(self.scheduled_at, datetime):
            raise TypeError("scheduled_at must be a datetime.")
        if not isinstance(self.duration, timedelta) or self.duration <= timedelta(0):
            raise ValueError("Task duration must be a positive timedelta.")
        if not isinstance(self.recurrence, Recurrence):
            raise ValueError("recurrence must be a Recurrence value.")

    def occurrences_between(
        self, start: datetime, end: datetime
    ) -> list[TaskOccurrence]:
        """Return task occurrences overlapping the half-open interval [start, end)."""
        if end <= start:
            raise ValueError("The end of the time window must be after its start.")

        if self.recurrence is Recurrence.NONE:
            candidates = [self.scheduled_at]
        else:
            elapsed = start - self.scheduled_at - self.duration
            first_day = max(0, elapsed.days + 1)
            occurrence = self.scheduled_at + timedelta(days=first_day)
            candidates = []
            while occurrence < end:
                candidates.append(occurrence)
                occurrence += timedelta(days=1)

        return [
            TaskOccurrence(self, occurrence)
            for occurrence in candidates
            if occurrence < end and occurrence + self.duration > start
        ]


@dataclass(slots=True)
class Scheduler:
    tasks: list[Task] = field(default_factory=list)

    def add_task(self, task: Task) -> None:
        if any(existing is task for existing in self.tasks):
            raise ValueError("This task is already scheduled.")
        for existing in self.tasks:
            if self._tasks_overlap(existing, task):
                raise ValueError(
                    f"{task.description!r} overlaps {existing.description!r} "
                    "in the owner's schedule."
                )
        self.tasks.append(task)

    @staticmethod
    def _tasks_overlap(first: Task, second: Task) -> bool:
        if (
            first.recurrence is Recurrence.NONE
            and second.recurrence is Recurrence.NONE
        ):
            return (
                first.scheduled_at < second.scheduled_at + second.duration
                and second.scheduled_at < first.scheduled_at + first.duration
            )

        if first.recurrence is Recurrence.DAILY and second.recurrence is Recurrence.DAILY:
            window_start = max(first.scheduled_at, second.scheduled_at)
            window_end = window_start + timedelta(days=2) + max(
                first.duration, second.duration
            )
            first_occurrences = first.occurrences_between(window_start, window_end)
            second_occurrences = second.occurrences_between(window_start, window_end)
        else:
            recurring = first if first.recurrence is Recurrence.DAILY else second
            one_time = second if recurring is first else first
            window_start = one_time.scheduled_at
            window_end = window_start + one_time.duration
            recurring_occurrences = recurring.occurrences_between(
                window_start, window_end
            )
            one_time_occurrence = TaskOccurrence(one_time, one_time.scheduled_at)
            return any(
                occurrence.starts_at < one_time_occurrence.ends_at
                and one_time_occurrence.starts_at < occurrence.ends_at
                for occurrence in recurring_occurrences
            )

        return any(
            first_occurrence.starts_at < second_occurrence.ends_at
            and second_occurrence.starts_at < first_occurrence.ends_at
            for first_occurrence in first_occurrences
            for second_occurrence in second_occurrences
        )

    def sorted_tasks(self) -> list[Task]:
        """Return tasks ordered by their first scheduled occurrence."""
        return sorted(self.tasks, key=lambda task: task.scheduled_at)

    def occurrences_between(
        self, start: datetime, end: datetime
    ) -> list[TaskOccurrence]:
        occurrences = [
            occurrence
            for task in self.tasks
            for occurrence in task.occurrences_between(start, end)
        ]
        return sorted(occurrences, key=lambda occurrence: occurrence.starts_at)

    def find_conflicts(self, start: datetime, end: datetime) -> list[TaskConflict]:
        """Find overlapping tasks across the owner's schedule within [start, end)."""
        occurrences = self.occurrences_between(start, end)
        conflicts: list[TaskConflict] = []
        for index, first in enumerate(occurrences):
            for second in occurrences[index + 1 :]:
                if second.starts_at >= first.ends_at:
                    break
                if first.task is not second.task:
                    conflicts.append(TaskConflict(first, second))
        return conflicts
