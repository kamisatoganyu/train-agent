import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langgraph.graph import StateGraph, END
from core.state import RailwayState
from core.nodes.intent_node import intent_node
from core.nodes.kg_node import kg_node
from core.nodes.rag_node import rag_node
from core.nodes.mcp_node import mcp_node
from core.nodes.synthesize_node import synthesize_node


def route_by_intent(state: RailwayState) -> str:
    intent = state.get("intent", "unknown")
    print(f"[Router] 意图: {intent}")
    
    if intent == "schedule_query":
        return "mcp"
    elif intent == "knowledge_query":
        return "kg"
    elif intent == "mixed":
        return "kg"
    else:
        return "synthesize"


def build_graph():
    workflow = StateGraph(RailwayState)
    
    workflow.add_node("intent", intent_node)
    workflow.add_node("kg", kg_node)
    workflow.add_node("rag", rag_node)
    workflow.add_node("mcp", mcp_node)
    workflow.add_node("synthesize", synthesize_node)
    
    workflow.set_entry_point("intent")
    
    workflow.add_conditional_edges(
        "intent",
        route_by_intent,
        {
            "kg": "kg",
            "mcp": "mcp",
            "synthesize": "synthesize"
        }
    )
    
    workflow.add_edge("kg", "rag")
    workflow.add_edge("rag", "synthesize")
    workflow.add_edge("mcp", "synthesize")
    workflow.add_edge("synthesize", END)
    
    return workflow.compile()


app = build_graph()