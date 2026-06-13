import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from core.state import RailwayState
from config.settings import settings
from neo4j import GraphDatabase


def kg_node(state: RailwayState) -> RailwayState:
    user_input = state["user_input"]
    departure = state.get("departure")
    arrival = state.get("arrival")
    
    try:
        driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        with driver.session() as session:
            session.run("RETURN 1")
    except Exception as e:
        print(f"[KG] Neo4j 连接失败 ({e})，跳过 KG 查询，交给 RAG 兜底")
        return {**state, "kg_result": "知识图谱连接失败，跳过"}
    
    results = []
    
    if departure and arrival:
        with driver.session() as session:
            query = """
                MATCH path = (a:Station {name: $start})-[:CONNECTED_TO*]->(b:Station {name: $end})
                RETURN [node in nodes(path) | node.name] as stations,
                       reduce(d = 0, r in relationships(path) | d + r.distance) as total_distance,
                       reduce(t = 0, r in relationships(path) | t + r.duration) as total_duration
            """
            result = session.run(query, start=departure, end=arrival)
            records = [r.data() for r in result]
            
            if records:
                for idx, rec in enumerate(records, 1):
                    path_str = " → ".join(rec["stations"])
                    dist = rec["total_distance"]
                    dur = rec["total_duration"]
                    results.append(f"方案{idx}: {path_str} | 总距离 {dist}km | 总历时约 {dur}分钟")
            else:
                results.append(f"知识图谱中未找到从 {departure} 到 {arrival} 的直达路径，可能需要换乘。")
    
    lines = ["京沪高铁", "京广高铁", "沪昆高铁", "成渝高铁"]
    mentioned_line = next((l for l in lines if l in user_input), None)
    
    if mentioned_line:
        with driver.session() as session:
            query = """
                MATCH (s:Station)-[:ON_LINE]->(l:Line {name: $line})
                RETURN s.name as station, s.city as city
                ORDER BY s.name
            """
            result = session.run(query, line=mentioned_line)
            stations = [f"{r['station']}({r['city']})" for r in result]
            if stations:
                results.append(f"{mentioned_line} 沿线车站: {' → '.join(stations)}")
    
    if not (departure and arrival) and not mentioned_line:
        with driver.session() as session:
            all_stations = [r["name"] for r in session.run("MATCH (s:Station) RETURN s.name as name").data()]
            found_station = next((s for s in all_stations if s in user_input), None)
            
            if found_station:
                query = """
                    MATCH (s:Station {name: $name})-[:BELONGS_TO]->(c:City)
                    OPTIONAL MATCH (s)-[:ON_LINE]->(l:Line)
                    RETURN s.name as station, s.grade as grade, c.name as city, collect(l.name) as lines
                """
                result = session.run(query, name=found_station).single()
                if result:
                    lines_str = "、".join(result["lines"]) if result["lines"] else "暂无"
                    results.append(f"{result['station']} 位于 {result['city']}，等级为 {result['grade']}，所属线路: {lines_str}")
    
    driver.close()
    
    kg_result = "\n".join(results) if results else "知识图谱未检索到相关结构化信息"
    print(f"[KG] 查询结果:\n{kg_result}")
    
    return {**state, "kg_result": kg_result}


if __name__ == "__main__":
    test_cases = [
        RailwayState(
            messages=[], user_input="北京南到上海虹桥有哪些站", intent="schedule_query",
            departure="北京南", arrival="上海虹桥", date=None,
            kg_result=None, rag_result=None, mcp_result=None, final_answer=None
        ),
        RailwayState(
            messages=[], user_input="上海站有什么设施", intent="knowledge_query",
            departure=None, arrival=None, date=None,
            kg_result=None, rag_result=None, mcp_result=None, final_answer=None
        )
    ]
    
    for state in test_cases:
        print(f"\n{'='*50}")
        print(f"输入: {state['user_input']}")
        result = kg_node(state)
        print(f"KG结果:\n{result['kg_result']}")