import json
import sys
import os
import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from config.settings import settings
from core.state import RailwayState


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
            "temperature": 0
        }
        resp = requests.post(self.url, headers=headers, json=data, timeout=30)
        result = resp.json()
        if "choices" not in result:
            raise Exception(f"API 错误: {result}")
        return type('Response', (object,), {
            'content': result["choices"][0]["message"]["content"]
        })()


llm = QwenLLM(api_key=settings.DASHSCOPE_API_KEY, model="qwen-plus")


def intent_node(state: RailwayState) -> RailwayState:
    user_input = state["user_input"]
    
    prompt = f"""你是一个铁路客服意图识别专家。分析用户输入，提取关键信息。

用户输入：{user_input}

请严格按以下 JSON 格式输出（不要有任何其他文字，不要加 markdown 代码块标记）：
{{
    "intent": "schedule_query" | "knowledge_query" | "mixed" | "unknown",
    "departure": "出发站名或null",
    "arrival": "到达站名或null",
    "date": "日期(YYYY-MM-DD)或null",
    "reasoning": "简要分析过程"
}}

intent 说明：
- schedule_query：用户想查火车时刻表、班次、票价、余票
- knowledge_query：用户问车站设施、服务、规则、线路介绍
- mixed：同时涉及两类
- unknown：无法判断或无关内容
"""
    
    try:
        response = llm.invoke(prompt)
        content = response.content.strip()
        print(f"[DEBUG] LLM响应长度: {len(content)} 字符")
        
        if content.startswith("```"):
            lines = content.split("\n")
            content = "\n".join(lines[1:-1]).replace("json", "").strip()
        
        result = json.loads(content)
    except Exception as e:
        print(f"[DEBUG] 解析失败: {e}")
        result = {
            "intent": "unknown",
            "departure": None,
            "arrival": None,
            "date": None,
            "reasoning": f"解析失败：{str(e)}"
        }
    
    print(f"[Intent] {result['intent']} | 出发:{result.get('departure')} | 到达:{result.get('arrival')} | 日期:{result.get('date')}")
    
    return {
        **state,
        "intent": result.get("intent", "unknown"),
        "departure": result.get("departure") if result.get("departure") not in [None, "null", ""] else None,
        "arrival": result.get("arrival") if result.get("arrival") not in [None, "null", ""] else None,
        "date": result.get("date") if result.get("date") not in [None, "null", ""] else None,
    }


if __name__ == "__main__":
    print(f"[DEBUG] API Key 前15位: {settings.DASHSCOPE_API_KEY[:15] if settings.DASHSCOPE_API_KEY else 'None'}")
    
    test_cases = [
        "我想查明天北京南到上海虹桥的高铁",
        "商务座提供什么服务？",
        "北京南站怎么坐地铁？",
        "hello world"
    ]
    
    for text in test_cases:
        print(f"\n{'='*50}")
        print(f"输入: {text}")
        state = RailwayState(
            messages=[], user_input=text, intent=None,
            departure=None, arrival=None, date=None,
            kg_result=None, rag_result=None, mcp_result=None, final_answer=None
        )
        result = intent_node(state)
        print(f"结果: intent={result['intent']}, departure={result['departure']}, arrival={result['arrival']}")