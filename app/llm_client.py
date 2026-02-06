import os
from openai import OpenAI

def get_llm_client() -> OpenAI:
    base_url = os.getenv("LLM_BASE_URL")
    api_key = os.getenv("LLM_API_KEY")
    if not base_url or not api_key:
        raise RuntimeError("Missing LLM_BASE_URL or LLM_API_KEY in environment.")
    return OpenAI(base_url=base_url, api_key=api_key)

def get_llm_settings():
    return {
        "model": os.getenv("LLM_MODEL"),
        "temperature": float(os.getenv("LLM_TEMPERATURE", "0.2")),
        "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "50")),
    }
