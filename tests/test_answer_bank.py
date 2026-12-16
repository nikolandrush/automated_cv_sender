from app.recruiter_answers import append_unresolved_questions_to_bank, resolve_answer


def test_manual_answer_bank_takes_priority_over_builtin_rules(tmp_path, monkeypatch) -> None:
    bank = tmp_path / "answer_bank.yaml"
    bank.write_text(
        "entries:\n"
        "  - question: \"Do you have the work authorization to work, without sponsorship, in the UK?\"\n"
        "    answer: \"No, I would need sponsorship.\"\n"
        "    source: \"test\"\n"
    )
    from app import recruiter_answers as module

    monkeypatch.setattr(module.settings, "answer_bank_path", str(bank))

    answer = resolve_answer("Do you have the work authorization to work, without sponsorship, in the UK?")
    assert answer is not None
    assert answer.text == "No, I would need sponsorship."
    assert answer.source == "manual answer bank"


def test_manual_answer_bank_blank_answer_is_ignored(tmp_path, monkeypatch) -> None:
    bank = tmp_path / "answer_bank.yaml"
    bank.write_text("entries:\n  - question: \"Describe a project you are proud of.\"\n    answer: \"\"\n")
    from app import recruiter_answers as module

    monkeypatch.setattr(module.settings, "answer_bank_path", str(bank))

    assert resolve_answer("Describe a project you are proud of.") is None


def test_append_unresolved_questions_creates_file_and_dedupes(tmp_path, monkeypatch) -> None:
    bank = tmp_path / "answer_bank.yaml"
    from app import recruiter_answers as module

    monkeypatch.setattr(module.settings, "answer_bank_path", str(bank))

    append_unresolved_questions_to_bank(["What is your favorite color?"], source="test-source")
    append_unresolved_questions_to_bank(["What is your favorite color?", "Second question?"], source="test-source-2")

    data = module._read_answer_bank_file()
    questions = [entry["question"] for entry in data["entries"]]
    assert questions == ["What is your favorite color?", "Second question?"]
    assert data["entries"][0]["answer"] == ""
    assert data["entries"][0]["source"] == "test-source"


def test_append_unresolved_questions_never_overwrites_a_filled_answer(tmp_path, monkeypatch) -> None:
    bank = tmp_path / "answer_bank.yaml"
    bank.write_text("entries:\n  - question: \"Known question?\"\n    answer: \"Already answered.\"\n")
    from app import recruiter_answers as module

    monkeypatch.setattr(module.settings, "answer_bank_path", str(bank))

    append_unresolved_questions_to_bank(["Known question?"], source="test")

    data = module._read_answer_bank_file()
    assert len(data["entries"]) == 1
    assert data["entries"][0]["answer"] == "Already answered."
