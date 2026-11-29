# PawPal+

PawPal+ is a small pet-care scheduling application. Its Python backend models
owners, pets, care tasks, daily recurrence, chronological schedules, and
schedule-wide appointment conflicts. A Streamlit interface lets an owner
manage pets and tasks for the duration of the browser session.

## Requirements and setup

Python 3.10 or newer is required.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run the application

The repository is nested one level below the `PawPal-main` download folder.
If PowerShell currently shows `...\Downloads\PawPal-main>`, enter the project
folder first:

```powershell
Set-Location .\PawPal-main
```

Confirm that the project entry point is in the current folder:

```powershell
Get-Location
Test-Path .\app.py
```

`Test-Path` should print `True`. Then launch the interface:

```powershell
python -m streamlit run .\app.py
```

Alternatively, run it directly from the parent download folder:

```powershell
python -m streamlit run .\PawPal-main\app.py
```

Run the backend demonstration from inside the project folder:

```powershell
python main.py
```

The interface retains the owner, pets, and scheduler in Streamlit session
state. The upcoming schedule shows each occurrence's date, task, pet, and time.
Data is not persisted after the session ends.

## Care assistant

The AI-supported task is answering pet-care scheduling questions. This changes
the app from a schedule editor into one that can summarize upcoming care,
identify schedule conflicts, filter results by pet name, and suggest a
planning order. A deterministic local workflow classifies intent, retrieves
schedule evidence, calculates a heuristic confidence score, and builds a
structured answer. When configured, Gemini generative AI rephrases that
grounded answer. Without Gemini, the local answer is still available.

The assistant is not a veterinarian and should not be used to diagnose or
prescribe. It is grounded in the Scheduler and never directly edits tasks. The
confidence score is not a calibrated probability or a measure of medical
correctness.

### Sample interaction

With a pet and care tasks in the upcoming two weeks, ask:

- **Question:** "When is Pip's appointment?"
- **Local result:** Lists matching upcoming tasks in the answer itself, for
  example, "Medication for Pip on Nov 30 at 08:00 AM." Evidence and
  confidence are available below the answer.
- **Gemini result:** If configured, Gemini can restate that same result in
  concise natural language. It receives the question, deterministic answer,
  and evidence; it does not receive authority to change the schedule.
- **No matching data:** The local assistant reports no occurrences or no
  conflicts in the selected window instead of inventing an answer.

### Optional Gemini integration

PawPal can use Gemini to phrase the assistant's grounded schedule answer. The
app first calculates the answer and evidence locally, then sends that evidence
and the user question to Gemini. Gemini cannot change tasks or invent schedule
data.

Install the runtime dependencies, then set an environment variable:

```powershell
python -m pip install -r requirements.txt
$env:GEMINI_API_KEY = "your-key"
$env:GEMINI_MODEL = "gemini-2.5-flash"
streamlit run app.py
```

Do not commit or paste the API key into source files. If the key is missing,
the app displays the deterministic local answer. Gemini service/API failures
may also fall back to the local answer.

## Run tests

```powershell
pytest -q
```

The tests cover chronological sorting, daily recurrence, cross-pet overlap
prevention, non-conflicting adjacent tasks, and invalid task values. They also
exercise the Streamlit schedule display and local assistant fallback.

## Design

`Owner` owns a collection of `Pet` objects. `Task` represents care for one pet,
including its starting date and time, duration, and optional daily recurrence.
`Scheduler` stores tasks and produces chronologically sorted tasks and
occurrences. New appointments are rejected if they overlap any existing
appointment in the owner's schedule, including future occurrences of daily
tasks. Conflict checks require a time window and treat task intervals as
half-open, so tasks that meet exactly at an endpoint are allowed. See
[UML.md](UML.md) for the class diagram.

The recurrence window is explicit so callers can inspect finite periods of an
otherwise ongoing daily task. Since this version assumes one owner coordinates
all care, overlapping tasks for different pets are also blocked.

## AI collaboration and reflection

See [REFLECTION.md](REFLECTION.md) for the design decisions, test evidence, and
how AI suggestions were reviewed and verified.
