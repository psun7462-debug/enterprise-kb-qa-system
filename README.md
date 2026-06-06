# 企业知识库智能问答系统

一个本地可运行、前后端分离的 RAG 企业知识库问答系统。系统支持用户注册登录、创建知识库、上传 TXT 文档、文本切分、Embedding 向量化、Chroma 检索、调用大模型生成答案、展示引用来源并保存问答历史。

## 技术栈

- 后端：Python、FastAPI、SQLAlchemy、MySQL、Redis、Chroma、LangChain Text Splitters、JWT
- 前端：Vue 3、TypeScript、Vite、Pinia、Vue Router、Axios、Ant Design Vue
- AI：OpenAI-compatible Chat / Embedding API，配置项放在 `backend/.env`

## 目录结构

```text
backend/      FastAPI 后端、RAG 服务、数据库模型、迁移、测试和评测脚本
frontend/     Vue 3 前端应用
docker-compose.yml
README.md
```

## 本地启动

### 1. 启动 MySQL 和 Redis

```powershell
docker compose -p enterprise-kb up -d
```

项目路径包含中文时，建议始终带上 `-p enterprise-kb`，避免 Docker Compose 项目名推导失败。

`docker-compose.yml` 默认创建：

- MySQL：`127.0.0.1:3306`
- Redis：`127.0.0.1:6379`
- 数据库：`enterprise_kb`
- 用户：`kb_user`
- 密码：`kb_password`

### 2. 配置后端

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

也可以使用本地轻量 Embedding 先跑通流程：

```env
CHAT_BASE_URL=https://api.deepseek.com
CHAT_API_KEY=你的DeepSeek Key
CHAT_MODEL=deepseek-chat
EMBEDDING_PROVIDER=local
LOCAL_EMBEDDING_DIMENSIONS=384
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

## 测试

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

前端构建：

```powershell
cd frontend
npm install
npm run build
```

## 评测脚本

- `backend/scripts/evaluate_rag.py`：基于 `rag_eval_cases.json` 进行 RAG 问答评测
- `backend/scripts/evaluate_kaoyan_tsv.py`：基于 `kaoyan_eval_cases_200.tsv` 进行 TSV 问答评测
- `backend/scripts/build_enterprise_rag_eval_200.py`：生成企业知识库评测样例

## Git 上传说明

仓库会忽略本地依赖、虚拟环境、运行数据和密钥文件，包括：

- `frontend/node_modules/`
- `backend/.venv/`
- `backend/.env`
- `backend/dev.db`
- `backend/chroma_data/`
- `backend/uploads/`
- Python 缓存和 IDE 配置

上传前建议确认：

```powershell
git status
git add .
git commit -m "Prepare project for git upload"
git push
```
