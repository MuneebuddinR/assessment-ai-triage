from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.agents.agent1 import run_agent1
from app.agents.agent2 import run_agent2
from app.agents.agent3 import run_agent3
from app.rag.store import ensure_collection
from app.schemas import EvidencePacketOut, IntakeRequest, PatientProfileOut, RecommendationOut
from app.tools.schema_validate import validate_agent_json


# stuff passed between graph nodes
class GraphState(TypedDict, total=False):
    intake: dict[str, Any]
    patient_profile: dict[str, Any]
    evidence_packet: dict[str, Any]
    recommendation: dict[str, Any]
    errors: list[str]
    orchestration_meta: dict[str, Any]


def _orch_init(state: GraphState) -> dict[str, Any]:
    # make sure chroma exists and corpus is loaded
    ensure_collection()
    meta = dict(state.get("orchestration_meta") or {})
    meta.update({"manager": "Agent4", "phase": "initialized"})
    return {"orchestration_meta": meta, "errors": []}


def _agent1_node(state: GraphState) -> dict[str, Any]:
    # intake -> patient profile json
    req = IntakeRequest.model_validate(state["intake"])
    profile = run_agent1(req)
    ok, parsed, err = validate_agent_json(profile, PatientProfileOut)
    meta = dict(state.get("orchestration_meta") or {})
    meta["phase"] = "after_agent1"
    errs = list(state.get("errors") or [])
    if not ok:
        errs.append(f"agent1_schema:{err}")
        meta["agent1_schema_warning"] = err
    return {
        "patient_profile": (parsed or profile),
        "orchestration_meta": meta,
        "errors": errs,
    }


def _agent2_node(state: GraphState) -> dict[str, Any]:
    # rag + optional tavily -> evidence packet
    req = IntakeRequest.model_validate(state["intake"])
    # one string for agent2 search
    summary = f"{req.chief_complaint}. History: {req.history[:400]}"
    meta = dict(state.get("orchestration_meta") or {})
    try:
        packet = run_agent2(state.get("patient_profile") or {}, summary)
        ok, parsed, err = validate_agent_json(packet, EvidencePacketOut)
        if not ok:
            raise ValueError(err)
        meta["phase"] = "after_agent2"
        meta["agent2_note"] = "ok"
        return {"evidence_packet": parsed or packet, "orchestration_meta": meta}
    except Exception as e:
        # don't kill the whole request; agent3 gets empty chunks
        meta["phase"] = "after_agent2_degraded"
        meta["agent2_note"] = str(e)
        fallback = EvidencePacketOut(
            chunks=[],
            reformulation_attempts=0,
            low_confidence=True,
            web_supplements=[],
        )
        return {
            "evidence_packet": fallback.model_dump(),
            "orchestration_meta": meta,
            "errors": (state.get("errors") or []) + [f"agent2_recovery:{e}"],
        }


def _agent3_node(state: GraphState) -> dict[str, Any]:
    req = IntakeRequest.model_validate(state["intake"])
    rec = run_agent3(
        req,
        state.get("patient_profile") or {},
        state.get("evidence_packet") or {},
    )
    ok, parsed, err = validate_agent_json(rec, RecommendationOut)
    meta = dict(state.get("orchestration_meta") or {})
    meta["phase"] = "after_agent3"
    if not ok:
        meta["agent3_schema_warning"] = err
        return {
            "recommendation": rec,
            "orchestration_meta": meta,
            "errors": (state.get("errors") or []) + [f"agent3_schema:{err}"],
        }
    return {"recommendation": parsed or rec, "orchestration_meta": meta}


def _finalize(state: GraphState) -> dict[str, Any]:
    # mark run complete for meta
    meta = dict(state.get("orchestration_meta") or {})
    meta["phase"] = "complete"
    return {"orchestration_meta": meta}


def build_graph():
    g = StateGraph(GraphState)
    g.add_node("orchestrator_init", _orch_init)
    g.add_node("agent1", _agent1_node)
    g.add_node("agent2", _agent2_node)
    g.add_node("agent3", _agent3_node)
    g.add_node("finalize", _finalize)
    g.set_entry_point("orchestrator_init")
    g.add_edge("orchestrator_init", "agent1")
    g.add_edge("agent1", "agent2")
    g.add_edge("agent2", "agent3")
    g.add_edge("agent3", "finalize")
    g.add_edge("finalize", END)
    return g.compile()


_compiled = None


def get_compiled_graph():
    global _compiled
    # build graph once per process
    if _compiled is None:
        _compiled = build_graph()
    return _compiled


def run_pipeline(intake: IntakeRequest) -> dict[str, Any]:
    # single assess request through the whole graph
    graph = get_compiled_graph()
    initial: GraphState = {
        "intake": intake.model_dump(),
        "orchestration_meta": {},
    }
    return graph.invoke(initial)
