import time

from src.graph import app
from src.state import create_initial_state
from src.config import LLM_MODEL

from src.monitoring import (
    observation,
    check_connection,
    flush_monitoring
)


def run_pipeline(task, scenario="baseline"):

    check_connection()

    initial_state = create_initial_state(task)

    if scenario == "revision":
        initial_state["inject_fault"] = True

    start = time.perf_counter()

    trace_id = None

    try:

        with observation(
            name=f"AI-SMM-{scenario}",
            as_type="span",
            input={
                "task": task,
                "scenario": scenario
            },
            metadata={
                "model": LLM_MODEL
            }
        ) as root:

            if root is not None:

                trace_id = root.trace_id

            result = app.invoke(
                initial_state,
                config={
                    "recursion_limit": 25
                }
            )

            total_latency = (
                time.perf_counter() - start
            )

            if root is not None:

                root.update(
                    output={
                        "status": result["status"],
                        "strategy": result["strategy"],
                        "posts": result["published_posts"],
                        "revisions": result["revisions"]
                    },
                    metadata={
                        "model": LLM_MODEL,
                        "scenario": scenario,
                        "llm_calls": len(
                            result["metrics"]
                        ),
                        "latency_sec": round(
                            total_latency, 3
                        )
                    }
                )

    finally:

        flush_monitoring()

    result["total_latency_sec"] = round(
        total_latency, 3
    )

    result["trace_id"] = trace_id

    return result