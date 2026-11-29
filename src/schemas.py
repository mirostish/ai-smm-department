from typing import Literal

from pydantic import BaseModel, Field


WeekDay = Literal[
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье"
]


WEEK_ORDER = [
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье"
]


class ContentPlanItem(BaseModel):
    day: WeekDay
    topic: str
    format: str
    objective: str
    target_audience: str
    key_message: str
    cta: str


class StrategyResult(BaseModel):
    audience_analysis: str
    communication_strategy: str

    content_plan: list[ContentPlanItem] = Field(
        min_length=7,
        max_length=7
    )

    selected_days: list[WeekDay] = Field(
        min_length=3,
        max_length=3
    )


class Post(BaseModel):
    day: WeekDay
    topic: str
    headline: str
    text: str
    cta: str


class CopywriterResult(BaseModel):
    posts: list[Post] = Field(
        min_length=3,
        max_length=3
    )

    revision_notes: list[str] = Field(
        default_factory=list
    )


class EditorResult(BaseModel):
    approved: bool
    score: int = Field(ge=0, le=10)
    strengths: list[str]
    issues: list[str]
    required_changes: list[str]


class PublishedPost(BaseModel):
    day: WeekDay
    topic: str
    text: str
    hashtags: list[str]


class PublisherResult(BaseModel):
    posts: list[PublishedPost] = Field(
        min_length=3,
        max_length=3
    )

class SinglePromptResult(BaseModel):

    strategy: StrategyResult

    posts: list[PublishedPost] = Field(
        min_length=3,
        max_length=3
    )

class QualityEvaluation(BaseModel):

    relevance: int = Field(ge=0, le=10)

    plan_consistency: int = Field(ge=0, le=10)

    practical_value: int = Field(ge=0, le=10)

    creativity: int = Field(ge=0, le=10)

    language_quality: int = Field(ge=0, le=10)

    cta_quality: int = Field(ge=0, le=10)

    platform_adaptation: int = Field(ge=0, le=10)

    factual_reliability: int = Field(ge=0, le=10)

    weaknesses: list[str]

    explanation: str