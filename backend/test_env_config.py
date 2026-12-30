"""Tests for explicit `backend/.env` loading and environment precedence."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from app.config import DEFAULT_ENV_PATH, load_environment
from app.providers import ProviderOrchestrator


def test_default_env_path_is_backend_dot_env() -> None:
    assert DEFAULT_ENV_PATH.name == ".env"
    assert DEFAULT_ENV_PATH.parent.name == "backend"
    print("PASS test_default_env_path_is_backend_dot_env")


def test_system_env_precedence_and_cwd_independence() -> None:
    original_cwd = os.getcwd()
    key_a = "BRIEFREADY_TEST_ENV_A"
    key_b = "BRIEFREADY_TEST_ENV_B"
    os.environ[key_a] = "from_system"
    os.environ.pop(key_b, None)

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text(f"{key_a}=from_dotenv\n{key_b}=from_dotenv\n", encoding="utf-8")

            try:
                # Change CWD to an unrelated directory to prove path resolution is CWD-independent
                os.chdir(tmpdir)
                loaded = load_environment(env_file, force=True)
                assert loaded is True
                # Existing system env var MUST NOT be overwritten
                assert os.environ[key_a] == "from_system"
                # Missing env var MUST be loaded from .env
                assert os.environ[key_b] == "from_dotenv"
            finally:
                os.chdir(original_cwd)
    finally:
        os.environ.pop(key_a, None)
        os.environ.pop(key_b, None)
    print("PASS test_system_env_precedence_and_cwd_independence")


def test_missing_env_file_is_safe() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        missing = Path(tmpdir) / "does_not_exist.env"
        assert load_environment(missing, force=True) is False
    print("PASS test_missing_env_file_is_safe")


def test_health_never_exposes_secret_values() -> None:
    # Verify orchestrator status summary contains no key values or raw secret fields
    orch = ProviderOrchestrator()
    summary = orch.status_summary()
    serialized = str(summary).lower()
    assert "api_key" not in serialized
    nv_key = os.getenv("BRIEFREADY_NVIDIA_API_KEY", "").strip()
    or_key = os.getenv("BRIEFREADY_OPENROUTER_API_KEY", "").strip()
    if nv_key and len(nv_key) >= 8:
        assert nv_key not in str(summary)
    if or_key and len(or_key) >= 8:
        assert or_key not in str(summary)
    assert summary["default_mode"] == "rule_based"
    assert summary["fallback_chain"] == ["nvidia", "openrouter", "rule_based_nlp"]
    print("PASS test_health_never_exposes_secret_values")


if __name__ == "__main__":
    test_default_env_path_is_backend_dot_env()
    test_system_env_precedence_and_cwd_independence()
    test_missing_env_file_is_safe()
    test_health_never_exposes_secret_values()
    print("ALL ENV CONFIG TESTS PASSED")
