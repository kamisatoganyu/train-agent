"""
上下文记忆管理模块
支持多轮对话历史存储和检索
"""
import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path


class ConversationMemory:
    """对话记忆管理器 - 存储到JSON文件"""

    def __init__(self, persist_dir: str = "./memory"):
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(exist_ok=True)
        self.session_file = self.persist_dir / "current_session.json"
        self.history_file = self.persist_dir / "all_sessions.json"
        self.current_session: List[Dict] = []
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._load_current_session()

    def _load_current_session(self):
        """加载当前会话"""
        if self.session_file.exists():
            with open(self.session_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.current_session = data.get("messages", [])
                self.session_id = data.get("session_id", self.session_id)
                print(f"[Memory] 加载现有会话: {self.session_id}, {len(self.current_session)} 条历史")

    def add_turn(self, user_input: str, agent_response: str, metadata: Optional[Dict] = None):
        """添加一轮对话"""
        turn = {
            "timestamp": datetime.now().isoformat(),
            "user": user_input,
            "agent": agent_response,
            "metadata": metadata or {}
        }
        self.current_session.append(turn)
        self._save_current_session()

    def _save_current_session(self):
        """保存当前会话"""
        data = {
            "session_id": self.session_id,
            "messages": self.current_session
        }
        with open(self.session_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_recent_context(self, n: int = 5) -> List[Dict]:
        """获取最近n轮对话"""
        return self.current_session[-n:] if self.current_session else []

    def get_context_string(self, n: int = 5) -> str:
        """获取最近n轮对话的字符串表示"""
        recent = self.get_recent_context(n)
        if not recent:
            return ""

        lines = ["历史对话："]
        for turn in recent:
            lines.append(f"用户: {turn['user']}")
            lines.append(f"助手: {turn['agent'][:100]}...")  # 截断过长回复
        return "\n".join(lines)

    def clear_session(self):
        """清空当前会话，开始新会话"""
        # 保存到历史
        if self.current_session:
            self._archive_session()

        # 重置当前会话
        self.current_session = []
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        if self.session_file.exists():
            self.session_file.unlink()
        print(f"[Memory] 开始新会话: {self.session_id}")

    def _archive_session(self):
        """归档当前会话到历史文件"""
        archive = []
        if self.history_file.exists():
            with open(self.history_file, 'r', encoding='utf-8') as f:
                archive = json.load(f)

        archive.append({
            "session_id": self.session_id,
            "start_time": self.current_session[0]["timestamp"] if self.current_session else None,
            "end_time": datetime.now().isoformat(),
            "turn_count": len(self.current_session),
            "messages": self.current_session
        })

        with open(self.history_file, 'w', encoding='utf-8') as f:
            json.dump(archive, f, ensure_ascii=False, indent=2)

        print(f"[Memory] 已归档会话 {self.session_id}")

    def search_history(self, keyword: str, max_results: int = 5) -> List[Dict]:
        """在历史对话中搜索关键词"""
        results = []
        for turn in reversed(self.current_session):
            if keyword.lower() in turn["user"].lower() or keyword.lower() in turn["agent"].lower():
                results.append(turn)
                if len(results) >= max_results:
                    break
        return results


# 全局单例
_memory_instance: Optional[ConversationMemory] = None

def get_memory() -> ConversationMemory:
    """获取全局记忆实例"""
    global _memory_instance
    if _memory_instance is None:
        _memory_instance = ConversationMemory()
    return _memory_instance
