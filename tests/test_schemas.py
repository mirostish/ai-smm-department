import pytest

from pydantic import ValidationError

from src.schemas import Post, WEEK_ORDER


@pytest.mark.parametrize("day", WEEK_ORDER)
def test_valid_weekday(day):

    post = Post(
        day=day,
        topic="Test topic",
        headline="Test headline",
        text="Test content",
        cta="Test CTA"
    )

    assert post.day == day


@pytest.mark.parametrize(
    "day",
    [
        "Monday",
        "понедельник",
        "Пн",
        "День 1",
        "",
        "Понедельник "
    ]
)
def test_invalid_weekday(day):

    with pytest.raises(ValidationError):

        Post(
            day=day,
            topic="Test topic",
            headline="Test headline",
            text="Test content",
            cta="Test CTA"
        )