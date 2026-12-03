"""Local LangGraph preview for the January campaign-buyer question."""

from pathlib import Path
import re
from threading import Lock
from typing import TypedDict
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

SOURCES = {
    "first_user": "처음 사이트에 들어온 경로",
    "purchase_session": "구매한 방문에서 들어온 경로",
}
QUESTION = "처음 사이트에 들어온 경로로 볼까요, 구매한 방문에서 들어온 경로로 볼까요?"
DRAFT_PATH = Path(__file__).resolve().parent / "sql" / "04_first_user_campaign_values.sql"


class RequestState(TypedDict, total=False):
    request: str
    kind: str
    period_start: str
    period_end: str
    metric: str
    attribution_scope: str
    status: str
    message: str
    sql: str


def clarification(state: RequestState) -> dict:
    choice = interrupt({"question": QUESTION, "choices": SOURCES})
    return {"attribution_scope": choice}


def prepare_draft(state: RequestState) -> dict:
    if state["attribution_scope"] == "purchase_session":
        return {
            "status": "needs_data",
            "message": "구매한 방문의 캠페인에 쓸 필드와 값이 아직 이 화면에 등록되어 있지 않아 조회를 보류했어요.",
        }
    return {
        "status": "draft_ready",
        "message": "최초 유입 값의 분포를 확인하는 SQL 초안이에요. 캠페인 구매자 수를 내기 전에 어떤 값이 들어 있는지 검토합니다.",
        "sql": DRAFT_PATH.read_text(encoding="utf-8-sig").strip(),
    }


def confirm_codex_call(state: RequestState) -> dict:
    interrupt({
        "question": "조회 조건을 확인한 뒤 Codex로 SQL 초안을 작성할 수 있어요.",
        "choices": {"generate_sql": "Codex로 SQL 초안 만들기"},
    })
    return {}


def generate_codex_sql(state: RequestState) -> dict:
    from codex_sql import generate_sql

    draft = generate_sql(state["request"], state["period_start"], state["period_end"])
    return {
        "status": "draft_ready",
        "message": draft["explanation"],
        "sql": draft["sql"],
    }


def initial_step(state: RequestState) -> str:
    return "confirm_codex_call" if state["kind"] == "total_buyers" else "clarify_attribution"


builder = StateGraph(RequestState)
builder.add_node("clarify_attribution", clarification)
builder.add_node("prepare_draft", prepare_draft)
builder.add_node("confirm_codex_call", confirm_codex_call)
builder.add_node("generate_codex_sql", generate_codex_sql)
builder.add_conditional_edges(
    START, initial_step, ["confirm_codex_call", "clarify_attribution"]
)
builder.add_edge("confirm_codex_call", "generate_codex_sql")
builder.add_edge("generate_codex_sql", END)
builder.add_edge("clarify_attribution", "prepare_draft")
builder.add_edge("prepare_draft", END)
graph = builder.compile(checkpointer=InMemorySaver())
lock = Lock()


def ask(request: str, thread_id: str | None = None) -> dict:
    if thread_id:
        config = {"configurable": {"thread_id": thread_id}}
        with lock:
            pending = graph.get_state(config).next
            if pending == ("confirm_codex_call",) and request == "generate_sql":
                state = graph.invoke(Command(resume=True), config)
            elif pending == ("generate_codex_sql",) and request == "generate_sql":
                state = graph.invoke(None, config)
            elif pending == ("clarify_attribution",):
                if request in SOURCES:
                    choice = request
                elif "최초" in request or "첫 방문" in request or "처음" in request:
                    choice = "first_user"
                elif "구매" in request and ("방문" in request or "세션" in request):
                    choice = "purchase_session"
                else:
                    raise ValueError("‘처음 들어온 경로’ 또는 ‘구매한 방문의 경로’라고 답해 주세요.")
                state = graph.invoke(Command(resume=choice), config)
            else:
                raise ValueError("현재 화면의 선택 버튼을 누르거나 새로 시작해 주세요.")
    else:
        sentence = r"(?:2021년 1월|지난달)(?:에)? "
        ending = r"구매한 사람 수(?:를)? (?:알려주세요|알려줘)[.!?]?"
        if re.fullmatch(sentence + ending, request):
            kind = "total_buyers"
        elif re.fullmatch(sentence + r"캠페인으로 들어와(?:서)? " + ending, request):
            kind = "campaign_buyers"
        else:
            raise ValueError("현재는 2021년 1월 구매자 수와 캠페인 구매자 예시를 지원해요.")
        thread_id = uuid4().hex
        config = {"configurable": {"thread_id": thread_id}}
        with lock:
            state = graph.invoke(
                {
                    "request": request,
                    "kind": kind,
                    "period_start": "2021-01-01",
                    "period_end": "2021-01-31",
                    "metric": "구매자 ID 수",
                },
                config,
            )

    response = {
        "thread_id": thread_id,
        "period": f'{state["period_start"]} ~ {state["period_end"]}',
        "metric": state["metric"],
        "sql_executed": False,
    }
    if "__interrupt__" in state:
        status = "ready_for_codex" if state["kind"] == "total_buyers" else "needs_clarification"
        return {**response, "status": status, **state["__interrupt__"][0].value}
    return {
        **response,
        "status": state["status"],
        "attribution": SOURCES.get(state.get("attribution_scope", "")),
        "draft_source": "Codex" if state["kind"] == "total_buyers" else "기존 점검 SQL",
        "message": state["message"],
        "sql": state.get("sql"),
    }
