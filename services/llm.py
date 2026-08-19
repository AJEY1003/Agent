import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

def get_llm():
    """
    Centralized abstraction for LLM providers.
    Currently supports OpenRouter (configured via .env) and standard OpenAI.
    """
    provider = os.getenv("LLM_PROVIDER", "openai").lower()
    model_name = os.getenv("LLM_MODEL", "gpt-4o-mini")
    
    if provider == "openrouter":
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable is missing.")
        return ChatOpenAI(
            api_key=api_key,
            model=model_name,
            max_tokens=4000,
            base_url="https://openrouter.ai/api/v1"
        )
    else:
        # Standard OpenAI fallback
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is missing.")
        return ChatOpenAI(api_key=api_key, model=model_name)
