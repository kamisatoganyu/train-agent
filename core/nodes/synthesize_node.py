import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import requests
from core.state import RailwayState
from config.settings import settings


class QwenLLM:
    def __init__(self, api_key: str, model: str = "qwen-plus"):
        self.api_key = api_key
        self.model = model
        self.url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    
    def invoke(self, prompt: str):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }
        resp = requests.post(self.url, headers=headers, json=data, timeout=30)
        result = resp.json()
        if "choices" not in result:
            raise Exception(f"API 错误: {result}")
        return type('Response', (object,), {
            'content': result["choices"][0]["message"]["content"]
        })()


llm = QwenLLM(api_key=settings.DASHSCOPE_API_KEY, model="qwen-plus")


def synthesize_node(state: RailwayState) -> RailwayState:
    user_input = state["user_input"]
    intent = state.get("intent", "unknown")
    kg_result = state.get("kg_result") or ""
    rag_result = state.get("rag_result") or ""
    mcp_result = state.get("mcp_result") or ""
    conversation_history = state.get("conversation_history") or ""

    context_parts = []
    if kg_result and "未检索到" not in kg_result and "未找到" not in kg_result and "连接失败" not in kg_result:
        context_parts.append(f"【知识图谱信息】\n{kg_result}")
    if rag_result and "未检索到" not in rag_result and "检索异常" not in rag_result:
        context_parts.append(f"【文档知识】\n{rag_result}")
    if mcp_result and not mcp_result.startswith(("错误", "缺少", "查询失败", "API 查询失败", "查询异常")):
        context_parts.append(f"【实时数据】\n{mcp_result}")

    context = "\n\n".join(context_parts) if context_parts else "未检索到相关数据"

    # 构建带历史记忆的prompt
    history_section = f"\n\n{conversation_history}\n" if conversation_history else ""

    prompt = f"""你是专业铁路客服。根据用户问题和检索信息，生成最终回答。
{history_section}
当前问题：{user_input}
意图：{intent}

检索信息：
{context}

要求：
1. 如有历史对话，参考上下文理解用户意图（如"那上海呢"应理解为延续前一个话题）
2. 直接回答用户问题，不要复述系统流程
3. 有时刻表就列出车次/时间/票价
4. 有知识就用通俗语言解释
5. 信息不足就诚实告知用户
6. 保持礼貌、专业、简洁

最终回答："""

    try:
        response = llm.invoke(prompt)
        final_answer = response.content.strip()
    except Exception as e:
        final_answer = f"抱歉，生成回答时出错：{str(e)}"

    print(f"[Synthesize] 已生成回答（{len(final_answer)} 字）")
    return {**state, "final_answer": final_answer}


if __name__ == "__main__":
    test = RailwayState(
        messages=[], user_input="北京南到上海虹桥有哪些站？",
        intent="schedule_query", departure="北京南", arrival="上海虹桥", date=None,
        kg_result="方案1: 北京南 → 济南西 → 南京南 → 上海虹桥 | 总距离 1331km",
        rag_result="[相关文档] 京沪高铁线路介绍...",
        mcp_result="【2026-06-04 北京南 → 上海虹桥】▶ G1 | 09:00 → 13:28...",
        final_answer=None
    )
    result = synthesize_node(test)
    print(f"\n最终回答:\n{result['final_answer']}")