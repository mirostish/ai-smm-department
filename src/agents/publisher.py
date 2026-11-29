from src.state import SMMState
from src.schemas import PublisherResult
from src.prompts import PUBLISHER_PROMPT
from src.agent_runner import call_agent

import json
import re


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

    approved_drafts = {
        (post["day"], post["topic"]): post
        for post in state["drafts"]
    }

    for post in result["posts"]:

        key = (
            post["day"],
            post["topic"]
        )

        draft = approved_drafts[key]

        # Удаляем хештеги из основного текста

        body = re.sub(
            r"(?<!\w)#[\w]+",
            "",
            draft["text"]
        ).strip()

        headline = draft["headline"].strip()
        cta = draft["cta"].strip()

        parts = [headline, body]

        if cta.casefold() not in body.casefold():
            parts.append(cta)

        # Формируем публикацию из одобренного текста

        post["text"] = "\n\n".join(
            part for part in parts if part
        )

        # Нормализуем и удаляем дубликаты хештегов

        hashtags = []
        seen = set()

        for tag in post["hashtags"]:

            normalized = "#" + re.sub(
                r"[^\w]",
                "",
                tag.lstrip("#")
            )

            if normalized == "#":
                continue

            if normalized.casefold() not in seen:

                hashtags.append(normalized)

                seen.add(
                    normalized.casefold()
                )

        post["hashtags"] = hashtags[:5]

    log["result"] = result

    message.content = json.dumps(
        result,
        ensure_ascii=False
    )

    return {
        "published_posts": result["posts"],
        "messages": [message],
        "logs": [log],
        "metrics": [metrics],
        "status": "ready_for_publication"
    }