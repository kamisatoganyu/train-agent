"""
测试知识图谱模块
"""
import pytest
from neo4j import GraphDatabase
from knowledge.kg_builder import RailwayKGBuilder
import os


@pytest.fixture
def neo4j_connection():
    """Neo4j连接fixture"""
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "railway123")

    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        driver.verify_connectivity()
        yield driver
        driver.close()
    except Exception as e:
        pytest.skip(f"Neo4j不可用: {e}")


@pytest.fixture
def kg_builder(neo4j_connection):
    """知识图谱构建器fixture"""
    builder = RailwayKGBuilder()
    # 清空测试数据
    builder.clear_data()
    yield builder
    # 清理
    builder.clear_data()
    builder.close()


def test_kg_builder_initialization(kg_builder):
    """测试初始化"""
    assert kg_builder.driver is not None


def test_clear_data(kg_builder):
    """测试清空数据"""
    kg_builder.clear_data()

    with kg_builder.driver.session() as session:
        result = session.run("MATCH (n) RETURN count(n) as count")
        count = result.single()["count"]
        assert count == 0


def test_build_graph(kg_builder):
    """测试构建图谱"""
    # 使用真实数据文件
    if not os.path.exists("data/railway_knowledge.json"):
        pytest.skip("数据文件不存在")

    kg_builder.build_graph()

    # 验证节点创建
    with kg_builder.driver.session() as session:
        station_count = session.run("MATCH (s:Station) RETURN count(s) as count").single()["count"]
        assert station_count > 0

        line_count = session.run("MATCH (l:Line) RETURN count(l) as count").single()["count"]
        assert line_count > 0


def test_query_path(kg_builder):
    """测试路径查询"""
    if not os.path.exists("data/railway_knowledge.json"):
        pytest.skip("数据文件不存在")

    kg_builder.build_graph()

    # 查询路径
    paths = kg_builder.query_path("北京南", "上海虹桥")

    assert len(paths) > 0
    assert "stations" in paths[0]
    assert "total_distance" in paths[0]
    assert "北京南" in paths[0]["stations"]
    assert "上海虹桥" in paths[0]["stations"]


def test_query_nonexistent_path(kg_builder):
    """测试查询不存在的路径"""
    kg_builder.build_graph()

    paths = kg_builder.query_path("不存在站A", "不存在站B")
    assert len(paths) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
