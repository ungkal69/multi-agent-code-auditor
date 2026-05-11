from fastapi.testclient import TestClient

from codeaudit.server import app

client = TestClient(app)


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_audit_snippet():
    code = (
        "import os\n"  # unused import
        "def fetch(items=[]):\n"
        "    try:\n"
        "        return items\n"
        "    except:\n"
        "        print('oops')\n"
    )
    res = client.post("/api/audit/snippet", json={"code": code})
    assert res.status_code == 200
    body = res.json()
    assert body["issues_found"] > 0
    assert len(body["analyzed"]) == len(body["proposals"]) == len(body["verifications"])


def test_audit_snippet_rejects_empty():
    res = client.post("/api/audit/snippet", json={"code": ""})
    assert res.status_code == 400
