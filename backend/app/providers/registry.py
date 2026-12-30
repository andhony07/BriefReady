"""Extensible provider registry for BriefReady 3.0."""

from __future__ import annotations

from ..config import load_environment
from .base import AnalysisProvider
from .nvidia_provider import NvidiaProvider
from .openrouter_provider import OpenRouterProvider
from .rule_based import RuleBasedProvider

load_environment()

DEFAULT_ANALYSIS_MODE = "rule_based"


class ProviderRegistry:
    """Holds registered AnalysisProvider implementations keyed by name."""

    def __init__(self) -> None:
        self._providers: dict[str, AnalysisProvider] = {}
        self.register(DEFAULT_ANALYSIS_MODE, RuleBasedProvider())
        self.register("nvidia", NvidiaProvider())
        try:
            self.register("openrouter", OpenRouterProvider())
        except ValueError:
            # Paid/invalid model ID configured in env: leave unregistered safely.
            pass

    def register(self, key: str, provider: AnalysisProvider) -> None:
        self._providers[key] = provider

    def get(self, key: str = DEFAULT_ANALYSIS_MODE) -> AnalysisProvider:
        if key not in self._providers:
            raise KeyError(f"Analysis provider '{key}' is not registered.")
        return self._providers[key]

    def list_registered(self) -> list[str]:
        return sorted(self._providers.keys())

    def get_default(self) -> AnalysisProvider:
        return self._providers[DEFAULT_ANALYSIS_MODE]


_default_registry = ProviderRegistry()


def get_registry() -> ProviderRegistry:
    """Return the process-wide default ProviderRegistry."""
    return _default_registry


def get_default_provider() -> AnalysisProvider:
    """Return the default deterministic provider (`rule_based`)."""
    return _default_registry.get_default()
