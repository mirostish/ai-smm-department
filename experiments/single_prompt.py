import json
import time

from datetime import datetime

import pandas as pd

from src.config import RESULTS_DIR, LLM_MODEL
from src.state import create_initial_state
from src.schemas import SinglePromptResult, WEEK_ORDER
from src.prompts import SINGLE_PROMPT
from src.tasks import BASELINE_TASK
from src.agent_runner import call_agent

from src.monitoring import (
    observation,
    check_connection,
    flush_monitoring
)


def main():

    print("=" * 60)
    print("AI SMM Department")
    print("Experiment: Single Prompt")
    print("=" * 60)

    check_connection()

    state = create_initial_state(BASELINE_TASK)

    trace_id = None

    start = time.perf_counter()

    try:

        with observation(
            name="AI-SMM-single-prompt",
            as_type="span",
            input={"task": BASELINE_TASK},
            metadata={"model": LLM_MODEL}
        ) as root:

            if root is not None:
                trace_id = root.trace_id

            result, metrics, log, message = call_agent(
                role="SinglePrompt",
                system_prompt=SINGLE_PROMPT,
                schema=SinglePromptResult,
                state=state
            )

            total_latency = (
                time.perf_counter() - start
            )

            plan = result["strategy"]["content_plan"]

            days = [item["day"] for item in plan]

            selected_days = result["strategy"]["selected_days"]

            expected = {
                (item["day"], item["topic"])
                for item in plan
                if item["day"] in selected_days
            }

            actual = {
                (post["day"], post["topic"])
                for post in result["posts"]
            }

            valid = (
                len(set(days)) == 7
                and set(days) == set(WEEK_ORDER)
                and len(set(selected_days)) == 3
                and len(actual) == 3
                and actual == expected
            )

            status = (
                "ready_for_publication"
                if valid
                else "requires_human_review"
            )

            if root is not None:

                root.update(
                    output={
                        "status": status,
                        "result": result
                    },
                    metadata=metrics
                )

    finally:

        flush_monitoring()

    artifacts = {
        "scenario": "single_prompt",
        "task": BASELINE_TASK,
        "model": LLM_MODEL,
        "trace_id": trace_id,
        "status": status,
        "strategy": result["strategy"],
        "published_posts": result["posts"],
        "revisions": 0,
        "total_latency_sec": round(total_latency, 3),
        "metrics": [metrics],
        "logs": [log]
    }

    run_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output_dir = (
        RESULTS_DIR / f"single_prompt_{run_id}"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    with open(
        output_dir / "pipeline_result.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            artifacts,
            f,
            ensure_ascii=False,
            indent=2
        )

    pd.DataFrame([metrics]).to_csv(
        output_dir / "metrics.csv",
        index=False
    )

    print("\nPIPELINE RESULTS")
    print(f"Status: {status}")
    print("LLM calls: 1")
    print(f"Latency: {total_latency:.2f}s")
    print(f"Trace ID: {trace_id}")

    print("\nCONTENT PLAN:")

    for item in result["strategy"]["content_plan"]:

        print(
            f"{item['day']}: "
            f"{item['topic']} "
            f"({item['format']})"
        )

    print("\nFINAL POSTS:")

    for post in result["posts"]:

        print("-" * 60)
        print(post["topic"])
        print(post["text"])
        print(" ".join(post["hashtags"]))

    print("\nMETRICS:")

    print(
        pd.DataFrame([metrics]).to_string(
            index=False
        )
    )

    print(f"\nResults saved to:\n{output_dir}")


if __name__ == "__main__":
    main()