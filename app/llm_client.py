import os
from openai import OpenAI, AsyncOpenAI

def get_llm_settings():
    return {
        "model": os.getenv("LLM_MODEL", "deepseek/deepseek-v3.2"),
        "temperature": float(os.getenv("LLM_TEMPERATURE", 0.2)),
        "max_tokens": int(os.getenv("LLM_MAX_TOKENS", 700)),
    }

def get_llm_client():
    return OpenAI(
        api_key=os.getenv("LLM_API_KEY"),
        base_url=os.getenv("LLM_BASE_URL"),
    )


def get_async_llm_client():
    return AsyncOpenAI(
        api_key=os.getenv("LLM_API_KEY"),
        base_url=os.getenv("LLM_BASE_URL"),
    )
