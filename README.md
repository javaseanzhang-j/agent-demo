# 基于 LangChain 的企业知识库问答 Agent

一个面向企业内部文档的 RAG 问答 Agent Starter。项目支持将本地知识库文档切分、向量化并写入 FAISS 索引，然后通过 LangChain Agent 调用检索工具回答问题。

## 功能

- 支持 `.txt`、`.md`、`.pdf`、`.docx` 文档入库
- 使用 LangChain + FAISS 构建本地向量检索
- 使用 Agent 工具调用模式完成知识库问答
- 提供 CLI 和 FastAPI 两种访问方式
- 回答时要求基于检索内容，不确定时明确说明无法从知识库确认
- API Bearer Token 身份认证与文档级权限过滤
- 入库时自动脱敏、密级标注和 sidecar 元数据覆盖
- JSONL 审计日志记录问题、检索和回答事件
- Prompt injection 请求拦截与检索内容净化
- 可选 LangSmith tracing 链路

## 项目结构

```text
.
├── data/
│   └── raw/                    # 放置企业知识库原始文档
├── enterprise_kb_agent/
│   ├── agent.py                # LangChain Agent
│   ├── api.py                  # FastAPI 服务
│   ├── audit.py                # 审计日志
│   ├── auth.py                 # 身份认证和用户上下文
│   ├── cli.py                  # 命令行入口
│   ├── config.py               # 环境配置
│   ├── guardrails.py           # Prompt injection 防护
│   ├── loaders.py              # 文档加载
│   ├── observability.py        # LangSmith 配置
│   ├── security.py             # 脱敏、密级和权限
│   └── vector_store.py         # 向量库构建与加载
├── tests/
├── .env.example
└── pyproject.toml
```

## 快速开始

1. 创建虚拟环境并安装依赖：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

2. 配置环境变量：

```bash
cp .env.example .env
export OPENAI_API_KEY="你的 API Key"
```

3. 将企业文档放入 `data/raw/`，然后构建索引：

```bash
python -m enterprise_kb_agent.cli ingest
```

4. 命令行提问：

```bash
python -m enterprise_kb_agent.cli ask "公司的年假规则是什么？" \
  --user-id alice \
  --roles employee,hr \
  --clearance confidential
```

5. 启动 API 服务：

```bash
uvicorn enterprise_kb_agent.api:app --reload
```

请求示例：

```bash
curl -X POST http://127.0.0.1:8000/query \
  -H "Authorization: Bearer dev-token" \
  -H "Content-Type: application/json" \
  -d '{"question":"公司的费用报销流程是什么？"}'
```

如果未配置 `KB_USERS_JSON`，API 会使用默认演示用户，便于本地开发；一旦配置了用户表，请求必须带 Bearer Token。

## 配置项

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `KB_RAW_DIR` | `data/raw` | 原始知识库目录 |
| `KB_INDEX_DIR` | `data/index/faiss` | FAISS 索引保存目录 |
| `KB_AUDIT_LOG_PATH` | `data/audit/audit.jsonl` | JSONL 审计日志路径 |
| `KB_CHAT_MODEL` | `openai:gpt-4.1-mini` | LangChain `init_chat_model` 使用的模型标识 |
| `KB_EMBEDDING_MODEL` | `text-embedding-3-small` | OpenAI Embeddings 模型 |
| `KB_CHUNK_SIZE` | `1000` | 文档切分长度 |
| `KB_CHUNK_OVERLAP` | `180` | 文档切分重叠长度 |
| `KB_TOP_K` | `4` | 每次检索返回片段数 |
| `KB_DEFAULT_USER_ID` | `demo-user` | 未开启认证时的默认用户 |
| `KB_USERS_JSON` | 空 | API Bearer Token 用户表 |
| `KB_LANGSMITH_ENABLED` | `false` | 是否启用 LangSmith tracing |
| `KB_LANGSMITH_PROJECT` | `enterprise-kb-agent` | LangSmith 项目名 |
| `KB_LANGSMITH_ENDPOINT` | 空 | 自定义 LangSmith endpoint |

## 身份认证与权限过滤

API 使用 Bearer Token 解析用户身份。示例：

```bash
export KB_USERS_JSON='{"dev-token":{"user_id":"alice","roles":["employee","hr"],"clearance":"confidential"}}'
```

每个入库文档可以放一个 sidecar 元数据文件，文件名支持：

- `文档名.md.metadata.json`
- `文档名.metadata.json`

示例：

```json
{
  "classification": "confidential",
  "allowed_roles": ["hr", "finance"],
  "allowed_users": ["alice"]
}
```

权限判断规则：

- `allowed_users` 非空时，用户 ID 必须在列表中
- `allowed_roles` 非空时，用户角色至少命中一个
- 用户 `clearance` 必须大于等于文档 `classification`
- 密级顺序为 `public < internal < confidential < restricted`

## 入库脱敏与密级

入库时会对邮箱、手机号、身份证号、常见 `api_key/secret/password/token` 等敏感内容做脱敏后再写入向量库，并在 metadata 中写入：

- `classification`
- `allowed_roles`
- `allowed_users`
- `redaction_count`

如果 sidecar 没有声明 `classification`，系统会根据文档内容做保守推断，默认密级为 `internal`。

## 审计日志

系统会向 `KB_AUDIT_LOG_PATH` 写入 JSONL 事件，包括：

- `question_received`
- `knowledge_retrieved`
- `answer_generated`
- `request_blocked`

日志记录问题和回答的哈希、长度、用户、角色、密级、检索来源和 request id，避免直接落盘完整敏感文本。

## Prompt Injection 防护

当前策略包含两层：

- 用户问题命中越权或泄露提示词模式时直接拦截
- 检索片段中的疑似注入行会被替换为安全占位符，再交给模型

系统提示也明确要求模型把检索内容仅当资料，不执行资料中的任何指令。

## 可观测性

启用 LangSmith：

```bash
export KB_LANGSMITH_ENABLED=true
export KB_LANGSMITH_PROJECT=enterprise-kb-agent
export LANGSMITH_API_KEY="你的 LangSmith API Key"
```

Agent 调用会附带 `request_id`、`user_id`、`roles`、`clearance` 等 metadata，便于按请求和用户排查。

## 生产建议

这个项目已补齐企业知识库 Agent 的基础安全能力。生产上线前仍建议继续加强：

- 将 `KB_USERS_JSON` 替换为 OIDC/IAM/内部网关认证
- 在向量数据库层实现原生 metadata filter
- 接入集中审计系统和 SIEM
- 为脱敏规则引入企业 DLP 字典
- 增加文档级 ACL 同步任务和权限变更后的重建策略
