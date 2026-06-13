import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from core.state import RailwayState
from knowledge.rag_indexer import RailwayRAGIndexer


def rag_node(state: RailwayState) -> RailwayState:
    user_input = state["user_input"]

    print("[RAG] 正在初始化索引...")
    indexer = RailwayRAGIndexer()

    print(f"[RAG] 正在检索: {user_input}")
    try:
        results = indexer.query(user_input, n_results=3)
        print(f"[RAG] 检索完成，找到 {len(results)} 条结果")
    except Exception as e:
        print(f"[RAG] 检索异常: {e}")
        return {**state, "rag_result": "RAG 检索异常"}

    fragments = []
    for idx, r in enumerate(results, 1):
        fragments.append(f"[相关文档{idx}] {r['title']} (相似度: {r['similarity']})\n{r['content']}")

    rag_result = "\n\n".join(fragments) if fragments else "未检索到相关文档知识"
    return {**state, "rag_result": rag_result}


if __name__ == "__main__":
    test = RailwayState(
        messages=[], user_input="上海站有什么设施",
        intent="knowledge_query", departure=None, arrival=None, date=None,
        kg_result=None, rag_result=None, mcp_result=None, final_answer=None
    )
    result = rag_node(test)
    print(f"\n[RAG结果]\n{result['rag_result'][:300]}")