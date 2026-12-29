"""Automated verification suite for BriefReady 2.1 backend & NLP intelligence."""

from __future__ import annotations

import io
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    res = client.get("/api/health")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "sqlite"
    print("PASS test_health")


def test_1_business_website_and_unclear_deadline() -> None:
    res = client.post(
        "/api/analyze",
        json={"request_text": "Build a modern website quickly for my business.", "save_to_history": False},
    )
    assert res.status_code == 200, res.text
    data = res.json()

    conf_titles = [c["title"] for c in data["confirmed"]]
    uncl_evidence = [u["evidence"].lower() for u in data["unclear"]]
    miss_titles = [m["title"] for m in data["missing"]]

    assert any("website" in t.lower() for t in conf_titles), conf_titles
    assert any("business" in t.lower() for t in conf_titles), conf_titles
    assert "modern" in uncl_evidence, uncl_evidence
    assert "quickly" in uncl_evidence, uncl_evidence
    assert all(c["classification"] == "explicit" for c in data["confirmed"])
    assert all(u["classification"] == "pending" for u in data["unclear"])
    assert all(m["classification"] == "pending" for m in data["missing"])
    for expected in [
        "Number of pages",
        "Required functionality",
        "Target audience",
        "Content provider",
        "Delivery date",
        "Acceptance criteria",
    ]:
        assert expected in miss_titles, (expected, miss_titles)
    assert data["project_overview"]["delivery_date"] == "To be confirmed."
    # Unclear deadline is a scope tension, NOT a contradiction
    assert any(i["issue_type"] == "scope_tension" for i in data["conflicts"]), data["conflicts"]
    assert not any(i["issue_type"] == "contradiction" for i in data["conflicts"]), data["conflicts"]
    print("PASS test_1_business_website_and_unclear_deadline")


