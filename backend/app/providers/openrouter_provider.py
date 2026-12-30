"""OpenRouter secondary AI provider — strictly FREE models only.

Configuration (server-side only; no paid models allowed):
- BRIEFREADY_OPENROUTER_API_KEY
- BRIEFREADY_OPENROUTER_MODEL  (MUST end with ':free' or equal 'openrouter/free')
- BRIEFREADY_OPENROUTER_BASE_URL (optional, defaults to https://openrouter.ai/api/v1)
"""

from __future__ import annotations

import os
from typing import Optional

import httpx

from ..models import AnalyzeResponse, HybridEnrichmentPayload
from .ai_base import (
    ProviderConfigValidationError,
    ProviderNotConfiguredError,
    call_chat_completions,
    call_enrichment_completions,
)

DEFAULT_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def is_free_openrouter_model(model_id: str) -> bool:
    """Return True strictly for explicitly free OpenRouter model IDs."""
    cleaned = model_id.strip()
    if not cleaned:
        return False
    return cleaned == "openrouter/free" or cleaned.endswith(":free")


class OpenRouterProvider:
    """Secondary AI provider restricted strictly to free OpenRouter models."""

    name: str = "openrouter"
    default_mode: str = "ai"

    def __init__(
        self,
        *,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        max_retries: Optional[int] = None,
        max_output_tokens: Optional[int] = None,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._api_key = (
            api_key if api_key is not None else os.getenv("BRIEFREADY_OPENROUTER_API_KEY", "").strip()
        )
        raw_model = (
            model if model is not None else os.getenv("BRIEFREADY_OPENROUTER_MODEL", "").strip()
        )
        if raw_model and not is_free_openrouter_model(raw_model):
            raise ProviderConfigValidationError(
                f"Rejected OpenRouter model '{raw_model}': only free models ending in ':free' "
                "or 'openrouter/free' are permitted."
            )
        self._model = raw_model
        raw_url = (
            base_url
            if base_url is not None
            else os.getenv("BRIEFREADY_OPENROUTER_BASE_URL", DEFAULT_OPENROUTER_BASE_URL).strip()
        )
        self._base_url = raw_url or DEFAULT_OPENROUTER_BASE_URL
        self._max_retries = (
            max_retries
            if max_retries is not None
            else int(os.getenv("BRIEFREADY_LLM_MAX_RETRIES", "1"))
        )
        self._max_output_tokens = (
            max_output_tokens
            if max_output_tokens is not None
            else int(os.getenv("BRIEFREADY_LLM_MAX_OUTPUT_TOKENS", "1800"))
        )
        self._transport = transport

    @property
    def model(self) -> Optional[str]:
        return self._model or None

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key and self._model and is_free_openrouter_model(self._model))

    def analyze(
        self,
        request_text: str,
        *,
        timeout_seconds: Optional[float] = None,
    ) -> AnalyzeResponse:
        if not self.is_configured:
            raise ProviderNotConfiguredError(
                "OpenRouter provider is not configured (missing BRIEFREADY_OPENROUTER_API_KEY or free BRIEFREADY_OPENROUTER_MODEL)."
            )
        timeout = (
            timeout_seconds
            if timeout_seconds is not None
            else float(os.getenv("BRIEFREADY_LLM_TIMEOUT_SECONDS", "30"))
        )
        return call_chat_completions(
            provider_label="OpenRouter",
            base_url=self._base_url,
            api_key=self._api_key,
            model=self._model,
            request_text=request_text,
            timeout_seconds=timeout,
            max_retries=self._max_retries,
            max_output_tokens=max(self._max_output_tokens, 2400),
            extra_headers={
                "X-Title": "BriefReady",
            },
            extra_body={
                "reasoning": {"enabled": False},
                "response_format": {"type": "json_object"},
            },
            transport=self._transport,
        )

    def enrich(
        self,
        request_text: str,
        baseline_summary: dict,
        *,
        timeout_seconds: Optional[float] = None,
    ) -> HybridEnrichmentPayload:
        """Compact hybrid enrichment call strictly using free OpenRouter models."""
        if not self.is_configured:
            raise ProviderNotConfiguredError(
                "OpenRouter provider is not configured (missing BRIEFREADY_OPENROUTER_API_KEY or free BRIEFREADY_OPENROUTER_MODEL)."
            )
        timeout = (
            timeout_seconds
            if timeout_seconds is not None
            else float(os.getenv("BRIEFREADY_LLM_TIMEOUT_SECONDS", "20"))
        )
        return call_enrichment_completions(
            provider_label="OpenRouter",
            base_url=self._base_url,
            api_key=self._api_key,
            model=self._model,
            request_text=request_text,
            baseline_summary=baseline_summary,
            timeout_seconds=timeout,
            max_retries=0,
            max_output_tokens=min(self._max_output_tokens, 1100),
            extra_headers={"X-Title": "BriefReady"},
            extra_body={
                "reasoning": {"enabled": False},
                "response_format": {"type": "json_object"},
            },
            transport=self._transport,
        )
