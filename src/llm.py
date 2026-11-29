from langchain_ollama import ChatOllama

from src.config import (
    LLM_MODEL,
    OLLAMA_BASE_URL,
    TEMPERATURE,
    NUM_CTX
)


def get_llm():

    return ChatOllama(
        model=LLM_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=TEMPERATURE,
        num_ctx=NUM_CTX,
        reasoning=False
    )


llm = get_llm()