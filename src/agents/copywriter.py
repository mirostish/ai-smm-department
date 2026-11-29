from src.state import SMMState
from src.schemas import CopywriterResult
from src.prompts import COPYWRITER_PROMPT
from src.agent_runner import call_agent


def copywriter_node(state: SMMState) -> dict:

    revision = state["revisions"]

    if state.get("drafts"):
        revision += 1

    current_state = {
        **state,
        "revisions": revision
    }

    result, metrics, log, message = call_agent(
        role="Copywriter",
        system_prompt=COPYWRITER_PROMPT,
        schema=CopywriterResult,
        state=current_state
    )

    print(f"Draft version: {revision + 1}")

    if result["revision_notes"]:

        print("\nRevision notes:")

        for note in result["revision_notes"]:
            print(f"- {note}")

    return {
        "drafts": result["posts"],
        "revisions": revision,
        "messages": [message],
        "logs": [log],
        "metrics": [metrics],
        "status": "drafted"
    }