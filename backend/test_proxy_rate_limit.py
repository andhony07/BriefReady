"""Regression tests for proxy IP parsing and AI rate limiting (Phase 2)."""

from __future__ import annotations

import os
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from app import main


def _make_request(peer_ip: str, xff: str | None = None):
    headers = {}
    if xff is not None:
        headers["x-forwarded-for"] = xff
    return SimpleNamespace(
        client=SimpleNamespace(host=peer_ip),
        headers=headers,
    )


def _reset_rate_limiters() -> None:
    with main._rate_lock:
        main._ip_hits.clear()
        main._global_hits.clear()


def test_1_untrusted_peer_ignores_spoofed_xff() -> None:
    with patch.dict(
        os.environ,
        {"BRIEFREADY_TRUSTED_PROXIES": "", "BRIEFREADY_TRUSTED_PROXY_HOPS": "0"},
        clear=False,
    ):
        req = _make_request("198.51.100.7", "1.2.3.4, 5.6.7.8")
        assert main._client_ip(req) == "198.51.100.7"
    print("PASS test_1_untrusted_peer_ignores_spoofed_xff")


def test_2_trusted_proxy_uses_rightmost_hop_not_spoofed_left() -> None:
    with patch.dict(
        os.environ,
        {"BRIEFREADY_TRUSTED_PROXIES": "10.0.0.1", "BRIEFREADY_TRUSTED_PROXY_HOPS": "0"},
        clear=False,
    ):
        # Attacker spoofs leftmost IP 1.2.3.4; Render proxy appends true IP 203.0.113.5
        req = _make_request("10.0.0.1", "1.2.3.4, 203.0.113.5")
        assert main._client_ip(req) == "203.0.113.5"
    print("PASS test_2_trusted_proxy_uses_rightmost_hop_not_spoofed_left")


def test_3_dynamic_render_hop_mode_isolates_visitors_and_blocks_spoofing() -> None:
    _reset_rate_limiters()
    with patch.dict(
        os.environ,
        {
            "BRIEFREADY_TRUSTED_PROXIES": "",
            "BRIEFREADY_TRUSTED_PROXY_HOPS": "1",
            "BRIEFREADY_RATE_LIMIT_PER_MIN": "2",
            "BRIEFREADY_GLOBAL_AI_LIMIT_PER_MIN": "10",
        },
        clear=False,
    ):
        # Visitor A tries spoofing leftmost IP across attempts -> still rate-limited as 203.0.113.5
        main._enforce_ai_rate_limit(_make_request("10.9.9.9", "1.1.1.1, 203.0.113.5"))
        main._enforce_ai_rate_limit(_make_request("10.9.9.9", "8.8.8.8, 203.0.113.5"))
        try:
            main._enforce_ai_rate_limit(_make_request("10.9.9.9", "9.9.9.9, 203.0.113.5"))
            raise AssertionError("Expected 429 for spoofed retries from same real IP")
        except HTTPException as exc:
            assert exc.status_code == 429

        # Visitor B (different real IP) is NOT blocked by Visitor A
        main._enforce_ai_rate_limit(_make_request("10.9.9.9", "203.0.113.9"))
    print("PASS test_3_dynamic_render_hop_mode_isolates_visitors_and_blocks_spoofing")


def test_4_malformed_xff_falls_back_to_peer_ip() -> None:
    with patch.dict(
        os.environ,
        {"BRIEFREADY_TRUSTED_PROXIES": "10.0.0.1", "BRIEFREADY_TRUSTED_PROXY_HOPS": "1"},
        clear=False,
    ):
        req = _make_request("10.0.0.1", "not-an-ip, <script>")
        assert main._client_ip(req) == "10.0.0.1"
    print("PASS test_4_malformed_xff_falls_back_to_peer_ip")


def test_5_global_limit_enforced_across_distinct_ips() -> None:
    _reset_rate_limiters()
    with patch.dict(
        os.environ,
        {
            "BRIEFREADY_TRUSTED_PROXY_HOPS": "1",
            "BRIEFREADY_RATE_LIMIT_PER_MIN": "10",
            "BRIEFREADY_GLOBAL_AI_LIMIT_PER_MIN": "3",
        },
        clear=False,
    ):
        main._enforce_ai_rate_limit(_make_request("10.0.0.1", "203.0.113.1"))
        main._enforce_ai_rate_limit(_make_request("10.0.0.1", "203.0.113.2"))
        main._enforce_ai_rate_limit(_make_request("10.0.0.1", "203.0.113.3"))
        try:
            main._enforce_ai_rate_limit(_make_request("10.0.0.1", "203.0.113.4"))
            raise AssertionError("Expected global 429")
        except HTTPException as exc:
            assert exc.status_code == 429
    print("PASS test_5_global_limit_enforced_across_distinct_ips")


if __name__ == "__main__":
    test_1_untrusted_peer_ignores_spoofed_xff()
    test_2_trusted_proxy_uses_rightmost_hop_not_spoofed_left()
    test_3_dynamic_render_hop_mode_isolates_visitors_and_blocks_spoofing()
    test_4_malformed_xff_falls_back_to_peer_ip()
    test_5_global_limit_enforced_across_distinct_ips()
    print("ALL PROXY & RATE-LIMIT TESTS PASSED")
