"""
测试上下文记忆模块
"""
import pytest
import os
import shutil
from pathlib import Path
from core.memory import ConversationMemory


@pytest.fixture
def temp_memory_dir(tmp_path):
    """临时记忆目录"""
    memory_dir = tmp_path / "test_memory"
    yield str(memory_dir)
    # 清理
    if memory_dir.exists():
        shutil.rmtree(memory_dir)


def test_memory_initialization(temp_memory_dir):
    """测试记忆初始化"""
    memory = ConversationMemory(persist_dir=temp_memory_dir)
    assert memory.persist_dir.exists()
    assert memory.session_id is not None
    assert len(memory.current_session) == 0


def test_add_turn(temp_memory_dir):
    """测试添加对话轮次"""
    memory = ConversationMemory(persist_dir=temp_memory_dir)

    memory.add_turn("北京到上海的高铁", "有多个班次可选...", {"intent": "schedule_query"})
    assert len(memory.current_session) == 1

    memory.add_turn("那明天呢？", "明天也有多个班次...", {"intent": "schedule_query"})
    assert len(memory.current_session) == 2


def test_get_recent_context(temp_memory_dir):
    """测试获取最近上下文"""
    memory = ConversationMemory(persist_dir=temp_memory_dir)

    for i in range(10):
        memory.add_turn(f"问题{i}", f"回答{i}")

    recent = memory.get_recent_context(n=3)
    assert len(recent) == 3
    assert recent[-1]["user"] == "问题9"


def test_get_context_string(temp_memory_dir):
    """测试获取上下文字符串"""
    memory = ConversationMemory(persist_dir=temp_memory_dir)

    memory.add_turn("北京到上海", "回答1")
    memory.add_turn("那价格呢？", "回答2")

    context = memory.get_context_string(n=5)
    assert "北京到上海" in context
    assert "那价格呢？" in context


def test_clear_session(temp_memory_dir):
    """测试清空会话"""
    import time

    memory = ConversationMemory(persist_dir=temp_memory_dir)

    memory.add_turn("问题1", "回答1")
    old_session_id = memory.session_id

    # 确保时间戳不同
    time.sleep(1.1)

    memory.clear_session()
    assert len(memory.current_session) == 0
    assert memory.session_id != old_session_id


def test_persistence(temp_memory_dir):
    """测试持久化"""
    # 创建第一个实例并添加数据
    memory1 = ConversationMemory(persist_dir=temp_memory_dir)
    memory1.add_turn("问题1", "回答1")
    session_id1 = memory1.session_id

    # 创建第二个实例，应该加载相同数据
    memory2 = ConversationMemory(persist_dir=temp_memory_dir)
    assert memory2.session_id == session_id1
    assert len(memory2.current_session) == 1
    assert memory2.current_session[0]["user"] == "问题1"


def test_search_history(temp_memory_dir):
    """测试历史搜索"""
    memory = ConversationMemory(persist_dir=temp_memory_dir)

    memory.add_turn("北京到上海的高铁", "回答1")
    memory.add_turn("广州到深圳的地铁", "回答2")
    memory.add_turn("上海站有什么设施？", "回答3")

    results = memory.search_history("上海", max_results=5)
    assert len(results) == 2
    assert any("上海站" in r["user"] for r in results)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
