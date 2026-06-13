import json
from neo4j import GraphDatabase
import os
from dotenv import load_dotenv

load_dotenv()

class RailwayKGBuilder:
    def __init__(self):
        uri = os.getenv("NEO4J_URI")
        user = os.getenv("NEO4J_USER")
        password = os.getenv("NEO4J_PASSWORD")
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        self.driver.close()
    
    def clear_data(self):
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
        print("✅ 已清空旧数据")
    
    def build_graph(self, data_path="data/railway_knowledge.json"):
        with open(data_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        with self.driver.session() as session:
            for station in data["stations"]:
                session.run("""
                    CREATE (s:Station {name: $name, code: $code, city: $city, grade: $grade})
                """, station)
            print(f"✅ 创建 {len(data['stations'])} 个车站节点")
            
            for line in data["lines"]:
                session.run("""
                    CREATE (l:Line {name: $name, type: $type, speed: $speed})
                """, line)
            print(f"✅ 创建 {len(data['lines'])} 个线路节点")
            
            for station in data["stations"]:
                session.run("""
                    MATCH (s:Station {name: $name})
                    MERGE (c:City {name: $city})
                    CREATE (s)-[:BELONGS_TO]->(c)
                """, station)
            print("✅ 创建城市归属关系")
            
            for rel in data["relations"]["on_line"]:
                session.run("""
                    MATCH (s:Station {name: $station}), (l:Line {name: $line})
                    CREATE (s)-[:ON_LINE]->(l)
                """, {"station": rel[0], "line": rel[1]})
            print("✅ 创建线路归属关系")
            
            for conn in data["relations"]["connected_to"]:
                session.run("""
                    MATCH (a:Station {name: $from}), (b:Station {name: $to})
                    CREATE (a)-[:CONNECTED_TO {distance: $distance, duration: $duration, line: $line}]->(b)
                """, conn)
            print(f"✅ 创建 {len(data['relations']['connected_to'])} 条连通关系")
            
        print("\n🎉 知识图谱构建完成！")
    
    def query_path(self, start, end):
        with self.driver.session() as session:
            result = session.run("""
                MATCH path = (a:Station {name: $start})-[:CONNECTED_TO*]->(b:Station {name: $end})
                RETURN [node in nodes(path) | node.name] as stations,
                       reduce(d = 0, r in relationships(path) | d + r.distance) as total_distance
            """, start=start, end=end)
            return [record.data() for record in result]

if __name__ == "__main__":
    builder = RailwayKGBuilder()
    builder.clear_data()
    builder.build_graph()
    
    print("\n🔍 测试查询：北京南 → 上海虹桥")
    paths = builder.query_path("北京南", "上海虹桥")
    for p in paths:
        print(f"路径: {' -> '.join(p['stations'])}，总距离: {p['total_distance']}km")
    
    print("\n🔍 测试查询：北京西 → 广州南")
    paths = builder.query_path("北京西", "广州南")
    for p in paths:
        print(f"路径: {' -> '.join(p['stations'])}，总距离: {p['total_distance']}km")
    
    print("\n🔍 测试查询：跨线路换乘（京沪→沪昆）")
    paths = builder.query_path("北京南", "昆明南")
    for p in paths:
        print(f"路径: {' -> '.join(p['stations'])}，总距离: {p['total_distance']}km")
    
    print("\n🔍 测试查询：成渝高铁")
    paths = builder.query_path("成都东", "重庆北")
    for p in paths:
        print(f"路径: {' -> '.join(p['stations'])}，总距离: {p['total_distance']}km")
    
    builder.close()