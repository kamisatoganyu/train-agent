import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import requests
from datetime import datetime
from core.state import RailwayState
from config.settings import settings


def mcp_node(state: RailwayState) -> RailwayState:
    departure = state.get("departure")
    arrival = state.get("arrival")
    date = state.get("date") or datetime.now().strftime("%Y-%m-%d")
    
    if not (departure and arrival):
        return {**state, "mcp_result": "缺少出发站或到达站，无法查询实时时刻表"}
    
    api_key = settings.JUHE_API_KEY
    if not api_key:
        return {**state, "mcp_result": "错误：未配置 JUHE_API_KEY"}
    
    url = "https://apis.juhe.cn/fapigw/train/query"
    params = {
        "key": api_key,
        "search_type": "1",
        "departure_station": departure,
        "arrival_station": arrival,
        "date": date,
        "filter": "G",
        "enable_booking": "1"
    }
    
    try:
        resp = requests.get(url, params=params, timeout=15)
        data = resp.json()
        
        if data.get("error_code") != 0:
            reason = data.get("reason", "未知错误")
            return {**state, "mcp_result": f"API 查询失败: {reason}"}
        
        trains = data.get("result", [])
        if not trains:
            return {**state, "mcp_result": f"{date} {departure} → {arrival} 暂无可预订班次"}
        
        lines = [f"【{date} {departure} → {arrival} 实时车次查询】\n"]
        for t in trains[:5]:
            flags = " ".join(t.get("train_flags", []))
            prices = " | ".join([
                f"{p['seat_name']}: ¥{p['price']} (余{p.get('num', '无')})"
                for p in t.get("prices", [])
            ])
            lines.append(
                f"▶ {t['train_no']} | {t['departure_time']} → {t['arrival_time']} | "
                f"历时 {t['duration']} {flags}\n  {prices}"
            )
        
        mcp_result = "\n\n".join(lines)
        print(f"[MCP] 查询成功，返回 {len(trains)} 班列车（显示前5班）")
        return {**state, "mcp_result": mcp_result}
        
    except Exception as e:
        return {**state, "mcp_result": f"查询异常: {str(e)}"}


if __name__ == "__main__":
    test = RailwayState(
        messages=[], user_input="查北京南到上海虹桥的高铁",
        intent="schedule_query", departure="北京南", arrival="上海虹桥", date="2026-06-04",
        kg_result=None, rag_result=None, mcp_result=None, final_answer=None
    )
    result = mcp_node(test)
    print(f"\n[MCP结果]\n{result['mcp_result']}")