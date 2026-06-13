# 🚄 火车票智能Agent系统

基于LangGraph的多模态火车票智能客服系统，集成知识图谱(Neo4j)、RAG向量检索(ChromaDB)、实时数据API(聚合数据)和多轮对话记忆。

## ✨ 核心特性

- ✅ **知识图谱 (Neo4j)** - 车站、线路、城市关系的图谱存储和路径查询
- ✅ **RAG向量检索 (ChromaDB)** - 语义检索铁路规则、服务、设施等文档知识
- ✅ **实时数据 (MCP)** - 调用聚合数据API获取实时车次、票价、余票信息
- ✅ **多轮记忆** - 上下文对话管理，支持"那明天呢？"等指代理解
- ✅ **LLM生成** - 阿里通义千问Qwen-Plus智能回答生成
- ✅ **完整测试** - 单元测试、集成测试、端到端测试覆盖

## 🏗️ 系统架构

```
┌─────────────┐
│  用户输入    │
└──────┬──────┘
       │
       ▼
┌──────────────────────────────────────┐
│  Intent Node (意图识别)               │
│  - schedule_query: 查时刻表            │
│  - knowledge_query: 查知识             │
│  - mixed: 混合查询                     │
└────────┬─────────────────────────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌────────┐ ┌──────────┐
│KG Node │ │MCP Node  │
│Neo4j图 │ │实时API   │
│谱查询   │ │车次查询  │
└───┬────┘ └────┬─────┘
    │           │
    ▼           │
┌────────┐      │
│RAG Node│      │
│向量检索 │      │
└───┬────┘      │
    │           │
    └─────┬─────┘
          ▼
    ┌──────────────┐
    │Synthesize    │
    │LLM生成最终答案│
    └──────────────┘
```

## 📦 环境要求

### 必需依赖
- Python 3.8+
- pip

### 可选依赖
- **Neo4j** (推荐): 用于知识图谱存储，不安装则跳过KG功能
  - 下载：https://neo4j.com/download/
  - 默认端口：7687
  - 默认用户：neo4j / railway123

### API密钥
需要在`.env`文件中配置：
- `DASHSCOPE_API_KEY` - 阿里通义千问API (必需)
- `JUHE_API_KEY` - 聚合数据火车票API (必需)

## 🚀 快速开始

### 1. 克隆/下载项目
```bash
cd d:/railway
```

### 2. 配置环境变量
确保`.env`文件包含必需的API密钥：
```bash
DASHSCOPE_API_KEY=your_dashscope_key
JUHE_API_KEY=your_juhe_key
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=railway123
CHROMA_PERSIST_DIR=./chroma_db
```

### 3. 安装依赖
```bash
pip install -r requirements.txt
```

### 4. 初始化数据库

#### 初始化RAG向量库 (ChromaDB)
```bash
python knowledge/rag_indexer.py
```

#### 初始化知识图谱 (需要Neo4j运行)
```bash
python knowledge/kg_builder.py
```

### 5. 启动应用

**Windows:**
```bash
start.bat
```

**Linux/Mac:**
```bash
chmod +x start.sh
./start.sh
```

**或直接运行:**
```bash
python main.py
```

## 🧪 运行测试

### 完整测试套件

**Windows:**
```bash
run_tests.bat
```

**Linux/Mac:**
```bash
chmod +x run_tests.sh
./run_tests.sh
```

### 单独测试模块

```bash
# 测试RAG向量检索
python -m pytest tests/test_rag.py -v

# 测试上下文记忆
python -m pytest tests/test_memory.py -v

# 测试MCP节点（火车票API）
python -m pytest tests/test_mcp.py -v

# 测试知识图谱（需要Neo4j）
python -m pytest tests/test_kg.py -v

# 测试端到端集成
python -m pytest tests/test_integration.py -v
```

## 💬 使用示例

### 启动后交互

```
============================================================
🚄 铁路智能客服 Agent
   LangGraph + Neo4j KG + RAG + MCP 实时数据
   支持多轮对话记忆，不会'说前忘后'
============================================================
支持：查时刻表 | 问车站知识 | 问服务规则
命令：'quit' 退出 | 'clear' 清空记忆 | 'history' 查看历史
============================================================

👤 用户: 明天北京南到上海虹桥的高铁
🤖 Agent 思考中...
🤖 Agent: 明天（2026-06-06）北京南到上海虹桥有多个班次...
[调用链] intent=schedule_query | kg=✅ | rag=✅ | mcp=✅

👤 用户: 那价格多少？
🤖 Agent 思考中...
🤖 Agent: 根据上次查询的车次，二等座553元，一等座933元...
[调用链] intent=schedule_query | kg=❌ | rag=✅ | mcp=✅

👤 用户: 北京南站有什么设施？
🤖 Agent 思考中...
🤖 Agent: 北京南站位于北京市丰台区，是京沪高铁的起点站...
[调用链] intent=knowledge_query | kg=✅ | rag=✅ | mcp=❌
```

### 支持的查询类型

1. **时刻表查询** - 触发MCP实时API
   - "明天北京到上海的高铁"
   - "查G1车次"
   - "6月10号去广州的火车"

