"""BriefReady 3.0 analysis providers package."""

from .base import AnalysisProvider
from .nvidia_provider import NvidiaProvider
from .openrouter_provider import OpenRouterProvider, is_free_openrouter_model
from .orchestrator import ProviderOrchestrator
from .registry import (
    DEFAULT_ANALYSIS_MODE,
    ProviderRegistry,
    get_default_provider,
    get_registry,
)
from .rule_based import RuleBasedProvider

__all__ = [
    "AnalysisProvider",
    "DEFAULT_ANALYSIS_MODE",
    "NvidiaProvider",
    "OpenRouterProvider",
    "ProviderOrchestrator",
    "ProviderRegistry",
    "RuleBasedProvider",
    "get_default_provider",
    "get_registry",
    "is_free_openrouter_model",
]
