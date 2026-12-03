import pytest

from scripts.seed_resume_profiles import validate_resume_content


def test_seed_rejects_project_only_resume() -> None:
    with pytest.raises(ValueError, match="missing sections"):
        validate_resume_content("incomplete.md", "# Name\n## Project\nA short project summary")


def test_seed_accepts_complete_resume() -> None:
    content = " ".join([
        "### Contact Information", "### Professional Summary", "### Technical Skills",
        "### Professional Experience", "### Selected Projects", "### Education",
    ]) + " " + ("confirmed evidence " * 450)
    validate_resume_content("complete.md", content)
