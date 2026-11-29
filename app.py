"""Streamlit interface for managing a pet-care schedule."""

import os
from datetime import date, datetime, time, timedelta

import streamlit as st

from pawpal_system import Owner, Pet, Recurrence, Scheduler, Task
from ai_assistant import CareAssistant
from gemini_assistant import generate_gemini_explanation


def initialize_state() -> None:
    if "owner" not in st.session_state:
        st.session_state.owner = None
    if "scheduler" not in st.session_state:
        st.session_state.scheduler = Scheduler()


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --pawpal-navy: #18324f;
            --pawpal-blue: #527da8;
            --pawpal-eggshell: #f7f4ec;
            --pawpal-card: #fffefa;
            --pawpal-muted: #687889;
        }

        .stApp {
            background: var(--pawpal-eggshell);
            color: var(--pawpal-navy);
        }

        [data-testid="stHeader"] {
            background: rgba(247, 244, 236, 0.92);
        }

        [data-testid="stAppViewContainer"] > .main .block-container {
            max-width: 900px;
            padding-top: 2.5rem;
            padding-bottom: 4rem;
        }

        h1, h2, h3, p, label, [data-testid="stMarkdownContainer"] {
            color: var(--pawpal-navy);
        }

        h1 {
            letter-spacing: -0.04em;
        }

        h2 {
            margin-top: 1.5rem;
        }

        [data-testid="stCaptionContainer"] {
            color: var(--pawpal-muted);
        }

        [data-testid="stExpander"] {
            background: var(--pawpal-card);
            border: 1px solid #e6e1d6;
            border-radius: 14px;
        }

        [data-testid="stExpander"] details,
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary:hover {
            background: var(--pawpal-card) !important;
            color: var(--pawpal-navy) !important;
        }

        [data-testid="stExpander"]:hover,
        [data-testid="stExpander"]:focus-within {
            border-color: #c7d2dc !important;
            box-shadow: none !important;
        }

        [data-testid="stExpander"] summary:focus,
        [data-testid="stExpander"] summary:focus-visible {
            outline: 2px solid var(--pawpal-blue) !important;
            outline-offset: 2px;
            box-shadow: none !important;
        }

        input:not([type="checkbox"]):not([type="radio"]),
        textarea,
        [data-baseweb="select"] > div,
        [data-baseweb="input"] > div {
            background: var(--pawpal-card) !important;
            color: var(--pawpal-navy) !important;
            border-color: #c7d2dc !important;
            border-radius: 9px !important;
        }

        input:focus,
        textarea:focus,
        [data-baseweb="input"]:focus-within,
        [data-baseweb="select"]:focus-within > div {
            border-color: var(--pawpal-blue) !important;
            box-shadow: 0 0 0 2px rgba(82, 125, 168, 0.16) !important;
        }

        input::placeholder,
        textarea::placeholder {
            color: var(--pawpal-muted) !important;
            opacity: 1;
        }

        [data-baseweb="popover"] ul {
            background: var(--pawpal-card);
        }

        [data-testid="stBaseButton-primary"],
        [data-testid="stBaseButton-secondary"],
        [data-testid="stButton"] button,
        [data-testid="stFormSubmitButton"] button {
            background: var(--pawpal-blue) !important;
            border-color: var(--pawpal-blue) !important;
            color: #fff !important;
            border-radius: 10px;
        }

        [data-testid="stBaseButton-primary"] *,
        [data-testid="stBaseButton-secondary"] *,
        [data-testid="stButton"] button *,
        [data-testid="stFormSubmitButton"] button * {
            color: #fff !important;
        }

        [data-testid="stBaseButton-primary"]:hover,
        [data-testid="stBaseButton-secondary"]:hover,
        [data-testid="stButton"] button:hover,
        [data-testid="stFormSubmitButton"] button:hover {
            background: var(--pawpal-navy) !important;
            border-color: var(--pawpal-navy) !important;
            color: #fff !important;
        }

        [data-baseweb="menu"] [aria-selected="true"],
        [data-baseweb="menu"] [aria-selected="true"] * {
            background: var(--pawpal-blue) !important;
            color: #fff !important;
        }

        .schedule-intro {
            color: var(--pawpal-muted);
            margin: -0.55rem 0 1.15rem;
        }

        .empty-schedule {
            padding: 1.3rem;
            background: var(--pawpal-card);
            border: 1px dashed #b9c7d4;
            border-radius: 14px;
            color: var(--pawpal-muted);
        }

        @media (max-width: 560px) {
            [data-testid="stAppViewContainer"] > .main .block-container {
                padding: 1.5rem 1rem 3rem;
            }

        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_duration(duration: timedelta) -> str:
    total_minutes = int(duration.total_seconds() // 60)
    hours, minutes = divmod(total_minutes, 60)
    if hours and minutes:
        return f"{hours} hr {minutes} min"
    if hours:
        return f"{hours} hr"
    return f"{minutes} min"


def main() -> None:
    st.set_page_config(page_title="PawPal+", page_icon="🐾")
    initialize_state()
    apply_styles()
    st.title("PawPal+")
    st.caption("A simple place to organize your pets' care.")

    owner_name = st.text_input(
        "Owner name",
        value=st.session_state.owner.name if st.session_state.owner else "",
        key="owner_name_input",
    )
    if owner_name.strip():
        if st.session_state.owner is None:
            st.session_state.owner = Owner(owner_name)
        else:
            st.session_state.owner.name = owner_name.strip()

    owner: Owner | None = st.session_state.owner
    if owner is None:
        st.info("Enter your name to get started.")
        return

    with st.expander("Add a pet"):
        with st.form("add_pet_form", clear_on_submit=True):
            pet_name = st.text_input("Pet name")
            species = st.text_input("Species", placeholder="Dog, cat, rabbit...")
            submitted = st.form_submit_button("Add pet")
        if submitted:
            try:
                owner.add_pet(Pet(pet_name, species))
            except ValueError as error:
                st.error(str(error))
            else:
                st.success(f"Added {pet_name.strip()} to your pets.")

    if owner.pets:
        st.subheader("Your pets")
        st.write(", ".join(f"{pet.name} ({pet.species})" for pet in owner.pets))
    else:
        st.info("Add a pet before scheduling a care task.")
        return

    with st.expander("Schedule a care task", expanded=True):
        with st.form("add_task_form", clear_on_submit=True):
            description = st.text_input("Task")
            selected_pet = st.selectbox("Pet", owner.pets, format_func=lambda pet: pet.name)
            task_date = st.date_input("Date", value=date.today())
            task_time = st.time_input("Time", value=time(9, 0))
            duration_minutes = st.number_input(
                "Duration (minutes)", min_value=1, max_value=1440, value=30
            )
            repeat_daily = st.checkbox("Repeat daily")
            submitted = st.form_submit_button("Schedule task")
        if submitted:
            try:
                task = Task(
                    description,
                    datetime.combine(task_date, task_time),
                    selected_pet,
                    duration=timedelta(minutes=int(duration_minutes)),
                    recurrence=Recurrence.DAILY if repeat_daily else Recurrence.NONE,
                )
                st.session_state.scheduler.add_task(task)
            except (TypeError, ValueError) as error:
                st.error(str(error))
            else:
                st.success(f"Scheduled {description.strip()}.")

    scheduler: Scheduler = st.session_state.scheduler
    st.subheader("Upcoming schedule")
    window_start = datetime.combine(date.today(), time.min)
    window_end = window_start + timedelta(days=14)
    occurrences = scheduler.occurrences_between(window_start, window_end)
    st.markdown(
        '<p class="schedule-intro">The next two weeks of care, all in one place.</p>',
        unsafe_allow_html=True,
    )
    if occurrences:
        date_heading, task_heading, pet_heading, time_heading = st.columns(
            [1.3, 2.4, 1.3, 1]
        )
        date_heading.markdown("**Date**")
        task_heading.markdown("**Task**")
        pet_heading.markdown("**Pet**")
        time_heading.markdown("**Time**")

        for occurrence in occurrences:
            task = occurrence.task
            with st.container(border=True):
                date_column, task_column, pet_column, time_column = st.columns(
                    [1.3, 2.4, 1.3, 1]
                )
                with date_column:
                    st.markdown(f"**{occurrence.starts_at:%b %d, %Y}**")
                with task_column:
                    st.markdown(f"**{task.description}**")
                    if task.recurrence is Recurrence.DAILY:
                        st.caption("Repeats daily")
                with pet_column:
                    st.write(task.pet.name)
                with time_column:
                    st.markdown(f"**{occurrence.starts_at:%I:%M %p}**")
                    st.caption(format_duration(task.duration))
    else:
        st.markdown(
            '<div class="empty-schedule">No care tasks in the next two weeks yet. '
            "Add a task above and it will show up here.</div>",
            unsafe_allow_html=True,
        )

    conflicts = scheduler.find_conflicts(window_start, window_end)
    if conflicts:
        st.subheader("Schedule conflicts")
        for conflict in conflicts:
            st.warning(
                f"{conflict.first.task.description} and {conflict.second.task.description} "
                f"overlap in the owner's schedule on "
                f"{conflict.first.starts_at:%b %d, %Y}."
            )

    st.subheader("PawPal care assistant")
    st.caption("Ask a schedule question; the assistant uses only your scheduled data.")
    question = st.text_input(
        "What would you like to know?",
        placeholder="Summarize the schedule or find conflicts",
        key="care_assistant_question",
    )
    if st.button("Ask assistant"):
        if not question.strip():
            st.warning("Enter a question for the assistant.")
        else:
            advice = CareAssistant().answer(
                question,
                owner,
                scheduler,
                window_start,
                window_end,
            )
            assistant_answer = advice.answer
            if os.getenv("GEMINI_API_KEY"):
                try:
                    assistant_answer = generate_gemini_explanation(
                        question,
                        advice.answer,
                        advice.evidence,
                    )
                except RuntimeError:
                    st.warning(
                        "Gemini phrasing is temporarily unavailable; "
                        "showing the schedule-based answer."
                    )
            st.markdown(f"**{assistant_answer}**")
            st.progress(advice.confidence, text=f"Confidence: {advice.confidence:.0%}")
            with st.expander("Evidence"):
                for item in advice.evidence:
                    st.write(f"- {item}")
            with st.expander("Suggested actions"):
                for item in advice.suggested_actions:
                    st.checkbox(item, key=f"assistant_action_{item}")
            with st.expander("Limitations"):
                for item in advice.limitations:
                    st.write(f"- {item}")


if __name__ == "__main__":
    main()
