import json
import time
import argparse

import pandas as pd

from datetime import datetime

from src.graph import app
from src.state import create_initial_state
from src.tasks import BASELINE_TASK, STRESS_TASK
from src.config import RESULTS_DIR

from src.pipeline import run_pipeline

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenario",
        choices=["baseline", "stress", "revision"],
        default="baseline"
    )

    args = parser.parse_args()

    task = (
        STRESS_TASK
        if args.scenario == "stress"
        else BASELINE_TASK
    )

    print("=" * 60)
    print("AI SMM Department")
    print(f"Scenario: {args.scenario}")
    print("=" * 60)

    result = run_pipeline(
        task=task,
        scenario=args.scenario
    )

    total_latency = result["total_latency_sec"]

    # Сводная информация

    print("\n" + "=" * 60)
    print("PIPELINE RESULTS")
    print("=" * 60)

    print(f"Status: {result['status']}")
    print(f"Revisions: {result['revisions']}")
    print(f"LLM calls: {len(result['metrics'])}")
    print(f"Total latency: {total_latency:.2f}s")
    print(f"Trace ID: {result['trace_id']}")

    # Контент-план

    print("\nCONTENT PLAN:\n")

    for item in result["strategy"]["content_plan"]:

        print(
            f"{item['day']}: "
            f"{item['topic']} "
            f"({item['format']})"
        )

    # Готовые посты

    print("\nFINAL POSTS:\n")

    if not result["published_posts"]:

        print(
            "No approved posts. "
            "Human review required."
        )

    for post in result["published_posts"]:

        print("-" * 60)
        print(f"{post['day']}: {post['topic']}")
        print()
        print(post["text"])
        print()
        print(" ".join(post["hashtags"]))

    # Метрики

    metrics_df = pd.DataFrame(
        result["metrics"]
    )

    print("\nAGENT METRICS:\n")

    print(
        metrics_df.to_string(index=False)
    )

    summary = metrics_df.groupby(
        "agent",
        sort=False
    ).agg(
        calls=("agent", "size"),

        latency_sec=("latency_sec", "sum"),

        input_tokens=(
            "input_tokens",
            lambda s: s.sum(min_count=1)
        ),

        output_tokens=(
            "output_tokens",
            lambda s: s.sum(min_count=1)
        ),

        total_tokens=(
            "total_tokens",
            lambda s: s.sum(min_count=1)
        )
    ).round(2)

    print("\nAGGREGATED METRICS:\n")
    print(summary.to_string())

    # Отдельная папка для каждого запуска

    run_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output_dir = (
        RESULTS_DIR
        / f"{args.scenario}_{run_id}"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    artifacts = {
        "task": task,
        "scenario": args.scenario,
        "status": result["status"],
        "strategy": result["strategy"],
        "drafts": result["drafts"],
        "editorial_review": result["editorial_review"],
        "published_posts": result["published_posts"],
        "revisions": result["revisions"],
        "total_latency_sec": round(total_latency, 3),
        "logs": result["logs"],
        "metrics": result["metrics"],
        "trace_id": result["trace_id"]
    }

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

    metrics_df.to_csv(
        output_dir / "metrics.csv",
        index=False
    )

    summary.to_csv(
        output_dir / "agent_metrics.csv"
    )

    graph_mermaid = app.get_graph().draw_mermaid()

    with open(
        output_dir / "graph.mmd",
        "w",
        encoding="utf-8"
    ) as f:

        f.write(graph_mermaid)

    print(f"\nResults saved to:\n{output_dir}")


if __name__ == "__main__":
    main()