from typing import TypedDict, List, Optional

class RailwayState(TypedDict):
    messages: List[dict]
    user_input: str
    intent: Optional[str]
    departure: Optional[str]
    arrival: Optional[str]
    date: Optional[str]
    kg_result: Optional[str]
    rag_result: Optional[str]
    mcp_result: Optional[str]
    final_answer: Optional[str]
    # 新增：上下文记忆
    conversation_history: Optional[str]
    session_id: Optional[str]