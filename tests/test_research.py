from pydantic import ValidationError
import pytest
from studio_app.research import ResearchBrief, build_research_plan


def sample_brief():
    return ResearchBrief.model_validate({
        "topic": "Ocean plastic pollution",
        "target_seconds": 30,
        "sources": [{
            "title": "Marine litter assessment",
            "url": "https://example.org/report",
            "publisher": "Example Institute",
            "published_date": "2025-04-01",
            "evidence_quote": "The report describes measured plastic debris across surveyed coastal locations.",
            "claim": "Surveyed coastal locations contained measurable plastic debris.",
        }],
    })


def test_research_plan_preserves_evidence_and_marks_unverified():
    plan = build_research_plan(sample_brief())
    assert plan["status"] == "draft_not_verified"
    assert plan["scenes"][0]["evidence_quote"].startswith("The report")
    assert plan["scenes"][0]["source"]["url"] == "https://example.org/report"
    assert plan["scenes"][0]["review_status"] == "needs_human_verification"
    assert "not independently verified" in plan["important_note"]


def test_research_brief_rejects_duplicate_urls():
    data = sample_brief().model_dump(mode="json")
    data["sources"] = data["sources"] * 2
    with pytest.raises(ValidationError):
        ResearchBrief.model_validate(data)


def test_research_brief_rejects_non_http_urls():
    data = sample_brief().model_dump(mode="json")
    data["sources"][0]["url"] = "file:///etc/passwd"
    with pytest.raises(ValidationError):
        ResearchBrief.model_validate(data)
