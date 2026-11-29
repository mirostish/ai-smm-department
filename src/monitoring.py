import os

from contextlib import contextmanager
from functools import lru_cache

from langfuse import get_client

from src.config import LANGFUSE_ENABLED


@lru_cache(maxsize=1)
def get_monitoring_client():

    if not LANGFUSE_ENABLED:
        return None

    required_keys = [
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
        "LANGFUSE_BASE_URL"
    ]

    missing_keys = [
        key for key in required_keys
        if not os.getenv(key)
    ]

    if missing_keys:
        raise RuntimeError(
            f"Missing Langfuse settings: {missing_keys}"
        )

    client = get_client()

    return client


@contextmanager
def observation(name, as_type="span", **kwargs):

    client = get_monitoring_client()

    if client is None:

        yield None

    else:

        with client.start_as_current_observation(
            name=name,
            as_type=as_type,
            **kwargs
        ) as obs:

            yield obs


def check_connection():

    client = get_monitoring_client()

    if client is None:

        print("Langfuse monitoring disabled")
        return

    if not client.auth_check():

        raise RuntimeError(
            "Langfuse authentication failed"
        )

    print("Langfuse connected successfully")


def flush_monitoring():

    client = get_monitoring_client()

    if client is not None:

        client.flush()