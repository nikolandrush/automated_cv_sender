from app.recruiter_answers import resolve_answer


def test_genai_in_production_question_is_answered_from_knowledge_base() -> None:
    answer = resolve_answer("Чи був генеративний AI у продакшені? Що за продукт, який масштаб, яка ваша роль?")
    assert answer is not None
    assert "ExpoPlatform" in answer.text


def test_tool_calling_agentic_workflow_question_is_answered() -> None:
    answer = resolve_answer(
        "Чи будували ви особисто tool-calling або агентні воркфлоу, які працюють у продакшені?"
    )
    assert answer is not None
    assert "LangGraph" in answer.text


def test_trained_detection_model_question_is_answered_before_generic_library_rule() -> None:
    answer = resolve_answer(
        "Чи тренували ви DL-моделі для detection/classification на PyTorch або TensorFlow у комерційних проєктах?"
    )
    assert answer is not None
    assert "класифікатор" in answer.text


def test_location_and_work_format_question_uses_known_city() -> None:
    answer = resolve_answer(
        "Підкажіть, будь ласка, де ви наразі проживаєте та який формат роботи був би для вас найбільш зручним?"
    )
    assert answer is not None
    assert "Харков" in answer.text


def test_country_city_question_uses_known_city() -> None:
    answer = resolve_answer("Which country/city are you planning to work from?")
    assert answer is not None
    assert "Харков" in answer.text


def test_place_of_permanent_residence_question_uses_known_city() -> None:
    answer = resolve_answer("What's your place of permanent residence?")
    assert answer is not None
    assert "Харков" in answer.text


def test_rag_specific_years_question_does_not_inherit_overall_ten_years() -> None:
    answer = resolve_answer("How many years of experience do you have with RAG?")
    assert answer is not None
    assert answer.text == "3"

    answer = resolve_answer("How many years of experience do you have with Generative AI?")
    assert answer is not None
    assert answer.text == "3"

    answer = resolve_answer("How many years of experience do you have with Python?")
    assert answer is not None
    assert answer.text == "10"


def test_unverifiable_rate_and_start_date_questions_stay_unresolved() -> None:
    assert resolve_answer("What are your hourly rate expectations?") is None
    assert resolve_answer("If you receive an offer, when would you be available to start?") is None
    assert resolve_answer(
        "Describe one model YOU personally built or improved for bidding, CTR/CVR prediction or pacing."
    ) is None
