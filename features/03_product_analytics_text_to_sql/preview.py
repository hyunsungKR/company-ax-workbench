"""Local, synthetic-data preview for the GA4 analytics workflow."""

import argparse
from contextlib import closing
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import TimeoutExpired
import sqlite3
from threading import Timer
from urllib.parse import parse_qs, urlsplit
import webbrowser

ROOT = Path(__file__).resolve().parent / "web"
MONTHS = ("2020-12", "2021-01")
DEVICES = ("mobile", "desktop", "all")
# Fixture counts at each cumulative stage, keyed by month, device, and first-user source.
FIXTURES = [
    ("2021-01", "mobile", "검색", 120, 96, 55, 34),
    ("2021-01", "mobile", "직접 방문", 75, 57, 34, 22),
    ("2021-01", "mobile", "추천 링크", 45, 27, 15, 8),
    ("2021-01", "desktop", "검색", 95, 81, 57, 39),
    ("2021-01", "desktop", "직접 방문", 55, 41, 24, 18),
    ("2021-01", "desktop", "추천 링크", 30, 23, 14, 9),
    ("2020-12", "mobile", "검색", 95, 77, 46, 26),
    ("2020-12", "mobile", "직접 방문", 60, 44, 22, 12),
    ("2020-12", "mobile", "추천 링크", 35, 25, 16, 9),
    ("2020-12", "desktop", "검색", 75, 63, 43, 27),
    ("2020-12", "desktop", "직접 방문", 50, 36, 22, 14),
    ("2020-12", "desktop", "추천 링크", 25, 17, 10, 6),
]


def funnel(month, device, grouped):
    if month not in MONTHS or device not in DEVICES:
        raise ValueError("지원하는 기간과 기기를 확인하세요.")
    dimension = "first_user_source" if grouped else "'전체'"
    sql = f"""SELECT {dimension} AS segment,
       COUNT(*) AS sessions,
       SUM(viewed) AS viewed,
       SUM(added_after_view) AS cart,
       SUM(purchased_after_cart) AS purchased
FROM demo_sessions
WHERE month = :month AND (:device = 'all' OR device = :device)
GROUP BY 1
ORDER BY sessions DESC, segment;"""
    params = {"month": month, "device": device}
    rows = (
        (m, d, source, i < viewed, i < cart, i < bought)
        for m, d, source, count, viewed, cart, bought in FIXTURES
        for i in range(count)
    )
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE demo_sessions (
            month TEXT, device TEXT, first_user_source TEXT,
            viewed INTEGER, added_after_view INTEGER, purchased_after_cart INTEGER
        )""")
        db.executemany("INSERT INTO demo_sessions VALUES (?, ?, ?, ?, ?, ?)", rows)
        output = [dict(row) for row in db.execute(sql, params)]
    return {"rows": output, "sql": sql, "params": params}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.send_error(403)
            return
        url = urlsplit(self.path)
        assets = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                  "/style.css": ("style.css", "text/css"),
                  "/ask": ("ask.html", "text/html"), "/ask.js": ("ask.js", "text/javascript")}
        if url.path in assets:
            name, mime = assets[url.path]
            self.send_bytes((ROOT / name).read_bytes(), mime)
        elif url.path == "/api/funnel":
            query = parse_qs(url.query)
            try:
                result = funnel(query.get("month", [""])[0], query.get("device", [""])[0],
                                query.get("group", [""])[0] == "source")
                self.send_bytes(json.dumps(result, ensure_ascii=False).encode(), "application/json")
            except ValueError as exc:
                self.send_bytes(json.dumps({"error": str(exc)}, ensure_ascii=False).encode(), "application/json", 400)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.send_error(403)
            return
        if self.path != "/api/ask":
            self.send_error(404)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError("질문 길이를 확인해 주세요.")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("요청 형식을 확인해 주세요.")
            request, thread_id = payload.get("request"), payload.get("thread_id")
            if not isinstance(request, str) or not 0 < len(request.strip()) <= 600:
                raise ValueError("질문을 1자 이상 600자 이내로 입력해 주세요.")
            if thread_id is not None and (
                not isinstance(thread_id, str)
                or len(thread_id) != 32
                or any(ch not in "0123456789abcdef" for ch in thread_id)
            ):
                raise ValueError("대화 번호가 올바르지 않아요.")
        except (ValueError, UnicodeError) as exc:
            self.send_json({"error": str(exc)}, 400)
            return
        try:
            from campaign_workflow import ask
        except ModuleNotFoundError as exc:
            if exc.name != "langgraph":
                raise
            self.send_json({"error": "LangGraph가 필요합니다. start-web.cmd로 다시 실행해 주세요."}, 503)
            return
        try:
            self.send_json(ask(request.strip(), thread_id))
        except ValueError as exc:
            self.send_json({"error": str(exc)}, 400)
        except TimeoutExpired:
            self.send_json({"error": "Codex 응답 시간이 초과됐어요. 잠시 후 다시 시도해 주세요."}, 504)
        except RuntimeError as exc:
            self.send_json({"error": str(exc)}, 502)

    def send_json(self, payload, status=200):
        self.send_bytes(json.dumps(payload, ensure_ascii=False, default=str).encode(), "application/json", status)

    def send_bytes(self, content, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        local_url = f"http://127.0.0.1:{server.server_port}"
        print(f"Local preview: {local_url}", flush=True)
        if not args.no_browser:
            Timer(0.25, webbrowser.open, args=(f"{local_url}/ask",)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
