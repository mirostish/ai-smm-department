import json
import time

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage
)

from src.llm import llm

from src.config import (
    LLM_MODEL,
    TEMPERATURE,
    NUM_CTX
)

from src.monitoring import observation


def call_agent(
    role,
    system_prompt,
    schema,
    state
):

    # 1. Формирование контекста

    revision = state.get("revisions", 0)

    context = {
        "current_agent": role,
        "revisions": revision,
        "status": state.get("status", "started")
    }

    messages = [
        SystemMessage(content=system_prompt),

        *state.get("messages", []),

        HumanMessage(
            content=(
                "Выполни обязанности текущего агента "
                "на основе истории взаимодействия. "
                "Используй последние актуальные "
                "результаты предыдущих агентов.\n\n"
                + json.dumps(
                    context,
                    ensure_ascii=False
                )
            )
        )
    ]

    # 2. Настройка структурированного вывода

    structured_llm = llm.with_structured_output(
        schema,
        method="json_schema",
        include_raw=True
    )

    # 3. Подготовка данных для Langfuse

    trace_input = [
        {
            "role": msg.type,
            "name": msg.name,
            "content": msg.content
        }
        for msg in messages
    ]

    # 4. Создание Span агента

    with observation(
        name=role,
        as_type="span",
        input=context,
        metadata={
            "agent": role,
            "revision": revision
        }
    ) as span:

        # 5. Создание Generation

        with observation(
            name=f"{role}_generation",
            as_type="generation",
            model=LLM_MODEL,
            input=trace_input,
            model_parameters={
                "temperature": TEMPERATURE,
                "num_ctx": NUM_CTX
            },
            metadata={
                "revision": revision,
                "response_schema": schema.__name__
            }
        ) as generation:

            # 6. Вызов LLM

            start_time = time.perf_counter()

            response = structured_llm.invoke(
                messages
            )

            latency = (
                time.perf_counter() - start_time
            )

            raw = response["raw"]
            parsed = response["parsed"]

            usage = raw.usage_metadata or {}

            # 7. Метрики потребления токенов

            metrics = {
                "agent": role,
                "revision": revision,

                "latency_sec": round(latency, 3),

                "input_tokens": usage.get(
                    "input_tokens"
                ),

                "output_tokens": usage.get(
                    "output_tokens"
                ),

                "total_tokens": usage.get(
                    "total_tokens"
                )
            }

            usage_details = {
                key: value

                for key, value in {
                    "input": usage.get(
                        "input_tokens"
                    ),
                    "output": usage.get(
                        "output_tokens"
                    ),
                    "total": usage.get(
                        "total_tokens"
                    )
                }.items()

                if value is not None
            }

            # 8. Отправка метрик в Langfuse

            if generation is not None:

                generation.update(
                    output=raw.content,
                    usage_details=usage_details
                )

            # 9. Валидация результата

            if parsed is None:

                error_message = str(
                    response["parsing_error"]
                )

                if generation is not None:

                    generation.update(
                        level="ERROR",
                        status_message=error_message
                    )

                raise ValueError(
                    f"{role}: Structured output failed. "
                    f"{error_message}"
                )

            result = parsed.model_dump()

        # 10. Завершение Span агента

        if span is not None:

            span.update(
                output=result,
                metadata=metrics
            )

    # 11. Формирование лога

    log = {
        "agent": role,
        "revision": revision,
        "result": result
    }

    # 12. Создание сообщения

    message = AIMessage(
        name=role,
        content=json.dumps(
            result,
            ensure_ascii=False
        )
    )

    print(
        f"[{role}] "
        f"Latency: {latency:.2f}s | "
        f"Tokens: {metrics['total_tokens']}"
    )

    return result, metrics, log, message