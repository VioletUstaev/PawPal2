# PawPal+ Care Assistant Model Card

## Intended use

The care assistant summarizes a user's two-week pet-care schedule, identifies
schedule-wide conflicts, and recommends the first task in a planning window.
It is designed for informational scheduling support in the PawPal+ application.
The AI-supported task is schedule question-answering: it changes the main
application behavior by retrieving relevant upcoming tasks and producing
evidence-backed summaries, conflict explanations, and planning suggestions.

## System components

- `CareAssistant` classifies a natural-language question using keywords.
- It filters occurrences and conflicts from `Scheduler`.
- It returns a structured `CareAdvice` with answer, confidence, evidence,
  suggested actions, and limitations.
- Optional Gemini generation rephrases the deterministic result and must use
  only the supplied answer and evidence.
- Streamlit renders the evidence and requires no action to be accepted
  automatically.
- See `UML.md` for the component and data-flow diagram.

## Evidence and tests

Automated pytest cases cover conflict detection, evidence generation, pet-name
filtering, and medical-safety limitations. Existing scheduling tests cover
recurrence, overlap boundaries, sorting, and invalid values. Run:

```powershell
python -m pytest -q
```

## Performance and tradeoffs

This system is reproducible and requires no API key or network service. Its
keyword classifier is not a general language model and can misunderstand
paraphrases or ambiguous questions. Confidence scores represent the system's
retrieval confidence, not a probability of medical correctness.

## Risks and guardrails

- The assistant does not diagnose illness, interpret symptoms, or prescribe
  medication.
- Gemini is optional and only rephrases a deterministic local answer. It does
  not receive unstructured pet records or control task changes.
- The Gemini call sends the user's question and the selected answer/evidence to
  Google's Gemini service. Do not send sensitive information in questions.
- It only reads schedule data and never changes tasks.
- Schedule information is session-local and is lost when the app session ends.
- Missing or incorrectly entered tasks cannot be detected as missing data.
- A human should review every conflict and planning suggestion.

## Failure behavior

Unknown questions fall back to a schedule summary. Empty schedules return a
transparent "no occurrences" result. Invalid schedule values are rejected by
the existing domain classes.

## AI collaboration and suggestion review

AI assistance was used during development to draft the architecture and model
documentation, suggest assistant behavior, and help review implementation
choices. Suggestions were checked against the code and tests rather than
accepted automatically.

- **Accepted:** Keep schedule retrieval and conflict detection deterministic;
  show supporting evidence and limitations; keep the owner in control; use
  Gemini only to phrase schedule-grounded results.
- **Rejected:** Let a generative model create or modify tasks, make medical
  recommendations, or be the only source of scheduling truth. Those options
  were rejected because they would make results harder to verify and create
  avoidable safety risks.
- **Not yet evaluated:** Gemini wording quality has not been tested with a
  live API key as part of the automated suite. Automated tests verify local
  behavior and key-missing fallback, not model accuracy or consistency.

## Bias, safety, and known limitations

The keyword intent classifier favors the English terms encoded in its rules
and may misunderstand other languages, spelling errors, or paraphrases. Pet
names embedded in questions drive filtering and can be ambiguous. The
confidence score is a hand-set heuristic based on the deterministic result,
not a calibrated likelihood that the answer is correct. The assistant has no
information about care needs absent from the schedule and should not be used
for veterinary decisions. A human should check the schedule and consult a
qualified veterinarian for health concerns.
