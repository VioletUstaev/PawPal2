from datetime import datetime, timedelta

import pytest

from pawpal_system import Owner, Pet, Recurrence, Scheduler, Task


@pytest.fixture
def pet() -> Pet:
    owner = Owner("Alex")
    companion = Pet("Pip", "Cat")
    owner.add_pet(companion)
    return companion


def test_tasks_are_sorted_chronologically(pet: Pet) -> None:
    scheduler = Scheduler()
    late = Task("Dinner", datetime(2026, 5, 1, 18), pet)
    early = Task("Breakfast", datetime(2026, 5, 1, 8), pet)
    scheduler.add_task(late)
    scheduler.add_task(early)

    assert scheduler.sorted_tasks() == [early, late]


def test_daily_recurrence_includes_each_day_in_window(pet: Pet) -> None:
    scheduler = Scheduler()
    task = Task(
        "Medication",
        datetime(2026, 5, 1, 9),
        pet,
        recurrence=Recurrence.DAILY,
    )
    scheduler.add_task(task)

    occurrences = scheduler.occurrences_between(
        datetime(2026, 5, 2), datetime(2026, 5, 5)
    )

    assert [item.starts_at for item in occurrences] == [
        datetime(2026, 5, 2, 9),
        datetime(2026, 5, 3, 9),
        datetime(2026, 5, 4, 9),
    ]


def test_daily_recurrence_includes_occurrence_overlapping_window_start(
    pet: Pet,
) -> None:
    task = Task(
        "Overnight care",
        datetime(2026, 5, 1, 23),
        pet,
        duration=timedelta(hours=2),
        recurrence=Recurrence.DAILY,
    )

    occurrences = task.occurrences_between(
        datetime(2026, 5, 2), datetime(2026, 5, 3)
    )

    assert [item.starts_at for item in occurrences] == [
        datetime(2026, 5, 1, 23),
        datetime(2026, 5, 2, 23),
    ]


def test_conflicts_detected_for_overlapping_tasks_across_pets(pet: Pet) -> None:
    other_pet = Pet("Mochi", "Dog")
    scheduler = Scheduler()
    walk = Task(
        "Walk",
        datetime(2026, 5, 1, 9),
        pet,
        duration=timedelta(minutes=60),
        recurrence=Recurrence.DAILY,
    )
    grooming = Task(
        "Grooming",
        datetime(2026, 5, 2, 9, 30),
        other_pet,
        duration=timedelta(minutes=30),
    )
    scheduler.tasks.extend((walk, grooming))

    conflicts = scheduler.find_conflicts(
        datetime(2026, 5, 2), datetime(2026, 5, 3)
    )

    assert len(conflicts) == 1
    assert conflicts[0].first.task.description == "Walk"
    assert conflicts[0].second.task.description == "Grooming"


def test_adjacent_tasks_are_allowed_and_cross_pet_overlaps_rejected(pet: Pet) -> None:
    other_pet = Pet("Mochi", "Dog")
    scheduler = Scheduler()
    scheduler.add_task(Task("Feed", datetime(2026, 5, 1, 9), pet))
    scheduler.add_task(
        Task("Walk", datetime(2026, 5, 1, 9, 30), pet, duration=timedelta(minutes=30))
    )
    with pytest.raises(ValueError, match="owner's schedule"):
        scheduler.add_task(Task("Groom", datetime(2026, 5, 1, 9), other_pet))

    assert scheduler.find_conflicts(
        datetime(2026, 5, 1), datetime(2026, 5, 2)
    ) == []


def test_daily_task_blocks_future_overlapping_one_time_task(pet: Pet) -> None:
    other_pet = Pet("Mochi", "Dog")
    scheduler = Scheduler()
    scheduler.add_task(
        Task(
            "Medication",
            datetime(2026, 5, 1, 9),
            pet,
            duration=timedelta(minutes=30),
            recurrence=Recurrence.DAILY,
        )
    )

    with pytest.raises(ValueError, match="Medication"):
        scheduler.add_task(
            Task("Grooming", datetime(2026, 5, 4, 9, 15), other_pet)
        )


def test_invalid_task_values_are_rejected(pet: Pet) -> None:
    with pytest.raises(ValueError, match="positive"):
        Task("Checkup", datetime(2026, 5, 1), pet, duration=timedelta(0))

    with pytest.raises(ValueError, match="description"):
        Task("  ", datetime(2026, 5, 1), pet)
