import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from openai import OpenAI
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[3]
load_dotenv(BASE_DIR / ".env")

ModelTier = Literal["fast", "reasoning"]

# Approximate per-1M-token USD rates for local cost estimation
MODEL_RATES_USD = {
    "openai/gpt-oss-120b": (0.03, 0.15),
    "google/gemini-2.5-flash-lite": (0.10, 0.40),
    "openai/gpt-4.1-nano": (0.10, 0.40),
    "qwen/qwen3.8-flash": (0.15, 0.47),
    "openai/gpt-4o-mini": (0.15, 0.60),
    "qwen/qwen3.8-27b": (0.035, 1.50),
    "openai/gpt-4o": (2.50, 10.00),
    "anthropic/claude-3.5-sonnet": (3.00, 15.00),
}


@dataclass
class LLMCallResult:
    content: str
    model_used: str
    tier: ModelTier
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float

def _estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    in_rate, out_rate = MODEL_RATES_USD.get(model, (0.50, 1.50))
    return round((prompt_tokens * in_rate + completion_tokens * out_rate) / 1_000_000, 6)

def call_llm(
    system_prompt: str,
    user_prompt: str,
    tier: ModelTier = "fast",
    temperature: float = 0.0,
) -> LLMCallResult:
    fast_model = os.getenv("OPENROUTER_FAST_MODEL", "openai/gpt-4o-mini")
    reasoning_model = os.getenv("OPENROUTER_REASONING_MODEL", "anthropic/claude-3.5-sonnet")
    model = fast_model if tier == "fast" else reasoning_model

    client = OpenAI(
        base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
        api_key=os.getenv("OPENROUTER_API_KEY", ""),
    )
    resp = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        # stream=True,
    )
    usage = resp.usage
    p_tok = usage.prompt_tokens if usage else 0
    c_tok = usage.completion_tokens if usage else 0
    return LLMCallResult(
        content=resp.choices[0].message.content or "",
        model_used=model,
        tier=tier,
        prompt_tokens=p_tok,
        completion_tokens=c_tok,
        estimated_cost_usd=_estimate_cost(model, p_tok, c_tok),
    )