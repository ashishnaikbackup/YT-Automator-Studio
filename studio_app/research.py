"""Source-grounded research planning helpers.

This module deliberately does not fetch or verify URLs. It structures claims and
user-supplied evidence so the creator can review each source before scripting.
"""
from urllib.parse import urlparse
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator


class ResearchSource(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    url: HttpUrl
    publisher: str = Field(min_length=2, max_length=120)
    published_date: str | None = Field(default=None, max_length=40)
    evidence_quote: str = Field(min_length=12, max_length=1200)
    claim: str = Field(min_length=12, max_length=500)

    @field_validator("url")
    @classmethod
    def require_public_web_url(cls, value):
        if value.scheme not in {"http", "https"} or not value.host:
            raise ValueError("Source URL must be a public HTTP or HTTPS URL")
        return value


class ResearchBrief(BaseModel):
    topic: str = Field(min_length=3, max_length=180)
    target_seconds: int = Field(default=45, ge=15, le=180)
    sources: list[ResearchSource] = Field(min_length=1, max_length=30)

    @field_validator("topic")
    @classmethod
    def clean_topic(cls, value):
        return value.strip()

    @model_validator(mode="after")
    def require_distinct_sources(self):
        urls = [str(source.url).rstrip("/") for source in self.sources]
        if len(urls) != len(set(urls)):
            raise ValueError("Each source URL must be unique")
        return self


def build_research_plan(brief: ResearchBrief) -> dict:
    """Create editable evidence cards; never label user-submitted evidence verified."""
    per_scene = max(4, min(12, round(brief.target_seconds / len(brief.sources))))
    scenes = []
    for index, source in enumerate(brief.sources, start=1):
        scenes.append({
            "id": f"research-{index}",
            "working_title": source.claim[:72].rstrip(),
            "narration_draft": source.claim,
            "visual_query": brief.topic,
            "duration": per_scene,
            "evidence_quote": source.evidence_quote,
            "source": {
                "title": source.title,
                "publisher": source.publisher,
                "published_date": source.published_date,
                "url": str(source.url),
            },
            "review_status": "needs_human_verification",
            "review_checklist": [
                "Open the source and confirm it supports the claim.",
                "Check publication date and whether the information is still current.",
                "Check context, units, geography, and any stated limitations.",
                "Rewrite the narration in original words without changing the meaning.",
            ],
        })
    return {
        "topic": brief.topic,
        "target_seconds": brief.target_seconds,
        "estimated_scene_seconds": sum(scene["duration"] for scene in scenes),
        "status": "draft_not_verified",
        "important_note": "Sources and excerpts were supplied by the creator. URLs were not fetched, claims were not independently verified, and narration is an editable claim-based draft.",
        "scenes": scenes,
    }
