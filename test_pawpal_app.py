from datetime import date, datetime, time, timedelta

from streamlit.testing.v1 import AppTest

from pawpal_system import Owner, Pet, Recurrence, Scheduler, Task


def test_app_renders_upcoming_tasks_as_readable_cards() -> None:
    owner = Owner("Preview Owner")
    pet = Pet("Preview Pet", "Cat")
    owner.add_pet(pet)
    scheduler = Scheduler()
    scheduler.add_task(
        Task(
            "Evening walk",
            datetime.combine(date.today(), time(18)),
            pet,
            duration=timedelta(minutes=45),
            recurrence=Recurrence.DAILY,
        )
    )

    app = AppTest.from_file("app.py")
    app.session_state["owner"] = owner
    app.session_state["scheduler"] = scheduler
    app.run()

    assert not app.exception
    rendered = "\n".join(element.value for element in app.markdown)
    rendered += "\n" + "\n".join(element.value for element in app.caption)
    assert "**Date**" in rendered
    assert "**Task**" in rendered
    assert "**Pet**" in rendered
    assert "**Time**" in rendered
    assert "Evening walk" in rendered
    assert "Preview Pet" in rendered
    assert datetime.combine(date.today(), time(18)).strftime("%b %d, %Y") in rendered
    assert "06:00 PM" in rendered
    assert "45 min" in rendered
    assert "Repeats daily" in rendered


def test_assistant_shows_local_summary_without_gemini_key(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    owner = Owner("Preview Owner")
    owner.add_pet(Pet("Preview Pet", "Cat"))

    app = AppTest.from_file("app.py")
    app.session_state["owner"] = owner
    app.session_state["scheduler"] = Scheduler()
    app.session_state["care_assistant_question"] = "Summarize the schedule"
    app.run()

    next(button for button in app.button if button.label == "Ask assistant").click()
    app.run()

    rendered = "\n".join(element.value for element in app.markdown)
    assert "No upcoming care tasks were found" in rendered
    assert not app.info
    assert not app.exception
