"""
测试MCP节点（火车票API调用）
"""
import pytest
from unittest.mock import Mock, patch
from core.state import RailwayState
from core.nodes.mcp_node import mcp_node
from datetime import datetime


@pytest.fixture
def mock_api_response():
    """模拟API响应"""
    return {
        "error_code": 0,
        "reason": "Success",
        "result": [
            {
                "train_no": "G1",
                "departure_time": "09:00",
                "arrival_time": "13:28",
                "duration": "4小时28分",
                "train_flags": ["可预订"],
                "prices": [
                    {"seat_name": "二等座", "price": "553", "num": "有"},
                    {"seat_name": "一等座", "price": "933", "num": "有"}
                ]
            }
        ]
    }


def test_mcp_node_success(mock_api_response):
    """测试成功的API调用"""
    state = RailwayState(
        messages=[],
        user_input="查北京南到上海虹桥的高铁",
        intent="schedule_query",
        departure="北京南",
        arrival="上海虹桥",
        date="2026-06-05",
        kg_result=None,
        rag_result=None,
        mcp_result=None,
        final_answer=None,
        conversation_history=None,
        session_id=None
    )

    with patch('requests.get') as mock_get:
        mock_get.return_value = Mock(json=lambda: mock_api_response)
        result = mcp_node(state)

    assert result["mcp_result"] is not None
    assert "G1" in result["mcp_result"]
    assert "09:00" in result["mcp_result"]


def test_mcp_node_missing_params():
    """测试缺少参数"""
    state = RailwayState(
        messages=[],
        user_input="查高铁",
        intent="schedule_query",
        departure=None,
        arrival="上海虹桥",
        date=None,
        kg_result=None,
        rag_result=None,
        mcp_result=None,
        final_answer=None,
        conversation_history=None,
        session_id=None
    )

    result = mcp_node(state)
    assert "缺少出发站或到达站" in result["mcp_result"]


def test_mcp_node_api_error(mock_api_response):
    """测试API错误"""
    error_response = {
        "error_code": 10001,
        "reason": "参数错误"
    }

    state = RailwayState(
        messages=[],
        user_input="查高铁",
        intent="schedule_query",
        departure="北京南",
        arrival="上海虹桥",
        date="2026-06-05",
        kg_result=None,
        rag_result=None,
        mcp_result=None,
        final_answer=None,
        conversation_history=None,
        session_id=None
    )

    with patch('requests.get') as mock_get:
        mock_get.return_value = Mock(json=lambda: error_response)
        result = mcp_node(state)

    assert "API 查询失败" in result["mcp_result"]


def test_mcp_node_no_trains(mock_api_response):
    """测试无车次"""
    no_train_response = {
        "error_code": 0,
        "reason": "Success",
        "result": []
    }

    state = RailwayState(
        messages=[],
        user_input="查高铁",
        intent="schedule_query",
        departure="站点A",
        arrival="站点B",
        date="2026-06-05",
        kg_result=None,
        rag_result=None,
        mcp_result=None,
        final_answer=None,
        conversation_history=None,
        session_id=None
    )

    with patch('requests.get') as mock_get:
        mock_get.return_value = Mock(json=lambda: no_train_response)
        result = mcp_node(state)

    assert "暂无可预订班次" in result["mcp_result"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
