from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any

from openai import APIError, AsyncOpenAI, RateLimitError
from pydantic import ValidationError

from app.core.config import settings
from app.core.exceptions import AIProviderError, RateLimitedError
from app.schemas.token import InsightSchema, Sentiment
from app.utils.logger import get_logger

logger = get_logger(__name__)


class AIInsightProvider(ABC):
    """Provider abstraction (OpenAI-compatible today; swap implementations via DI)."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        raise NotImplementedError

    @property
    @abstractmethod
    def model_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    async def generate_insight_json(self, *, system: str, user: str) -> InsightSchema:
        raise NotImplementedError


def _error_code(exc: APIError | RateLimitError) -> str | None:
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            code = err.get("code")
            return str(code) if code is not None else None
    return None


def _is_quota_exhausted(exc: APIError | RateLimitError) -> bool:
    code = (_error_code(exc) or "").lower()
    if code in {"insufficient_quota", "billing_hard_limit_reached"}:
        return True
    text = str(exc).lower()
    return "insufficient_quota" in text or "exceeded your current quota" in text


class OpenAICompatibleInsightProvider(AIInsightProvider):
    """OpenAI SDK configured for OpenAI-compatible servers (base_url optional)."""

    def __init__(self, *, api_key: str, model: str, base_url: str | None, provider_name: str) -> None:
        # Fail fast on 429/quota — no SDK auto-retries (they caused ~2min Swagger hangs).
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            max_retries=settings.AI_MAX_RETRIES,
            timeout=30.0,
        )
        self._model = model
        self._provider_name = provider_name
        self._api_key = api_key

    @property
    def provider_name(self) -> str:
        return self._provider_name

    @property
    def model_name(self) -> str:
        return self._model

    async def generate_insight_json(self, *, system: str, user: str) -> InsightSchema:
        if not self._api_key.strip():
            raise AIProviderError("AI_API_KEY is not configured")

        try:
            completion = await self._client.chat.completions.create(
                model=self._model,
                temperature=0.2,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
        except RateLimitError as e:
            if _is_quota_exhausted(e):
                raise AIProviderError(
                    "OpenAI quota exhausted ($0 credits). Add billing at platform.openai.com "
                    "or switch provider via AI_BASE_URL (e.g. Groq)."
                ) from e
            raise RateLimitedError("ai_provider") from e
        except APIError as e:
            if _is_quota_exhausted(e):
                raise AIProviderError(
                    "OpenAI quota exhausted ($0 credits). Add billing at platform.openai.com "
                    "or switch provider via AI_BASE_URL (e.g. Groq)."
                ) from e
            raise AIProviderError(str(e)) from e
        except Exception as e:  # noqa: BLE001 - boundary: translate to API error
            raise AIProviderError(f"unexpected failure: {e}") from e

        content = completion.choices[0].message.content
        if content is None:
            raise AIProviderError("empty model response")

        parsed = self._parse_json_payload(content)
        normalized = self._normalize_sentiment_dict(parsed)

        try:
            return InsightSchema.model_validate(normalized)
        except ValidationError:
            logger.warning("ai_insight_validation_fallback", extra={"structured": {"raw": content[:800]}})
            return InsightSchema(
                reasoning=str(normalized.get("reasoning", "Unable to validate model output; fallback used.")),
                sentiment=self._coerce_sentiment(str(normalized.get("sentiment", "Neutral"))),
            )

    def _parse_json_payload(self, content: str) -> dict[str, Any]:
        content_stripped = content.strip()
        try:
            obj = json.loads(content_stripped)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass

        match = re.search(r"\{[\s\S]*\}", content_stripped)
        if match:
            try:
                obj = json.loads(match.group(0))
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                pass

        raise AIProviderError("model did not return parseable JSON")

    def _normalize_sentiment_dict(self, obj: dict[str, Any]) -> dict[str, Any]:
        if "reasoning" not in obj:
            obj["reasoning"] = "No reasoning provided by model."
        if "sentiment" in obj:
            obj["sentiment"] = self._coerce_sentiment(str(obj["sentiment"]))
        else:
            obj["sentiment"] = "Neutral"
        return obj

    def _coerce_sentiment(self, raw: str) -> Sentiment:
        cleaned = raw.strip().lower()
        if cleaned in {"bull", "bullish", "positive", "up"}:
            return "Bullish"
        if cleaned in {"bear", "bearish", "negative", "down"}:
            return "Bearish"
        if cleaned in {"neutral", "flat", "sideways"}:
            return "Neutral"
        return "Neutral"


def get_default_ai_provider() -> AIInsightProvider:
    base_url = (settings.AI_BASE_URL or "").strip() or None
    return OpenAICompatibleInsightProvider(
        api_key=settings.AI_API_KEY,
        model=settings.AI_MODEL,
        base_url=base_url,
        provider_name=settings.AI_PROVIDER,
    )
