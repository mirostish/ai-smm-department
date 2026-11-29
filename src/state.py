import operator

from typing import TypedDict, Annotated

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class SMMState(TypedDict):

    # Исходная задача
    task: str

    # История взаимодействия агентов
    messages: Annotated[
        list[BaseMessage],
        add_messages
    ]

    # Результаты работы агентов
    strategy: dict
    drafts: list[dict]
    editorial_review: dict
    published_posts: list[dict]

    # Управление выполнением
    revisions: int
    status: str

    # Логирование
    logs: Annotated[list[dict], operator.add]
    metrics: Annotated[list[dict], operator.add]

    inject_fault: bool

from langchain_core.messages import HumanMessage


def create_initial_state(task: str) -> SMMState:

    return {
        "task": task,
        "messages": [
            HumanMessage(content=task)
        ],
        "strategy": {},
        "drafts": [],
        "editorial_review": {},
        "published_posts": [],
        "revisions": 0,
        "status": "started",
        "logs": [],
        "metrics": [],
        "inject_fault": False,
    }