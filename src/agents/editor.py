import json

from src.state import SMMState
from src.schemas import EditorResult
from src.prompts import EDITOR_PROMPT
from src.agent_runner import call_agent


def editor_node(state: SMMState) -> dict:

    result, metrics, log, message = call_agent(
        role="Editor",
        system_prompt=EDITOR_PROMPT,
        schema=EditorResult,
        state=state
    )

    selected_days = set(
        state["strategy"]["selected_days"]
    )

    expected = {
        (item["day"], item["topic"])
        for item in state["strategy"]["content_plan"]
        if item["day"] in selected_days
    }

    actual = {
        (post["day"], post["topic"])
        for post in state["drafts"]
    }

    # Программная проверка соответствия плану

    if expected != actual:

        result["approved"] = False

        result["issues"].append(
            "Темы или дни постов не соответствуют "
            "исходному контент-плану"
        )

        result["required_changes"].append(
            "Восстановить точные названия тем "
            "и дни из контент-плана Стратега"
        )

    # Детерминированные проверки

    for post in state["drafts"]:

        day = post["day"]

        if not post["headline"].strip():

            result["approved"] = False

            result["issues"].append(
                f"{day}: отсутствует заголовок"
            )

            result["required_changes"].append(
                f"{day}: добавь заголовок поста"
            )

        if not post["cta"].strip():

            result["approved"] = False

            result["issues"].append(
                f"{day}: отсутствует CTA"
            )

            result["required_changes"].append(
                f"{day}: добавь конкретный призыв "
                "к действию"
            )

        if len(post["text"].strip()) < 300:

            result["approved"] = False

            result["issues"].append(
                f"{day}: недостаточный объем текста"
            )

            result["required_changes"].append(
                f"{day}: раскрой тему подробнее "
                "и добавь практические примеры"
            )

    if result["required_changes"]:

        result["approved"] = False

        result["score"] = min(
            result["score"], 7
        )

    # Проверяем согласованность решения модели

    if result["score"] < 8:
        result["approved"] = False

    if result["required_changes"]:
        result["approved"] = False

    if (
        not result["approved"]
        and not result["required_changes"]
    ):
        result["required_changes"].append(
            "Устранить проблемы, перечисленные "
            "в issues, и проверить соответствие "
            "исходному заданию."
        )

    log["result"] = result

    message.content = json.dumps(
        result,
        ensure_ascii=False
    )

    print(f"Editor score: {result['score']}/10")
    print(f"Approved: {result['approved']}")

    if result["required_changes"]:

        print("\nRequired changes:")

        for change in result["required_changes"]:
            print(f"- {change}")

    return {
        "editorial_review": result,
        "messages": [message],
        "logs": [log],
        "metrics": [metrics],
        "status": (
            "approved"
            if result["approved"]
            else "revision_required"
        )
    }