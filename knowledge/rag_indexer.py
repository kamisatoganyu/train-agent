"""
RAG向量索引器 - 离线友好版本
使用更小的模型，支持手动下载
"""
import json
import os
from typing import List, Dict, Optional
import chromadb
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

# 配置HuggingFace镜像
os.environ['HF_ENDPOINT'] = os.getenv('HF_ENDPOINT', 'https://hf-mirror.com')


class RailwayRAGIndexer:
    """铁路知识RAG索引器 - 离线友好版本"""

    def __init__(self, collection_name: str = "railway_docs"):
        self.persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
        os.makedirs(self.persist_dir, exist_ok=True)

        print(f"[*] 初始化 ChromaDB，存储路径: {self.persist_dir}")
        self.client = chromadb.PersistentClient(path=self.persist_dir)

        # 尝试加载embedding模型（如果失败，将使用ChromaDB内置的默认embedding）
        self.use_custom_embedding = False
        try:
            from sentence_transformers import SentenceTransformer
            model_name = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")
            print(f"[*] 尝试加载 Embedding 模型: {model_name}")
            self.model = SentenceTransformer(model_name)
            self.use_custom_embedding = True
            print(f"[+] Embedding 模型加载成功")
        except Exception as e:
            print(f"[!] 无法加载自定义Embedding模型: {e}")
            print(f"[*] 将使用ChromaDB默认embedding功能")
            self.model = None
            self.use_custom_embedding = False

        # 获取或创建collection
        try:
            self.collection = self.client.get_collection(name=collection_name)
            print(f"[+] 加载现有集合: {collection_name}, 文档数: {self.collection.count()}")
        except:
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            print(f"[+] 创建新集合: {collection_name}")

        # 初始化文本切分器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=200,
            chunk_overlap=20,
            separators=["\n\n", "\n", "。", "，", " ", ""]
        )

    def build_index(self, data_path: str = "data/rag_documents.json"):
        """构建索引 - 从JSON文件加载文档，切分后存入"""
        with open(data_path, "r", encoding="utf-8") as f:
            raw_docs = json.load(f)

        print(f"[*] 准备索引 {len(raw_docs)} 条文档...")

        # 切分文档
        all_ids = []
        all_documents = []
        all_metadatas = []

        for d in raw_docs:
            chunks = self.text_splitter.split_text(d["content"])
            for idx, chunk in enumerate(chunks):
                all_ids.append(f"{d['id']}_chunk_{idx}")
                all_documents.append(chunk)
                all_metadatas.append({
                    "title": d["title"],
                    "tags": ",".join(d["tags"]),
                    "doc_id": str(d["id"]),
                    "chunk_index": idx
                })

        print(f"[*] 文档切分完成，共 {len(all_documents)} 个片段")

        if self.use_custom_embedding:
            # 使用自定义embedding
            print(f"[*] 使用自定义模型生成 Embeddings...")
            embeddings = self.model.encode(all_documents, show_progress_bar=True)
            embeddings_list = embeddings.tolist()

            # 分批插入
            batch_size = 1000
            for i in range(0, len(all_ids), batch_size):
                batch_end = min(i + batch_size, len(all_ids))
                self.collection.add(
                    ids=all_ids[i:batch_end],
                    embeddings=embeddings_list[i:batch_end],
                    documents=all_documents[i:batch_end],
                    metadatas=all_metadatas[i:batch_end]
                )
                print(f"[*] 已索引 {batch_end}/{len(all_ids)} 条片段")
        else:
            # 使用ChromaDB默认embedding（不需要手动生成embedding）
            print(f"[*] 使用ChromaDB默认embedding...")
            batch_size = 100
            for i in range(0, len(all_ids), batch_size):
                batch_end = min(i + batch_size, len(all_ids))
                self.collection.add(
                    ids=all_ids[i:batch_end],
                    documents=all_documents[i:batch_end],
                    metadatas=all_metadatas[i:batch_end]
                )
                print(f"[*] 已索引 {batch_end}/{len(all_ids)} 条片段")

        print(f"[+] 索引构建完成！共 {self.collection.count()} 条片段")
        print(f"    存储路径: {self.persist_dir}")

    def query(self, question: str, n_results: int = 3) -> List[Dict]:
        """语义检索"""
        if self.collection.count() == 0:
            print("[!] 警告：索引为空，请先运行 build_index()")
            return []

        try:
            if self.use_custom_embedding:
                # 使用自定义embedding
                query_embedding = self.model.encode([question]).tolist()
                results = self.collection.query(
                    query_embeddings=query_embedding,
                    n_results=n_results
                )
            else:
                # 使用ChromaDB默认embedding
                results = self.collection.query(
                    query_texts=[question],
                    n_results=n_results
                )

            # 格式化结果
            formatted_results = []
            for i in range(len(results['ids'][0])):
                formatted_results.append({
                    "id": results['metadatas'][0][i].get('doc_id', results['ids'][0][i]),
                    "title": results['metadatas'][0][i]['title'],
                    "content": results['documents'][0][i],
                    "similarity": round(1 - results['distances'][0][i], 4)
                })

            return formatted_results
        except Exception as e:
            print(f"[!] 查询错误: {e}")
            return []

    def add_document(self, doc_id: str, title: str, content: str, tags: List[str]):
        """增量添加单个文档，自动切分"""
        try:
            chunks = self.text_splitter.split_text(content)
            ids = [f"{doc_id}_chunk_{idx}" for idx in range(len(chunks))]
            metadatas = [
                {"title": title, "tags": ",".join(tags), "doc_id": doc_id, "chunk_index": idx}
                for idx in range(len(chunks))
            ]

            if self.use_custom_embedding:
                embeddings = self.model.encode(chunks).tolist()
                self.collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    documents=chunks,
                    metadatas=metadatas
                )
            else:
                self.collection.add(
                    ids=ids,
                    documents=chunks,
                    metadatas=metadatas
                )
            print(f"[+] 已添加文档: {doc_id} - {title} ({len(chunks)} 个片段)")
        except Exception as e:
            print(f"[!] 添加文档失败: {e}")

    def delete_document(self, doc_id: str):
        """删除文档（删除该文档的所有片段）"""
        # 先查找该文档的所有片段
        results = self.collection.get(where={"doc_id": doc_id})
        if results and results["ids"]:
            self.collection.delete(ids=results["ids"])
            print(f"[+] 已删除文档: {doc_id} ({len(results['ids'])} 个片段)")
        else:
            print(f"[!] 未找到文档: {doc_id}")

    def reset_index(self):
        """清空索引"""
        collection_name = self.collection.name
        self.client.delete_collection(name=collection_name)
        self.collection = self.client.create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        print(f"[+] 已重置集合: {collection_name}")


if __name__ == "__main__":
    print("=" * 60)
    print("RAG 向量索引构建器")
    print("=" * 60)

    indexer = RailwayRAGIndexer()

    # 重置并重建索引
    print("\n[1/2] 重置并构建索引...")
    indexer.reset_index()
    indexer.build_index()

    # 测试查询
    print("\n[2/2] 测试语义检索...")
    test_questions = [
        "北京南站有什么设施？",
        "商务座能吃饭吗？",
        "带小孩坐高铁怎么买票？",
        "京广高铁经过哪些城市？"
    ]

    print("\n" + "="*60)
    print("RAG 语义检索测试")
    print("="*60)

    for q in test_questions:
        print(f"\n问题: {q}")
        results = indexer.query(q, n_results=2)
        if results:
            for r in results:
                print(f"  [相似度: {r['similarity']}] {r['title']}")
                print(f"    {r['content'][:80]}...")
        else:
            print("  无结果")

    print("\n" + "="*60)
    print("OK - RAG index built successfully!")
    print("="*60)
