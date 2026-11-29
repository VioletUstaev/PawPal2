# PawPal+ reflection

## Design choices

The implementation follows the Owner–Pet–Task–Scheduler design. An owner
manages pets, and each task refers to one pet. The scheduler owns the task list
and is responsible for chronological ordering, recurrence expansion, and
conflict detection. Daily recurrence is represented explicitly rather than
duplicating a task for every future date. Occurrences are generated only for a
requested time window, which makes the schedule useful without creating an
unbounded list.

The implementation adds `TaskOccurrence`, `TaskConflict`, and `Recurrence` to
the initial four domain classes. These are justified by the need to identify
individual repeated instances and report which two task instances overlap.
Conflict detection uses half-open intervals and flags overlapping appointments
across all pets because one owner coordinates the schedule. Adjacent tasks
whose endpoints meet exactly are allowed.

## Testing evidence

The pytest suite checks chronological task sorting, daily recurrence across a
requested window, rejection of cross-pet overlaps, detection of existing
overlaps, and adjacent tasks that should not conflict.
It also verifies that invalid task descriptions and non-positive durations are
rejected. `main.py` provides a separate backend demonstration, independent of
the Streamlit interface.

## AI collaboration decisions

AI assistance was used to draft the architecture/model-card documentation and
review class and assistant responsibilities. Suggestions were checked against
the implementation and tests.

- Accepted: deterministic schedule retrieval and conflict detection as the
  source of truth, evidence visible in the UI, explicit limitations, and
  optional Gemini wording over retrieved evidence.
- Rejected: allowing Gemini to create or edit schedule tasks, or to make
  veterinary diagnoses or medication recommendations.
- Not yet verified: Gemini's generated text quality against a live API. The
  automated suite tests deterministic behavior and missing-key fallback.

The confidence value is a heuristic, not a calibrated probability. The
keyword intent classifier is English-oriented and can misclassify ambiguous
questions.

## Limitations and next steps

This version supports daily recurrence only and keeps data in Streamlit session
state rather than persisting it. A future version could add weekly recurrence,
time-zone-aware scheduling, durable storage, and owner-specific accounts.
