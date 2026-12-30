"""NVIDIA NIM hosted API provider (primary AI provider for BriefReady 3.0).

Uses NVIDIA's documented OpenAI-compatible hosted API endpoint:
https://integrate.api.nvidia.com/v1/chat/completions

Configuration (server-side only; no hardcoded model names or keys):
- BRIEFREADY_NVIDIA_API_KEY
- BRIEFREADY_NVIDIA_MODEL
- BRIEFREADY_NVIDIA_BASE_URL (optional, defaults to https://integrate.api.nvidia.com/v1)
"""

from __future__ import annotations

import os
from typing import Optional

import httpx

from ..models import AnalyzeResponse, HybridEnrichmentPayload
from .ai_base import ProviderNotConfiguredError, call_chat_completions, call_enrichment_completions

DEFAULT_NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"


class NvidiaProvider:
    """Primary AI provider targeting NVIDIA NIM hosted chat completions."""

    name: str = "nvidia"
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
        self._api_key = api_key if api_key is not None else os.getenv("BRIEFREADY_NVIDIA_API_KEY", "").strip()
        self._model = model if model is not None else os.getenv("BRIEFREADY_NVIDIA_MODEL", "").strip()
        raw_url = base_url if base_url is not None else os.getenv("BRIEFREADY_NVIDIA_BASE_URL", DEFAULT_NVIDIA_BASE_URL).strip()
        self._base_url = raw_url or DEFAULT_NVIDIA_BASE_URL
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
        return bool(self._api_key and self._model)

    def analyze(
        self,
        request_text: str,
        *,
        timeout_seconds: Optional[float] = None,
    ) -> AnalyzeResponse:
        if not self.is_configured:
            raise ProviderNotConfiguredError(
                "NVIDIA provider is not configured (missing BRIEFREADY_NVIDIA_API_KEY or BRIEFREADY_NVIDIA_MODEL)."
            )
        timeout = (
            timeout_seconds
            if timeout_seconds is not None
            else float(os.getenv("BRIEFREADY_LLM_TIMEOUT_SECONDS", "30"))
        )
        return call_chat_completions(
            provider_label="NVIDIA NIM",
            base_url=self._base_url,
            api_key=self._api_key,
            model=self._model,
            request_text=request_text,
            timeout_seconds=timeout,
            max_retries=self._max_retries,
            max_output_tokens=max(self._max_output_tokens, 2400),
            extra_body={
                "chat_template_kwargs": {"enable_thinking": False},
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
        """Compact hybrid enrichment call respecting remaining deadline budget."""
        if not self.is_configured:
            raise ProviderNotConfiguredError(
                "NVIDIA provider is not configured (missing BRIEFREADY_NVIDIA_API_KEY or BRIEFREADY_NVIDIA_MODEL)."
            )
        timeout = (
            timeout_seconds
            if timeout_seconds is not None
            else float(os.getenv("BRIEFREADY_LLM_TIMEOUT_SECONDS", "20"))
        )
        return call_enrichment_completions(
            provider_label="NVIDIA NIM",
            base_url=self._base_url,
            api_key=self._api_key,
            model=self._model,
            request_text=request_text,
            baseline_summary=baseline_summary,
            timeout_seconds=timeout,
            max_retries=0,
            max_output_tokens=min(self._max_output_tokens, 1100),
            extra_body={
                "chat_template_kwargs": {"enable_thinking": False},
                "response_format": {"type": "json_object"},
            },
            transport=self._transport,
        )