def test_2_portfolio_with_date() -> None:
    res = client.post(
        "/api/analyze",
        json={
            "request_text": "Create a three-page portfolio website with a contact form. Deliver it by February 15.",
            "save_to_history": False,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()

    conf_titles = [c["title"] for c in data["confirmed"]]
    miss_titles = [m["title"] for m in data["missing"]]

    assert any("portfolio" in t.lower() for t in conf_titles), conf_titles
    assert any("3 pages" in t.lower() for t in conf_titles), conf_titles
    assert any("contact form" in t.lower() for t in conf_titles), conf_titles
    assert "Number of pages" not in miss_titles, miss_titles
    assert "Delivery date" not in miss_titles, miss_titles
    assert "February 15" in data["project_overview"]["delivery_date"]
    print("PASS test_2_portfolio_with_date")


def test_3_mobile_app_missing_auth_details() -> None:
    res = client.post(
        "/api/analyze",
        json={
            "request_text": "Develop a simple mobile application with login and payment functionality.",
            "save_to_history": False,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()

    miss_titles = [m["title"] for m in data["missing"]]
    assert "Target platforms (iOS / Android)" in miss_titles, miss_titles
    assert "Authentication method & user roles" in miss_titles, miss_titles
    assert any(i["issue_type"] == "scope_tension" and "simple" in i["title"].lower() for i in data["conflicts"])
    print("PASS test_3_mobile_app_missing_auth_details")


def test_4_ecommerce_without_online_payment_not_contradiction() -> None:
    res = client.post(
        "/api/analyze",
        json={
            "request_text": "Build an e-commerce website, but do not include online payment.",
            "save_to_history": False,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()

    explicit = [c for c in data["confirmed"] if c["classification"] == "explicit"]
    excluded = [c for c in data["confirmed"] if c["classification"] == "excluded"]
    miss_titles = [m["title"] for m in data["missing"]]
    deliv_titles = [d["title"].lower() for d in data["deliverables"]]

    assert any("e-commerce" in c["title"].lower() for c in explicit), explicit
    assert any("payment" in c["title"].lower() for c in excluded), excluded
    assert "Payment / order completion method" in miss_titles, miss_titles
    assert not any("payment" in t for t in deliv_titles), deliv_titles
    # MUST NOT classify e-commerce without online payment as a contradiction
    assert not any(i["issue_type"] == "contradiction" for i in data["conflicts"]), data["conflicts"]
    assert any(i["issue_type"] == "missing_clarification" for i in data["conflicts"]), data["conflicts"]
    print("PASS test_4_ecommerce_without_online_payment_not_contradiction")


def test_5_contradictory_requirements() -> None:
    # Direct opposing clauses
    res1 = client.post(
        "/api/analyze",
        json={
            "request_text": "Build a web application with user login. Do not include user login.",
            "save_to_history": False,
        },
    )
    assert res1.status_code == 200, res1.text
    data1 = res1.json()
    assert any(i["issue_type"] == "contradiction" for i in data1["conflicts"]), data1["conflicts"]

    # Static / no backend with stateful features
    res2 = client.post(
        "/api/analyze",
        json={
            "request_text": "Build a static website with no backend, including user login and booking system.",
            "save_to_history": False,
        },
    )
    assert res2.status_code == 200, res2.text
    data2 = res2.json()
    assert any(i["issue_type"] == "contradiction" for i in data2["conflicts"]), data2["conflicts"]
    print("PASS test_5_contradictory_requirements")


def test_6_duplicates_and_conditionals() -> None:
    res = client.post(
        "/api/analyze",
        json={
            "request_text": "Build a website with a contact form. Add a contact form on the footer. Maybe add live chat later if budget allows.",
            "save_to_history": False,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()

    assert data["summary"]["duplicates_removed"] >= 1, data["summary"]
    contact_matches = [c for c in data["confirmed"] if "contact form" in c["title"].lower()]
    assert len(contact_matches) == 1, contact_matches
    assert any("chat" in u["title"].lower() and u["classification"] == "pending" for u in data["unclear"]), data["unclear"]
    print("PASS test_6_duplicates_and_conditionals")


def test_7_inferred_vs_explicit_tasks() -> None:
    res = client.post(
        "/api/analyze",
        json={
            "request_text": "Create a three-page portfolio website with a contact form.",
            "save_to_history": False,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()

    tasks = data["development_tasks"]
    assert len(tasks) >= 4
    explicit_tasks = [t for t in tasks if t["classification"] == "explicit"]
    inferred_tasks = [t for t in tasks if t["classification"] == "inferred"]
    assert explicit_tasks and inferred_tasks
    # Inferred tasks must NEVER be marked confirmed
    for t in inferred_tasks:
        assert t["status"] == "to_be_confirmed", t
        assert t["reason"], t
    for t in tasks:
        assert t["title"] and t["phase"] and t["priority"] and t["reason"], t
    assert len(data["roadmap"]) == 4
    assert all("To be confirmed" in p["timing_label"] for p in data["roadmap"])
    print("PASS test_7_inferred_vs_explicit_tasks")


def test_8_empty_invalid_and_uploads() -> None:
    assert client.post("/api/analyze", json={"request_text": "   "}).status_code == 422
    assert client.post("/api/analyze", json={"request_text": "Hi"}).status_code == 422

    res_txt = client.post(
        "/api/upload",
        files={"file": ("brief.txt", b"Build a modern portfolio website with a contact form.", "text/plain")},
    )
    assert res_txt.status_code == 200
    assert client.post(
        "/api/upload",
        files={"file": ("bad.exe", b"x", "application/octet-stream")},
    ).status_code == 400

    from docx import Document

    doc = Document()
    doc.add_paragraph("Build a three-page website with a contact form by March 10.")
    buf = io.BytesIO()
    doc.save(buf)
    res_docx = client.post(
        "/api/upload",
        files={
            "file": (
                "brief.docx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert res_docx.status_code == 200
    assert "March 10" in res_docx.json()["extracted_text"]
    print("PASS test_8_empty_invalid_and_uploads")


if __name__ == "__main__":
    test_health()
    test_1_business_website_and_unclear_deadline()
    test_2_portfolio_with_date()
    test_3_mobile_app_missing_auth_details()
    test_4_ecommerce_without_online_payment_not_contradiction()
    test_5_contradictory_requirements()
    test_6_duplicates_and_conditionals()
    test_7_inferred_vs_explicit_tasks()
    test_8_empty_invalid_and_uploads()
    print("ALL BRIEFREADY 2.1 BACKEND TESTS PASSED")
