import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.graph import app
from core.state import RailwayState
from core.memory import get_memory


def chat():
    print("=" * 60)
    print("🚄 铁路智能客服 Agent")
    print("   LangGraph + Neo4j KG + RAG + MCP 实时数据")
    print("   支持多轮对话记忆，不会'说前忘后'")
    print("=" * 60)
    print("支持：查时刻表 | 问车站知识 | 问服务规则")
    print("命令：'quit' 退出 | 'clear' 清空记忆 | 'history' 查看历史")
    print("=" * 60)

    memory = get_memory()

    while True:
        user_input = input("\n👤 用户: ").strip()

        # 处理命令
        if user_input.lower() in ["quit", "exit", "q"]:
            print("👋 再见！")
            break

        if user_input.lower() == "clear":
            memory.clear_session()
            print("✅ 记忆已清空，开始新会话")
            continue

        if user_input.lower() == "history":
            recent = memory.get_recent_context(10)
            if not recent:
                print("📭 暂无历史记录")
            else:
                print(f"📜 最近 {len(recent)} 轮对话：")
                for i, turn in enumerate(recent, 1):
                    print(f"  {i}. 用户: {turn['user']}")
                    print(f"     助手: {turn['agent'][:80]}...")
            continue

        if not user_input:
            continue

        # 获取对话历史上下文
        conversation_history = memory.get_context_string(n=3)

        state = RailwayState(
            messages=[],
            user_input=user_input,
            intent=None,
            departure=None,
            arrival=None,
            date=None,
            kg_result=None,
            rag_result=None,
            mcp_result=None,
            final_answer=None,
            conversation_history=conversation_history,
            session_id=memory.session_id
        )

        print("🤖 Agent 思考中...")
        result = app.invoke(state)

        # 保存到记忆
        metadata = {
            "intent": result.get("intent"),
            "has_kg": bool(result.get("kg_result")),
            "has_rag": bool(result.get("rag_result")),
            "has_mcp": bool(result.get("mcp_result"))
        }
        memory.add_turn(user_input, result['final_answer'], metadata)

        print(f"\n🤖 Agent: {result['final_answer']}")
        print(f"\n[调用链] intent={result['intent']} | "
              f"kg={'✅' if result.get('kg_result') else '❌'} | "
              f"rag={'✅' if result.get('rag_result') else '❌'} | "
              f"mcp={'✅' if result.get('mcp_result') else '❌'}")


if __name__ == "__main__":
    chat()