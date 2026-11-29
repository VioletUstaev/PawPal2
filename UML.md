# PawPal+ UML class diagram

## System architecture and data flow

```mermaid
flowchart TD
    Human[Owner asks a schedule question]
    UI[Streamlit app]
    Intent[CareAssistant intent classification]
    Schedule[Scheduler retrieves occurrences and conflicts]
    Result[Structured CareAdvice: answer, evidence, confidence, actions, limitations]
    Gemini{GEMINI_API_KEY configured?}
    Model[Gemini rephrases grounded result]
    Fallback[Display deterministic local answer]
    Output[UI displays answer, evidence, confidence, actions, limitations]
    Tests[Pytest: domain, assistant, fallback, Streamlit checks]
    HumanReview[Owner reviews suggestions; no automatic schedule edits]

    Human --> UI --> Intent --> Schedule --> Result
    Result --> Gemini
    Gemini -->|Yes| Model --> Output
    Gemini -->|No or request unavailable| Fallback --> Output
    Output --> HumanReview
    Tests -. validates .-> Intent
    Tests -. validates .-> Schedule
    Tests -. validates .-> Result
    Tests -. validates .-> Fallback
```

The local scheduler is the source of truth. Gemini is an optional language
generation step over already-computed answers and evidence. The owner remains
responsible for reviewing suggestions, and tests check the deterministic
behavior and fallback path.

## Class diagram

```mermaid
classDiagram
    class Owner {
        <<dataclass>>
        +str name
        +list~Pet~ pets
        +__post_init__() None
        +add_pet(pet: Pet) None
    }

    class Pet {
        <<dataclass>>
        +str name
        +str species
        +__post_init__() None
    }

    class Task {
        <<dataclass>>
        +str description
        +datetime scheduled_at
        +Pet pet
        +timedelta duration
        +Recurrence recurrence
        +__post_init__() None
        +occurrences_between(start: datetime, end: datetime) list~TaskOccurrence~
    }

    class Recurrence {
        <<enumeration>>
        NONE
        DAILY
    }

    class TaskOccurrence {
        <<dataclass>>
        +Task task
        +datetime starts_at
        +ends_at: datetime
    }

    class TaskConflict {
        <<dataclass>>
        +TaskOccurrence first
        +TaskOccurrence second
    }

    class Scheduler {
        <<dataclass>>
        +list~Task~ tasks
        +add_task(task: Task) None
        +sorted_tasks() list~Task~
        +occurrences_between(start: datetime, end: datetime) list~TaskOccurrence~
        +find_conflicts(start: datetime, end: datetime) list~TaskConflict~
    }

    Owner "1" o-- "0..*" Pet : owns
    Pet "1" <-- "0..*" Task : cares for
    Task --> Recurrence : repeats
    Scheduler "1" o-- "0..*" Task : schedules
    Task "1" <-- "0..*" TaskOccurrence : occurs as
    TaskConflict "1" --> "2" TaskOccurrence : identifies overlap
```

`Owner` stores an owner's name and pets and prevents duplicate pet names.
`Pet` stores a pet's name and species. `Task` stores one care activity for one
pet and calculates its occurrences. `Scheduler` stores tasks and orders them,
expands their occurrences, and finds conflicts. `TaskOccurrence` represents one
dated instance of a task, while `TaskConflict` identifies two overlapping
occurrences.

The diagram includes `Recurrence`, `TaskOccurrence`, and `TaskConflict` as
supporting types for the required recurring-task and conflict-detection
behavior. Task intervals use a start-inclusive, end-exclusive boundary, and
conflicts apply to overlapping tasks across the owner's entire schedule;
appointments that meet exactly at an endpoint are allowed.
