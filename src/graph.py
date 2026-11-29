from typing import Literal

from langgraph.graph import (
    StateGraph,
    START,
    END
)

from src.state import SMMState
from src.config import MAX_REVISIONS

from src.agents.strategist import strategist_node
from src.agents.copywriter import copywriter_node
from src.agents.editor import editor_node
from src.agents.publisher import publisher_node


def human_review_node(state: SMMState) -> dict:

    print(
        "\nMaximum revision limit reached. "
        "Human review required."
    )

    return {
        "status": "requires_human_review",

        "logs": [{
            "agent": "HumanReview",
            "reason": "Maximum revisions reached",
            "revision": state["revisions"]
        }]
    }


def route_after_editor(
    state: SMMState
) -> Literal[
    "publisher",
    "copywriter",
    "human_review"
]:

    if state["editorial_review"]["approved"]:
        return "publisher"

    if state["revisions"] >= MAX_REVISIONS:
        return "human_review"

    return "copywriter"


def build_graph():

    workflow = StateGraph(SMMState)

    workflow.add_node(
        "strategist",
        strategist_node
    )

    workflow.add_node(
        "copywriter",
        copywriter_node
    )

    workflow.add_node(
        "editor",
        editor_node
    )

    workflow.add_node(
        "publisher",
        publisher_node
    )

    workflow.add_node(
        "human_review",
        human_review_node
    )

    workflow.add_edge(
        START,
        "strategist"
    )

    workflow.add_edge(
        "strategist",
        "copywriter"
    )

    workflow.add_edge(
        "copywriter",
        "editor"
    )

    workflow.add_conditional_edges(
        "editor",
        route_after_editor,
        {
            "publisher": "publisher",
            "copywriter": "copywriter",
            "human_review": "human_review"
        }
    )

    workflow.add_edge(
        "publisher",
        END
    )

    workflow.add_edge(
        "human_review",
        END
    )

    return workflow.compile()


app = build_graph()