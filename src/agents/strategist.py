from src.state import SMMState
from src.schemas import StrategyResult
from src.prompts import STRATEGIST_PROMPT
from src.agent_runner import call_agent
import json

def strategist_node(state: SMMState) -> dict:

    result, metrics, log, message = call_agent(
        role="Strategist",
        system_prompt=STRATEGIST_PROMPT,
        schema=StrategyResult,
        state=state
    )

    days = [
        item["day"]
        for item in result["content_plan"]
    ]

    selected_days = result["selected_days"]

    if len(set(days)) != 7:

        raise ValueError(
            "Content plan contains duplicate days"
        )

    if len(set(selected_days)) != 3:

        raise ValueError(
            "Selected days contain duplicates"
        )

    if not set(selected_days).issubset(days):

        raise ValueError(
            "Selected days are absent "
            "from the content plan"
        )

    week_order = [
        "Понедельник",
        "Вторник",
        "Среда",
        "Четверг",
        "Пятница",
        "Суббота",
        "Воскресенье"
    ]

    if set(days) != set(week_order):
        raise ValueError("Invalid weekdays")

    result["content_plan"].sort(
        key=lambda item: week_order.index(item["day"])
    )

    result["selected_days"].sort(
        key=week_order.index
    )

    log["result"] = result

    message.content = json.dumps(
        result,
        ensure_ascii=False
    )

    return {
        "strategy": result,
        "messages": [message],
        "logs": [log],
        "metrics": [metrics],
        "status": "planned"
    }