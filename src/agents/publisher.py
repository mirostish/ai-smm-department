from src.state import SMMState
from src.schemas import PublisherResult
from src.prompts import PUBLISHER_PROMPT
from src.agent_runner import call_agent


def publisher_node(state: SMMState) -> dict:

    if not state["editorial_review"]["approved"]:
        raise ValueError(
            "Cannot publish unapproved drafts"
        )

    result, metrics, log, message = call_agent(
        role="Publisher",
        system_prompt=PUBLISHER_PROMPT,
        schema=PublisherResult,
        state=state
    )

    expected = sorted(
        (post["day"], post["topic"])
        for post in state["drafts"]
    )

    actual = sorted(
        (post["day"], post["topic"])
        for post in result["posts"]
    )

    if expected != actual:

        log["validation_error"] = (
            "Publisher changed approved topics"
        )

        return {
            "messages": [message],
            "logs": [log],
            "metrics": [metrics],
            "status": "requires_human_review"
        }

    return {
        "published_posts": result["posts"],
        "messages": [message],
        "logs": [log],
        "metrics": [metrics],
        "status": "ready_for_publication"
    }