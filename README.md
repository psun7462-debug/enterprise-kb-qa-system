# 企业知识库智能问答系统

一个本地可运行、前后端分离的 RAG 企业知识库问答 MVP。系统支持用户注册登录、创建知识库、上传 TXT 文档、文本切分、Embedding 向量化、Chroma 检索、调用大模型生成答案、展示引用来源并保存问答历史。

## 技术栈

- 后端：Python、FastAPI、SQLAlchemy、MySQL、Redis、Chroma、LangChain Text Splitters、JWT
- 前端：Vue 3、TypeScript、Vite、Pinia、Vue Router、Axios、Ant Design Vue
- AI：OpenAI-compatible Chat / Embedding API，配置项全部放在 `backend/.env`

## 目录结构

```text
backend/      FastAPI 后端、RAG 服务、数据库模型、初始化 SQL
frontend/     Vue 3 前端应用
docker-compose.yml
README.md
```

## 本地启动

### 1. 启动 MySQL 和 Redis

```powershell
docker compose -p enterprise-kb up -d
```

如果只想启动 Redis：

```powershell
docker compose -p enterprise-kb up -d redis
```

注意：需要先启动 Docker Desktop。由于当前项目路径包含中文，建议始终带上 `-p enterprise-kb`，避免 Docker Compose 项目名推导失败。

如需手动初始化数据库：

```powershell
mysql -h 127.0.0.1 -u root -proot_password < backend/scripts/init_db.sql
```

`docker-compose.yml` 默认会创建：

- MySQL：`127.0.0.1:3306`
- Redis：`127.0.0.1:6379`
- 数据库：`enterprise_kb`
- 用户：`kb_user`
- 密码：`kb_password`

### 2. 配置后端环境变量

```powershell
cd backend
Copy-Item .env.example .env
```

编辑 `backend/.env`，至少配置：

```env
AI_BASE_URL=https://api.openai.com/v1
AI_API_KEY=你的模型服务Key
CHAT_MODEL=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small
```

也可以拆分 Chat 和 Embedding。当前项目支持本地轻量 Embedding，适合先把 MVP 跑通：

```env
CHAT_BASE_URL=https://api.deepseek.com
CHAT_API_KEY=你的DeepSeek Key
CHAT_MODEL=deepseek-chat

EMBEDDING_PROVIDER=local
LOCAL_EMBEDDING_DIMENSIONS=384
```

如果你有独立 Embedding 服务，也可以改成：

```env
EMBEDDING_PROVIDER=api
EMBEDDING_BASE_URL=https://你的Embedding服务/v1
EMBEDDING_API_KEY=你的Embedding Key
EMBEDDING_MODEL=你的Embedding模型名
```

### 3. 启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.db.init_db
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

健康检查：

```text
http://127.0.0.1:8000/health
```

接口文档：

```text
http://127.0.0.1:8000/docs
```

### 4. 启动前端

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

访问：

```text
http://127.0.0.1:5173
```

## 测试账号

初始化 SQL 内置演示用户：

```text
用户名：demo
密码：demo123456
```

也可以在前端注册新用户。

## 演示流程

1. 登录 `demo / demo123456`
2. 创建知识库，例如“产品手册知识库”
3. 进入知识库详情页，上传 `backend/scripts/demo_knowledge.txt`
4. 等待文档状态变成“解析成功”
5. 进入“智能问答”，选择该知识库
6. 提问：“MVP 支持哪些核心功能？”
7. 查看回答下方的引用来源和相似度分数
8. 进入“问答历史”查看保存的会话详情

## 后端测试

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

当前测试覆盖：

- 密码哈希与校验
- RAG Prompt 拼装

## 核心 API

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/users/me`
- `GET /api/v1/knowledge-bases`
- `POST /api/v1/knowledge-bases`
- `POST /api/v1/knowledge-bases/{id}/documents`
- `GET /api/v1/documents/{id}/chunks`
- `POST /api/v1/chat/sessions`
- `POST /api/v1/chat/sessions/{id}/messages`
- `GET /api/v1/chat/sessions`
- `GET /api/v1/settings/runtime`

## MVP 范围

已实现：

- JWT 登录认证和 Redis Token 黑名单式退出
- 用户级知识库隔离
- TXT 文档上传、解析、切分、Embedding、Chroma 入库
- Top 5 向量检索、引用来源、相似度分数
- 基于知识库内容的问答和历史保存
- Vue 前端完整对接后端接口

第二阶段建议：

- PDF / Word 解析
- 后台异步任务队列
- 模型供应商独立适配器
- 权限角色和团队空间
- 更完整的 API 集成测试
