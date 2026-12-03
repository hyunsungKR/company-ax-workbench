"""Loopback browser interface for the synthetic sales workshop."""
import argparse
import json
import secrets
import sqlite3
from contextlib import closing
import subprocess
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, Timer
from urllib.parse import parse_qs, urlsplit

from pydantic import BaseModel, Field

from .crm import DEFAULT_SEED_PATH, initialize_database, resolve_db_path, search_open_opportunities
from .workshop import FEATURE_DIR, Report, generate, save


class Selection(BaseModel):
    number: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=5000)


class Approval(BaseModel):
    run: str
    items: list[Selection] = Field(min_length=1, max_length=80)


def create_server(port=0):
    root = FEATURE_DIR / "web"
    meetings = {p.stem.split("_")[0]: p.read_text(encoding="utf-8")
                for p in sorted((FEATURE_DIR / "data/meetings").glob("*_transcript.txt"))}
    seed = json.loads(DEFAULT_SEED_PATH.read_text(encoding="utf-8"))
    books = {"live": resolve_db_path(), "replay": resolve_db_path().with_name("practice.sqlite3")}
    for path in books.values():
        initialize_database(path)
    token = secrets.token_urlsafe(32)
    runs = {}
    model_lock = Lock()
    runs_lock = Lock()

    class Handler(BaseHTTPRequestHandler):
        def response(self, body, status=200, content_type="application/json"):
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def origin_ok(self):
            host = f"127.0.0.1:{self.server.server_port}"
            return (self.headers.get("Host") == host and
                    self.headers.get("Origin") in (None, f"http://{host}"))

        def do_GET(self):
            if not self.origin_ok():
                return self.response({"error": "로컬 주소에서 열어 주세요."}, 403)
            url = urlsplit(self.path)
            assets = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                      "/style.css": ("style.css", "text/css")}
            if url.path in assets:
                name, mime = assets[url.path]
                return self.response((root / name).read_bytes(), content_type=mime + "; charset=utf-8")
            if url.path == "/api/workspace":
                catalog = [{"id": key, "title": value.splitlines()[3].split(": ", 1)[1]}
                           for key, value in meetings.items()]
                return self.response({"token": token, "meetings": catalog, "companies": seed["companies"]})
            params = parse_qs(url.query)
            if url.path == "/api/meeting":
                source = meetings.get(params.get("id", [""])[0])
                return self.response({"transcript": source}) if source else self.response({"error": "회의록 없음"}, 404)
            if url.path == "/api/crm":
                company = params.get("id", [""])[0]
                mode = params.get("mode", ["replay"])[0]
                record = next((c for c in seed["companies"] if c["company_id"] == company), None)
                if record is None or mode not in books:
                    return self.response({"error": "고객사 또는 모드를 확인하세요."}, 404)
                with closing(sqlite3.connect(books[mode])) as db, db:
                    exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='approved_followups'").fetchone()
                    rows = db.execute("SELECT meeting,content FROM approved_followups WHERE company=? ORDER BY rowid DESC", (company,)).fetchall() if exists else []
                return self.response({"company": record, "contacts": [c for c in seed["contacts"] if c["company_id"] == company],
                                      "opportunities": search_open_opportunities(company, books[mode]).model_dump()["opportunities"],
                                      "records": [{"meeting": meeting, **json.loads(content)} for meeting, content in rows]})
            self.response({"error": "페이지 없음"}, 404)

        def do_POST(self):
            if not self.origin_ok() or self.headers.get("X-Workshop-Token") != token:
                return self.response({"error": "이 창을 새로고침하세요."}, 403)
            if self.headers.get_content_type() != "application/json":
                return self.response({"error": "JSON 요청이 필요합니다."}, 415)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 500_000:
                    return self.response({"error": "요청 크기를 확인하세요."}, 413)
                body = json.loads(self.rfile.read(size))
                if self.path == "/api/analyze":
                    return self.analyze(body)
                if self.path == "/api/approve":
                    return self.approve(Approval.model_validate(body))
                return self.response({"error": "페이지 없음"}, 404)
            except (ValueError, KeyError, TypeError, RuntimeError, OSError,
                    sqlite3.Error, subprocess.TimeoutExpired) as exc:
                self.response({"error": str(exc)}, 400)

        def analyze(self, body):
            meeting = body["meeting"]
            source = meetings[meeting]
            mode = body["mode"]
            if mode not in books:
                raise ValueError("실행 모드를 확인하세요.")
            if mode == "live":
                if not model_lock.acquire(blocking=False):
                    return self.response({"error": "이미 Codex가 실행 중입니다."}, 409)
                try:
                    report, calls = generate(source)
                finally:
                    model_lock.release()
            else:
                sample = json.loads((FEATURE_DIR / "runs/followup_eval" / f"{meeting}.json").read_text(encoding="utf-8"))
                report = Report.model_validate(sample["proposal"])
                calls = sample["calls"]
            key = secrets.token_urlsafe(18)
            with runs_lock:
                if len(runs) >= 100:
                    del runs[next(iter(runs))]
                runs[key] = (meeting, mode, report)
            self.response({"run": key, "report": report.model_dump(), "calls": calls})

        def approve(self, approval):
            with runs_lock:
                meeting, mode, report = runs[approval.run]
                selected = {}
                for choice in approval.items:
                    if choice.number > len(report.items) or not choice.text.strip():
                        raise ValueError("저장할 항목을 확인하세요.")
                    item = report.items[choice.number - 1]
                    if item.kind == "open_item":
                        raise ValueError("미확정 항목은 검토용입니다.")
                    selected[choice.number] = item.model_copy(update={"text": choice.text.strip()})
                if not selected:
                    raise ValueError("저장할 항목을 선택하세요.")
                save(books[mode], meeting, report.company_id, selected.values())
                del runs[approval.run]
            self.response({"saved": len(selected), "company": report.company_id})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with create_server(args.port) as server:
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"영업 CRM 실습: {url}", flush=True)
        if not args.no_browser:
            Timer(0.25, webbrowser.open, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