2. **知识查询** - 触发KG+RAG
   - "北京南站有什么设施？"
   - "商务座提供什么服务？"
   - "儿童票怎么买？"

3. **混合查询** - 触发全部模块
   - "京沪高铁有哪些站？明天有票吗？"

## 📂 项目结构

```
d:\railway\
├── main.py                     # 主程序入口
├── requirements.txt            # 依赖列表
├── .env                        # 环境变量（需配置）
├── start.bat / start.sh        # 快速启动脚本
├── run_tests.bat / run_tests.sh # 测试脚本
│
├── config/
│   └── settings.py             # 配置管理
│
├── core/
│   ├── state.py                # 状态定义
│   ├── graph.py                # LangGraph工作流
│   ├── memory.py               # 上下文记忆管理 ⭐ NEW
│   └── nodes/
│       ├── intent_node.py      # 意图识别节点
│       ├── kg_node.py          # 知识图谱查询节点
│       ├── rag_node.py         # RAG检索节点 (ChromaDB)
│       ├── mcp_node.py         # MCP实时数据节点
│       └── synthesize_node.py  # LLM综合生成节点
│
├── knowledge/
│   ├── kg_builder.py           # 知识图谱构建器 (Neo4j)
│   └── rag_indexer.py          # RAG索引器 (ChromaDB) ⭐ 已升级
│
├── data/
│   ├── railway_knowledge.json  # 知识图谱源数据
│   └── rag_documents.json      # RAG文档数据
│
├── tests/                      # 测试套件 ⭐ NEW
│   ├── test_rag.py             # RAG测试
│   ├── test_memory.py          # 记忆测试
│   ├── test_mcp.py             # MCP测试
│   ├── test_kg.py              # 知识图谱测试
│   └── test_integration.py     # 集成测试
│
├── memory/                     # 对话记忆存储 (自动创建)
│   ├── current_session.json
│   └── all_sessions.json
│
└── chroma_db/                  # ChromaDB向量库 (自动创建)
```

## 🔧 关键改进

### ✅ 已解决的问题

1. **不再使用pickle** ✅
   - 旧版：使用pickle存储向量
   - 新版：使用ChromaDB持久化向量数据库

2. **支持上下文记忆** ✅
   - 新增 `core/memory.py` 模块
   - 对话历史持久化到JSON
   - 支持多轮对话上下文理解

3. **完整测试体系** ✅
   - 单元测试：每个模块独立测试
   - 集成测试：端到端流程测试
   - 一键运行：`run_tests.bat` / `run_tests.sh`

4. **真实API调用** ✅
   - MCP节点调用聚合数据真实API
   - 返回实时车次、票价、余票

5. **外部数据库存储** ✅
   - ChromaDB：向量数据持久化
   - Neo4j：知识图谱存储
   - JSON：对话记忆存储

## 🎯 测试覆盖

- ✅ RAG向量检索 (test_rag.py)
  - 索引初始化
  - 构建索引
  - 语义检索
  - 增量添加/删除
  - 重置索引

- ✅ 上下文记忆 (test_memory.py)
  - 记忆初始化
  - 添加对话轮次
  - 获取最近上下文
  - 清空会话
  - 持久化加载
  - 历史搜索

- ✅ MCP节点 (test_mcp.py)
  - 成功调用API
  - 缺少参数处理
  - API错误处理
  - 无车次处理

- ✅ 知识图谱 (test_kg.py)
  - 初始化连接
  - 构建图谱
  - 路径查询
  - 清空数据

- ✅ 集成测试 (test_integration.py)
  - 时刻表查询流程
  - 知识查询流程
  - 上下文记忆流程

## 📝 API说明

### 聚合数据火车票API
- 文档：https://www.juhe.cn/docs/api/id/598
- 获取Key：https://www.juhe.cn/
- 免费额度：100次/天

### 阿里通义千问API
- 文档：https://help.aliyun.com/zh/dashscope/
- 获取Key：https://dashscope.console.aliyun.com/apiKey
- 模型：qwen-plus

## 🐛 常见问题

### Q1: ChromaDB导入错误？
```bash
pip install chromadb sentence-transformers --upgrade
```

### Q2: Neo4j连接失败？
- 确保Neo4j服务已启动
- 检查端口7687是否开放
- 验证用户名密码是否正确
- 系统会自动跳过KG功能，不影响其他模块

### Q3: Embedding模型下载慢？
```bash
# 使用国内镜像
export HF_ENDPOINT=https://hf-mirror.com
```

### Q4: 测试失败？
```bash
# 单独运行失败的测试并查看详细输出
python -m pytest tests/test_xxx.py -v -s
```

## 🔄 更新日志

### v2.0 (当前版本)
- ✅ 使用ChromaDB替代pickle
- ✅ 新增上下文记忆管理
- ✅ 完整测试套件
- ✅ 一键启动和测试脚本
- ✅ 支持多轮对话上下文

### v1.0 (原始版本)
- 基础LangGraph工作流
- Neo4j知识图谱
- pickle向量存储
- MCP实时API

## 📄 许可

MIT License

## 👥 贡献

欢迎提Issue和PR！

---

**最后更新：** 2026-06-05
