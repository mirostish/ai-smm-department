import argparse
import json
import random

from pathlib import Path
from datetime import datetime

import pandas as pd
import matplotlib.pyplot as plt

from langchain_core.messages import HumanMessage

from src.config import RESULTS_DIR
from src.state import create_initial_state
from src.schemas import QualityEvaluation
from src.prompts import JUDGE_PROMPT
from src.agent_runner import call_agent

from src.monitoring import (
    observation,
    check_connection,
    flush_monitoring
)


QUALITY_FIELDS = [
    "relevance",
    "plan_consistency",
    "practical_value",
    "creativity",
    "language_quality",
    "cta_quality",
    "platform_adaptation",
    "factual_reliability"
]


def load_result(path):

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as f:

        return json.load(f)


def evaluate(data):

    state = create_initial_state(data["task"])

    content = {
        "strategy": data["strategy"],
        "posts": data["published_posts"]
    }

    state["messages"].append(
        HumanMessage(
            content=json.dumps(
                content,
                ensure_ascii=False
            )
        )
    )

    with observation(
        name="AI-SMM-quality-evaluation",
        as_type="span"
    ) as root:

        result, metrics, log, message = call_agent(
            role="Judge",
            system_prompt=JUDGE_PROMPT,
            schema=QualityEvaluation,
            state=state
        )

        if root is not None:
            root.update(output=result)

    result["mean_score"] = round(
        sum(
            result[field]
            for field in QUALITY_FIELDS
        ) / len(QUALITY_FIELDS),
        2
    )

    return result, metrics


def summarize_performance(name, data):

    df = pd.DataFrame(data["metrics"])

    return {
        "approach": name,
        "llm_calls": len(df),
        "latency_sec": data["total_latency_sec"],
        "input_tokens": df["input_tokens"].sum(min_count=1),
        "output_tokens": df["output_tokens"].sum(min_count=1),
        "total_tokens": df["total_tokens"].sum(min_count=1)
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--multi",
        required=True,
        type=Path
    )

    parser.add_argument(
        "--single",
        required=True,
        type=Path
    )

    args = parser.parse_args()

    multi = load_result(args.multi)
    single = load_result(args.single)

    if multi["task"] != single["task"]:

        raise ValueError(
            "Experiments must use the same task"
        )

    for data in [multi, single]:

        if data["status"] != "ready_for_publication":

            raise ValueError(
                "Experiment did not pass validation"
            )

    experiments = [
        ("Multi-Agent", multi),
        ("Single Prompt", single)
    ]

    # Случайный порядок оценки

    random.Random(42).shuffle(experiments)

    evaluations = {}
    judge_metrics = []

    check_connection()

    try:

        for name, data in experiments:

            print(f"\nEvaluating: {name}")

            evaluation, metrics = evaluate(data)

            evaluations[name] = evaluation

            judge_metrics.append({
                "evaluated_approach": name,
                **metrics
            })

    finally:

        flush_monitoring()

    quality_df = pd.DataFrame({
        name: {
            field: evaluation[field]
            for field in QUALITY_FIELDS + ["mean_score"]
        }
        for name, evaluation in evaluations.items()
    })

    performance_df = pd.DataFrame([
        summarize_performance("Multi-Agent", multi),
        summarize_performance("Single Prompt", single)
    ])

    print("\nPERFORMANCE COMPARISON:")
    print(performance_df.to_string(index=False))

    print("\nQUALITY COMPARISON:")
    print(quality_df.to_string())

    for name, evaluation in evaluations.items():

        print(f"\n{name}: WEAKNESSES")

        for weakness in evaluation["weaknesses"]:

            print(f"- {weakness}")

        print("\nExplanation:")
        print(evaluation["explanation"])

    run_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output_dir = RESULTS_DIR / f"comparison_{run_id}"

    output_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    quality_df.to_csv(
        output_dir / "quality_comparison.csv"
    )

    performance_df.to_csv(
        output_dir / "performance_comparison.csv",
        index=False
    )

    pd.DataFrame(judge_metrics).to_csv(
        output_dir / "judge_metrics.csv",
        index=False
    )

    with open(
        output_dir / "evaluations.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            evaluations,
            f,
            ensure_ascii=False,
            indent=2
        )

    # График качества

    quality_df.drop(
        index="mean_score"
    ).plot(
        kind="barh",
        figsize=(10, 7),
        title="Multi-Agent vs Single Prompt: Quality"
    )

    plt.xlim(0, 10)
    plt.xlabel("Score")
    plt.tight_layout()

    plt.savefig(
        output_dir / "quality_comparison.png",
        dpi=150
    )

    plt.close()

    # График потребления токенов

    performance_df.set_index("approach")[
        ["input_tokens", "output_tokens"]
    ].plot(
        kind="bar",
        stacked=True,
        figsize=(8, 5),
        title="Token Consumption"
    )

    plt.ylabel("Tokens")
    plt.xticks(rotation=0)
    plt.tight_layout()

    plt.savefig(
        output_dir / "tokens_comparison.png",
        dpi=150
    )

    plt.close()

    # График задержек

    performance_df.set_index("approach")[
        "latency_sec"
    ].plot(
        kind="bar",
        figsize=(8, 5),
        title="Pipeline Latency",
        legend=False
    )

    plt.ylabel("Seconds")
    plt.xticks(rotation=0)
    plt.tight_layout()

    plt.savefig(
        output_dir / "latency_comparison.png",
        dpi=150
    )

    plt.close()

    print(f"\nResults saved to:\n{output_dir}")


if __name__ == "__main__":
    main()