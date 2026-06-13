"""
端到端集成测试
"""
import pytest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.graph import app
from core.state import RailwayState
from unittest.mock import patch, Mock


@pytest.fixture
def mock_mcp_api():
    """模拟MCP API"""
    with patch('requests.get') as mock_get:
        mock_get.return_value = Mock(json=lambda: {
            "error_code": 0,
            "result": [{
                "train_no": "G1",
                "departure_time": "09:00",
                "arrival_time": "13:28",
                "duration": "4小时28分",
                "train_flags": ["可预订"],
                "prices": [{"seat_name": "二等座", "price": "553", "num": "有"}]
            }]
        })
        yield mock_get


@pytest.fixture
def mock_llm():
    """模拟LLM调用"""
    with patch('core.nodes.synthesize_node.llm.invoke') as mock_invoke:
        mock_invoke.return_value = Mock(content="这是AI生成的回答")
        yield mock_invoke


def test_schedule_query_flow(mock_mcp_api, mock_llm):
    """测试时刻表查询流程"""
    state = RailwayState(
        messages=[],
        user_input="查明天北京南到上海虹桥的高铁",
        intent=None,
        departure=None,
        arrival=None,
        date=None,
        kg_result=None,
        rag_result=None,
        mcp_result=None,
        final_answer=None,
        conversation_history=None,
        session_id=None
    )

    result = app.invoke(state)

    # 验证意图识别
    assert result["intent"] is not None

    # 验证最终答案生成
    assert result["final_answer"] is not None
    assert len(result["final_answer"]) > 0


def test_knowledge_query_flow(mock_llm):
    """测试知识查询流程"""
    state = RailwayState(
        messages=[],
        user_input="北京南站有什么设施？",
        intent=None,
        departure=None,
        arrival=None,
        date=None,
        kg_result=None,
        rag_result=None,
        mcp_result=None,
        final_answer=None,
        conversation_history=None,
        session_id=None
    )

    result = app.invoke(state)

    assert result["intent"] is not None
    assert result["final_answer"] is not None


def test_context_memory_flow(mock_llm):
    """测试上下文记忆"""
    # 第一轮对话
    state1 = RailwayState(
        messages=[],
        user_input="北京到上海的高铁",
        intent=None,
        departure=None,
        arrival=None,
        date=None,
        kg_result=None,
        rag_result=None,
        mcp_result=None,
        final_answer=None,
        conversation_history=None,
        session_id="test_session"
    )

    result1 = app.invoke(state1)
    assert result1["final_answer"] is not None

    # 第二轮对话（带上下文）
    context = f"历史对话：\n用户: {state1['user_input']}\n助手: {result1['final_answer'][:50]}..."

    state2 = RailwayState(
        messages=[],
        user_input="那明天呢？",
        intent=None,
        departure=None,
        arrival=None,
        date=None,
        kg_result=None,
        rag_result=None,
        mcp_result=None,
        final_answer=None,
        conversation_history=context,
        session_id="test_session"
    )

    result2 = app.invoke(state2)
    assert result2["final_answer"] is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
