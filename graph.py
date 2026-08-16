from typing import TypedDict, List, Dict, Optional
from langgraph.graph import StateGraph, END

from utils.env import ensure_env

ensure_env()

from agents.planner_agent import planner_agent, refine_planner
from agents.SearchAgent import search_agent
from agents.processor_agent import processor_agent
from agents.RetrievAgent import report_agent
from agents.CriticAgent import critic_agent
from utils.formatter import format_results


# --------------------------------------------
# State
# --------------------------------------------

class ResearchState(TypedDict):
    question: str
    queries: List[str]
    all_results: List[Dict]
    processed_results: List[Dict]
    findings: str
    report: str
    verification: Optional[Dict]
    iteration: int
    max_iterations: int
    log_dir: Optional[str]  # set by caller if logging is wanted


# --------------------------------------------
# Nodes
# --------------------------------------------

def planner_node(state: ResearchState) -> dict:
    print("\n🧠 Planner Agent...\n")
    planner = planner_agent(state["question"])
    queries = planner.get("queries", [state["question"]])

    print("Search Plan:")
    for q in queries:
        print(f"• {q}")

    return {"queries": queries}


def search_node(state: ResearchState) -> dict:
    print("\n🔎 Search Agent is searching...\n")
    current_results = []

    for query in state["queries"]:
        print(f"Searching: {query}")
        try:
            results, _ = search_agent(query)
            current_results.extend(results)
        except Exception as e:
            print(f"[Search] Failed for query '{query}': {e}")

    return {"all_results": state["all_results"] + current_results}


def process_node(state: ResearchState) -> dict:
    processed = processor_agent(state["all_results"])
    findings = format_results(processed)
    return {"processed_results": processed, "findings": findings}


def report_node(state: ResearchState) -> dict:
    print("\n📝 Report Agent is generating report...\n")
    report = report_agent(state["question"], state["findings"])
    return {"report": report}


def critic_node(state: ResearchState) -> dict:
    print("\n✅ Critic Agent is verifying...\n")

    critic_results = [
        {**r, "snippet": r["snippet"][:300]} for r in state["processed_results"]
    ]
    critic_findings = format_results(critic_results)
    verification = critic_agent(state["report"], critic_findings)

    if verification.get("system_error"):
        print(f"⚠️ Critic system error: {verification['system_error']} — retrying once.")
        verification = critic_agent(state["report"], critic_findings)

        if verification.get("system_error"):
            print("Critic still failing — will stop with current report.")

    return {
        "verification": verification,
        "iteration": state["iteration"] + 1
    }


def refine_node(state: ResearchState) -> dict:
    print(f"\n🔄 Additional Research (Iteration {state['iteration']})\n")

    v = state["verification"]
    refinement = refine_planner(
        state["question"],
        v.get("missing_topics", []),
        v.get("unsupported_claims", [])
    )
    queries = refinement.get("queries", [])

    print("Refined Search Plan:")
    for q in queries:
        print(f"• {q}")

    return {"queries": queries}


# --------------------------------------------
# Conditional routing
# --------------------------------------------

def should_continue(state: ResearchState) -> str:
    v = state["verification"]

    if v is None:
        return "end"

    if v.get("system_error"):
        print("⏹ Stopping due to unresolved Critic system error.")
        return "end"

    if not v.get("requires_research", False):
        print("\n✔ Critic confirmed no further research needed.\n")
        return "end"

    if state["iteration"] >= state["max_iterations"]:
        print(f"\n⏹ Reached max iterations ({state['max_iterations']}) — stopping.\n")
        return "end"

    if not v.get("missing_topics") and not v.get("unsupported_claims"):
        print("⏹ No further targeted queries possible — stopping.")
        return "end"

    return "refine"


# --------------------------------------------
# Build graph
# --------------------------------------------

def build_graph():
    graph = StateGraph(ResearchState)

    graph.add_node("planner", planner_node)
    graph.add_node("search", search_node)
    graph.add_node("process", process_node)
    graph.add_node("report", report_node)
    graph.add_node("critic", critic_node)
    graph.add_node("refine", refine_node)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "search")
    graph.add_edge("search", "process")
    graph.add_edge("process", "report")
    graph.add_edge("report", "critic")

    graph.add_conditional_edges(
        "critic",
        should_continue,
        {
            "refine": "refine",
            "end": END
        }
    )

    graph.add_edge("refine", "search")

    return graph.compile()


def run_research(question: str, max_iterations: int = 2) -> dict:
    app = build_graph()

    initial_state: ResearchState = {
        "question": question,
        "queries": [],
        "all_results": [],
        "processed_results": [],
        "findings": "",
        "report": "",
        "verification": None,
        "iteration": 0,
        "max_iterations": max_iterations,
        "log_dir": None
    }

    result = app.invoke(initial_state)
    return result