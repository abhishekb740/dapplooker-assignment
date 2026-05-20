from __future__ import annotations

from typing import Any, Mapping

import httpx
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.exceptions import ExternalServiceError, RateLimitedError
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _should_retry(exc: BaseException) -> bool:
    if isinstance(exc, (httpx.TimeoutException, httpx.ConnectError, httpx.ReadError, httpx.WriteError)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in {408, 425, 429, 500, 502, 503, 504}
    return False


class BaseHttpClient:
    """Shared httpx configuration: timeouts + retries + consistent error mapping."""

    def __init__(self, *, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=httpx.Timeout(settings.HTTP_TIMEOUT_SECONDS),
            headers={"User-Agent": settings.APP_NAME},
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    @retry(
        reraise=True,
        stop=stop_after_attempt(settings.HTTP_MAX_RETRIES),
        wait=wait_exponential(multiplier=0.4, min=0.4, max=8.0),
        retry=retry_if_exception(_should_retry),
    )
    async def _request(
        self,
        method: str,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: Any | None = None,
        service_name: str,
    ) -> httpx.Response:
        try:
            response = await self._client.request(method, url, params=params, json=json_body)
        except httpx.TimeoutException as e:
            raise ExternalServiceError(service_name, f"timeout: {e}") from e
        except httpx.TransportError as e:
            raise ExternalServiceError(service_name, f"transport error: {e}") from e

        if response.status_code == 429:
            raise RateLimitedError(service_name)

        # Retry policy handles some statuses; if we land here with retryable, tenacity may retry.
        if response.status_code >= 400:
            # Don't log huge bodies
            body_preview = response.text[:500]
            logger.warning(
                "http_error_response",
                extra={
                    "structured": {
                        "service": service_name,
                        "status_code": response.status_code,
                        "url": str(response.request.url),
                        "body_preview": body_preview,
                    }
                },
            )

        response.raise_for_status()
        return response
