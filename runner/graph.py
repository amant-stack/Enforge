"""The exam for ONE task, as a small LangGraph: ask -> extract -> grade."""
import time
from typing import Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from envforge.grader import grade
from .models import extract_code


class ExamState(TypedDict, total=False):
    task: dict
    client: object
    raw: str
    code: str
    error: Optional[str]
    latency: float
    v1: dict
    v2: dict


def ask(state: ExamState) -> dict:
    t0 = time.time()
    try:
        raw = state["client"].generate(state["task"]["prompt"], task=state["task"])
        return {"raw": raw, "latency": round(time.time() - t0, 2), "error": None}
    except Exception as e:
        return {"raw": "", "latency": round(time.time() - t0, 2), "error": f"{type(e).__name__}: {e}"[:300]}


def extract(state: ExamState) -> dict:
    return {"code": extract_code(state["raw"]) if state["raw"] else ""}


def grade_both(state: ExamState) -> dict:
    if state.get("error") or not state["code"].strip():
        empty = {"passed": False, "n_pass": 0, "n": 0, "error": state.get("error") or "empty answer"}
        return {"v1": empty, "v2": empty}
    return {"v1": grade(state["task"], state["code"], "v1"),
            "v2": grade(state["task"], state["code"], "v2")}


def build_graph():
    g = StateGraph(ExamState)
    g.add_node("ask", ask)
    g.add_node("extract", extract)
    g.add_node("grade", grade_both)
    g.add_edge(START, "ask")
    g.add_edge("ask", "extract")
    g.add_edge("extract", "grade")
    g.add_edge("grade", END)
    return g.compile()
