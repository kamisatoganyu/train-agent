"""
测试RAG向量检索模块
"""
import pytest
import os
import shutil
from pathlib import Path
from knowledge.rag_indexer import RailwayRAGIndexer


@pytest.fixture
def temp_chroma_dir(tmp_path, monkeypatch):
    """临时ChromaDB目录"""
    chroma_dir = tmp_path / "test_chroma"
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(chroma_dir))
    yield str(chroma_dir)
    # 清理
    if chroma_dir.exists():
        shutil.rmtree(chroma_dir)


@pytest.fixture
def sample_docs(tmp_path):
    """创建示例文档"""
    import json

    docs = [
        {
            "id": "test_001",
            "title": "北京南站介绍",
            "content": "北京南站位于北京市丰台区，是京沪高铁的起点站，设施齐全。",
            "tags": ["车站", "北京"]
        },
        {
            "id": "test_002",
            "title": "高铁票务规则",
            "content": "儿童身高1.2米以下免票，1.2-1.5米购买儿童票。",
            "tags": ["规则", "票务"]
        },
        {
            "id": "test_003",
            "title": "商务座服务",
            "content": "商务座提供免费餐食、充电、WIFI等服务。",
            "tags": ["座位", "服务"]
        }
    ]

    doc_file = tmp_path / "test_docs.json"
    with open(doc_file, 'w', encoding='utf-8') as f:
        json.dump(docs, f, ensure_ascii=False)

    return str(doc_file)


def test_indexer_initialization(temp_chroma_dir):
    """测试索引器初始化"""
    indexer = RailwayRAGIndexer(collection_name="test_collection")
    assert indexer.collection is not None
    assert indexer.model is not None


def test_build_index(temp_chroma_dir, sample_docs):
    """测试构建索引（切分后片段数 >= 原文档数）"""
    indexer = RailwayRAGIndexer(collection_name="test_collection")
    indexer.build_index(data_path=sample_docs)

    assert indexer.collection.count() >= 3


def test_query_semantic_search(temp_chroma_dir, sample_docs):
    """测试语义检索"""
    indexer = RailwayRAGIndexer(collection_name="test_collection")
    indexer.build_index(data_path=sample_docs)

    # 查询北京南站相关信息
    results = indexer.query("北京南站有什么特点？", n_results=2)

    assert len(results) > 0
    assert results[0]["id"] == "test_001"  # 应该匹配北京南站文档
    assert "similarity" in results[0]


def test_query_empty_index(temp_chroma_dir):
    """测试空索引查询"""
    indexer = RailwayRAGIndexer(collection_name="empty_collection")
    results = indexer.query("测试查询", n_results=3)

    assert len(results) == 0


def test_add_document(temp_chroma_dir):
    """测试增量添加文档（可能切分为多个片段）"""
    indexer = RailwayRAGIndexer(collection_name="test_add")

    indexer.add_document(
        doc_id="new_001",
        title="新增文档",
        content="这是新增的测试文档",
        tags=["测试"]
    )

    assert indexer.collection.count() >= 1


def test_delete_document(temp_chroma_dir, sample_docs):
    """测试删除文档"""
    indexer = RailwayRAGIndexer(collection_name="test_delete")
    indexer.build_index(data_path=sample_docs)

    initial_count = indexer.collection.count()
    indexer.delete_document("test_001")

    assert indexer.collection.count() == initial_count - 1


def test_reset_index(temp_chroma_dir, sample_docs):
    """测试重置索引"""
    indexer = RailwayRAGIndexer(collection_name="test_reset")
    indexer.build_index(data_path=sample_docs)

    assert indexer.collection.count() > 0

    indexer.reset_index()
    assert indexer.collection.count() == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
