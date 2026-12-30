import asyncio
from typing import Optional

import httpx

from app.core.config import settings
from app.core.exceptions import AppError, LLMNotConfiguredError
from app.integrations.llm.base import LLMProvider, LLMResponse


class GeminiProvider(LLMProvider):
    provider_name = "gemini"
    default_model = "gemini-flash-latest"

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> LLMResponse:
        api_key = settings.gemini_api_key
        if not api_key:
            raise LLMNotConfiguredError("GEMINI_API_KEY is not configured.")
        model_id = model or settings.llm_model or self.default_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"

        payload: dict = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if json_mode:
            payload["generationConfig"]["responseMimeType"] = "application/json"
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        last_err: Optional[Exception] = None
        for attempt in range(settings.llm_max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                    # Pass key in header (never in URL query string) so it never leaks into error logs
                    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
                    resp = await client.post(url, headers=headers, json=payload)
                    if resp.status_code == 400 and json_mode:
                        payload["generationConfig"].pop("responseMimeType", None)
                        resp = await client.post(url, headers=headers, json=payload)
                    if resp.status_code >= 400:
                        raise RuntimeError(f"HTTP {resp.status_code} for model {model_id}")
                    data = resp.json()
                candidates = data.get("candidates") or []
                parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
                text = "".join(p.get("text", "") for p in parts)
                usage = data.get("usageMetadata") or {}
                return LLMResponse(
                    content=text,
                    provider=self.provider_name,
                    model=model_id,
                    prompt_tokens=int(usage.get("promptTokenCount", 0) or 0),
                    completion_tokens=int(usage.get("candidatesTokenCount", 0) or 0),
                    total_tokens=int(usage.get("totalTokenCount", 0) or 0),
                )
            except Exception as exc:
                last_err = exc
                if attempt < settings.llm_max_retries:
                    await asyncio.sleep(0.6 * (2**attempt))
        raise AppError(f"Gemini provider request failed: {last_err}", code="llm_provider_error", status_code=502)


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, provider_name: str, base_url: str, api_key: Optional[str], default_model: str):
        self.provider_name = provider_name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.default_model = default_model

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> LLMResponse:
        if not self.api_key:
            raise LLMNotConfiguredError(f"API key for {self.provider_name} is not configured.")
        model_id = model or self.default_model
        url = f"{self.base_url}/chat/completions"

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: dict = {
            "model": model_id,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        last_err: Optional[Exception] = None
        for attempt in range(settings.llm_max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                    resp = await client.post(url, headers=headers, json=payload)
                    if resp.status_code == 400 and json_mode and "response_format" in payload:
                        payload.pop("response_format", None)
                        resp = await client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                choices = data.get("choices") or []
                msg = (choices[0].get("message") or {}) if choices else {}
                text = str(msg.get("content") or msg.get("reasoning") or "")
                usage = data.get("usage") or {}
                return LLMResponse(
                    content=text,
                    provider=self.provider_name,
                    model=model_id,
                    prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
                    completion_tokens=int(usage.get("completion_tokens", 0) or 0),
                    total_tokens=int(usage.get("total_tokens", 0) or 0),
                )
            except Exception as exc:
                last_err = exc
                if attempt < settings.llm_max_retries:
                    await asyncio.sleep(0.6 * (2**attempt))
        raise AppError(
            f"{self.provider_name} provider request failed: {last_err}",
            code="llm_provider_error",
            status_code=502,
        )


def get_provider_instance(provider_name: str) -> LLMProvider:
    name = (provider_name or "").strip().lower()
    if name == "gemini":
        return GeminiProvider()
    if name == "groq":
        return OpenAICompatibleProvider(
            provider_name="groq",
            base_url="https://api.groq.com/openai/v1",
            api_key=settings.groq_api_key,
            default_model="openai/gpt-oss-120b",
        )
    if name == "openrouter":
        return OpenAICompatibleProvider(
            provider_name="openrouter",
            base_url=settings.openrouter_base_url,
            api_key=settings.openrouter_api_key,
            default_model="nvidia/nemotron-3.5-super-vl:free",
        )
    raise LLMNotConfiguredError(f"Unsupported LLM provider: {name}")


def get_llm_provider(task: str = "default") -> LLMProvider:
    active = settings.get_active_llm_provider()
    if not active:
        raise LLMNotConfiguredError()
    return get_provider_instance(active)


async def generate_with_failover(
    prompt: str,
    *,
    system_prompt: Optional[str] = None,
    task: str = "default",
    temperature: float = 0.2,
    max_tokens: int = 2048,
    json_mode: bool = False,
) -> tuple[LLMResponse, int, bool]:
    """
    Execute an LLM request with automatic failover across configured providers
    (Gemini 2.5 Flash -> Groq openai/gpt-oss-120b -> OpenRouter free).
    """
    providers = settings.get_configured_llm_providers()
    if not providers:
        raise LLMNotConfiguredError()

    last_err: Optional[Exception] = None
    for idx, pname in enumerate(providers):
        inst = get_provider_instance(pname)
        model = settings.get_model_for_provider(pname, task)
        try:
            resp = await inst.generate(
                prompt,
                system_prompt=system_prompt,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                json_mode=json_mode,
            )
            return resp, idx + 1, idx > 0
        except LLMNotConfiguredError:
            continue
        except Exception as exc:
            last_err = exc
            continue
    raise AppError(
        f"All configured LLM providers failed: {last_err}",
        code="llm_all_providers_failed",
        status_code=502,
    )


def get_model_for_task(task: str) -> Optional[str]:
    if task == "summary" and settings.llm_model_summary:
        return settings.llm_model_summary
    if task == "gap" and settings.llm_model_gap:
        return settings.llm_model_gap
    if task == "review" and settings.llm_model_review:
        return settings.llm_model_review
    return settings.llm_model or "gemini-2.5-flash"
