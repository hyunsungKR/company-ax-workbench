import json
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from sales_followup.web import create_server


def test_replay_review_and_save_in_separate_database(tmp_path, monkeypatch):
    monkeypatch.setenv("SALES_CRM_DB_PATH", str(tmp_path / "crm.sqlite3"))
    with create_server() as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f"http://127.0.0.1:{server.server_port}"

        def request(path, data=None):
            message = Request(base + path)
            if data is not None:
                message.data = json.dumps(data).encode()
                message.add_header("Content-Type", "application/json")
                message.add_header("X-Workshop-Token", token)
            with urlopen(message, timeout=5) as response:
                return json.load(response)

        try:
            for path in ("/", "/style.css", "/app.js"):
                with urlopen(base + path, timeout=5) as response:
                    assert response.status == 200
            workspace = request("/api/workspace")
            token = workspace["token"]
            assert len(workspace["meetings"]) == 8
            loaded = request("/api/analyze", {"meeting": "M06", "mode": "replay"})
            kinds = [item["kind"] for item in loaded["report"]["items"]]
            assert kinds.count("next_contact") == 2
            assert len(loaded["calls"]) >= 4
            with pytest.raises(HTTPError) as failure:
                request("/api/approve", {"run": loaded["run"], "items": [
                    {"number": kinds.index("open_item") + 1, "text": "pending"}
                ]})
            assert failure.value.code == 400
            result = request("/api/approve", {"run": loaded["run"], "items": [
                {"number": kinds.index("task") + 1, "text": "reviewed"}
            ]})
            assert result["saved"] == 1
            crm = "/api/crm?id=" + result["company"] + "&mode="
            replay = request(crm + "replay")
            assert replay["contacts"] and replay["opportunities"]
            assert [record["text"] for record in replay["records"]] == ["reviewed"]
            assert not request(crm + "live")["records"]
        finally:
            server.shutdown()
            worker.join()

    # A live connection would keep this file locked on Windows.
    (tmp_path / "crm.sqlite3").unlink()
