"""Review draft SQL for freely worded requests over the public GA4 sample."""

from threading import Lock
from typing import TypedDict
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class RequestState(TypedDict, total=False):
    request: str
    history: list[dict[str, str]]
    result: dict[str, str]


def confirm_codex_call(state: RequestState) -> dict:
    interrupt({"question": "Codex가 GA4 자료를 참고해 요청에 맞는 SQL을 작성합니다."})
    return {}


def generate_codex_sql(state: RequestState) -> dict:
    from codex_sql import generate_sql

    result = generate_sql(state["request"], state["history"])
    history = [
        *state["history"],
        {"user": state["request"], "response": result["explanation"],
         "sql": result["sql"], "basis": result["basis"]},
    ]
    return {"result": result, "history": history[-4:]}


builder = StateGraph(RequestState)
builder.add_node("confirm_codex_call", confirm_codex_call)
builder.add_node("generate_codex_sql", generate_codex_sql)
builder.add_edge(START, "confirm_codex_call")
builder.add_edge("confirm_codex_call", "generate_codex_sql")
builder.add_edge("generate_codex_sql", END)
graph = builder.compile(checkpointer=InMemorySaver())
lock = Lock()


def ask(request: str, thread_id: str | None = None) -> dict:
    config = {"configurable": {"thread_id": thread_id or uuid4().hex}}
    with lock:
        if thread_id is None:
            state = graph.invoke({"request": request, "history": []}, config)
        else:
            snapshot = graph.get_state(config)
            if not snapshot.values:
                raise ValueError("이전 대화를 찾을 수 없어요. 새로 시작해 주세요.")
            if request == "run_bigquery":
                result = snapshot.values.get("result", {})
                if snapshot.next or result.get("status") != "draft_ready":
                    raise ValueError("먼저 SQL 초안을 만들어 주세요.")
                from bigquery_query import query_bigquery

                data = query_bigquery(result["sql"])
                return {
                    "thread_id": thread_id, "sql_executed": True, **result,
                    "query_result": data,
                }
            if request == "generate_sql" and snapshot.next == ("confirm_codex_call",):
                state = graph.invoke(Command(resume=True), config)
            elif request == "generate_sql" and snapshot.next == ("generate_codex_sql",):
                state = graph.invoke(None, config)
            elif request != "generate_sql" and not snapshot.next:
                state = graph.invoke({"request": request}, config)
            else:
                raise ValueError("화면에서 Codex 실행 버튼을 눌러 주세요.")

    response = {"thread_id": config["configurable"]["thread_id"], "sql_executed": False}
    if "__interrupt__" in state:
        return {
            **response,
            "status": "ready_for_codex",
            "choices": {"generate_sql": "Codex로 확인하기"},
            **state["__interrupt__"][0].value,
        }
    return {**response, **state["result"]}
