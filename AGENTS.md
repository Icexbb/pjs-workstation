# Subtitle Workstation

字幕协作翻译平台 — 翻译 → 校对 → 合意 三段式工作流，逐句翻译。

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), PostgreSQL 16 |
| 前端 | Vue 3, TypeScript, Vite, Pinia, Vue Router, Naive UI, Tailwind CSS |
| 认证 | JWT (HS256), bcrypt, access(30min) + refresh(7day) |
| 部署 | Docker Compose (3 容器: db + backend + frontend/nginx) |
| 包管理 | uv (Python), yarn (Node) |

## 项目结构

```
pjs-workstation/
├── docker-compose.yml          # 生产全栈 (PostgreSQL + FastAPI + Nginx/Vue)
├── docker-compose.dev.yml      # 开发仅启动 DB
├── .env.example
├── AGENTS.md
├── init.sh / init.ps1          # 首次初始化 (uv lock + yarn install)
├── dev.sh / dev.ps1            # 一键开发启动
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic.ini + alembic/  # 数据库迁移
│   └── app/
│       ├── main.py             # FastAPI 入口, lifespan(建表+种子管理员), CORS, 路由
│       ├── config.py           # pydantic-settings, 读取 .env
│       ├── database.py         # async engine + get_db 依赖
│       ├── models.py           # 5 个 ORM 模型
│       ├── schemas.py          # Pydantic 请求/响应
│       ├── security.py         # JWT + bcrypt
│       ├── deps.py             # get_current_user / get_current_admin
│       └── api/
│           ├── auth.py         # /auth/register|login|refresh|me
│           ├── tasks.py        # /tasks/ 全部逻辑 (CRUD + 阶段 + 逐句 + 评论)
│           └── users.py        # /users/ 列表|角色管理|资料更新
├── frontend/
│   ├── package.json
│   ├── vite.config.ts          # 开发代理 /api → localhost:8100
│   ├── tailwind.config.js + postcss.config.js
│   ├── Dockerfile              # 多阶段: Node 构建 → Nginx 服务
│   ├── nginx.conf              # 反向代理 /api/ → backend:8000
│   └── src/
│       ├── main.ts             # 创建 App (Pinia + Router + NaiveUI)
│       ├── App.vue             # 根组件 + 顶栏
│       ├── styles.css          # Tailwind 指令
│       ├── router/index.ts     # 9 条路由 + auth/admin 守卫
│       ├── stores/auth.ts      # Pinia 认证状态
│       ├── api/client.ts       # Axios 实例 + JWT 自动刷新拦截器
│       ├── api/auth.ts, tasks.ts, users.ts
│       ├── types/index.ts      # TS 类型 + 中文标签映射
│       ├── components/AppHeader.vue
│       └── views/              # Login/Register/Dashboard/TaskList/TaskCreate/TaskDetail/TaskWork/Profile/Admin
```

## 开发命令

```bash
# 首次初始化
./init.sh              # Linux/Mac
./init.ps1             # Windows

# Docker 全栈部署
docker-compose up --build

# 本地开发 (Docker 仅跑 DB)
./dev.sh start         # Linux/Mac
.\dev.ps1              # Windows (默认场景)

# 前端单独构建/类型检查
cd frontend && yarn build
cd frontend && yarn typecheck   # vue-tsc --noEmit
```

## API 路由 (`/api/v1`)

### 认证 `/auth`
- `POST /register` — 注册 (username, password, **nickname**)
- `POST /login` — 登录 → `{access_token, refresh_token}`
- `POST /refresh` — 刷新 token
- `GET /me` — 当前用户信息

### 用户 `/users` (需认证)
- `GET /` — 查看所有用户 (用于指派等)
- `GET /{user_id}` — 查看用户
- `PATCH /me/profile` — 修改自己的 nickname
- `PATCH /{user_id}/roles` — 管理员修改用户角色 (is_admin/is_translator/is_proofreader)

### 任务 `/tasks` (需认证)
- `GET /` — 任务列表 (可选 `?status_filter=`)
- `POST /` — 创建任务 (title, description, **segments_text** 每行一句, enable_proofreading, enable_consensus)
- `GET /{task_id}` — 任务详情 (含 segments, stages, comments)
- `PATCH /{task_id}` — 编辑标题/描述 (创建者或管理员)
- `DELETE /{task_id}` — 删除 (创建者或管理员)

### 阶段操作
- `POST /{task_id}/stages/{stage_type}/claim` — 认领阶段 (role-gated, 顺序-gated)
- `POST /{task_id}/stages/{stage_type}/submit` — 提交阶段 (先自动保存全部未保存内容)
- `POST /{task_id}/stages/{stage_type}/assign` — 强制指派 (管理员/创建者)

### 逐句编辑 `/tasks/{task_id}/segments/{seg_id}`
- `PUT /translate` — 保存翻译 (需是译者)
- `PUT /proofread` — 保存校对 (需是校对者)
- `PUT /consensus` — 保存合意 (需是合意者)

### 逐句评论 `/tasks/{task_id}/segments/{seg_id}/comments`
- `GET /` — 查看评论
- `POST /` — 添加评论
- `DELETE /{comment_id}` — 删除评论 (作者或管理员)

### 健康检查
- `GET /health` — 无认证

## 数据模型

```
User (id, username, hashed_password, nickname, is_admin, is_translator, is_proofreader, is_active)
  ├── 1:N ─ Task (creator)
  ├── 1:N ─ TaskStage (assignee, optional)
  └── 1:N ─ SegmentComment

Task (id, title, description, status[enum], task_type, enable_proofreading, enable_consensus, creator_id)
  ├── 1:N ─ TaskStage (stage_type[enum], status[enum], assignee_id, sort_order)
  └── 1:N ─ TaskSegment (source_text, translated_text, proofread_text, consensus_text, sort_order)
        └── 1:N ─ SegmentComment (content, user_id)

枚举: StageType=translation|proofreading|consensus
      StageStatus=pending|in_progress|completed|skipped
      TaskStatus=pending|translating|proofreading|consensus|completed
```

**文本内容存储在 TaskSegment 的四个字段中**，TaskStage 仅追踪阶段状态和负责人。

## 默认管理员

启动时自动创建: `admin` / `admin`，拥有全部角色。

## 关键架构约定

- **后端**: 使用 `async def` 路由 + `Depends(get_db)` 注入数据库会话。`expire_on_commit=False`。关联字段 `lazy="selectin"`。
- **前端**: Composition API (`<script setup lang="ts">`)，Naive UI 组件，Tailwind 辅助样式。Axios 拦截器处理 JWT 自动刷新。
- **Docker**: `frontend` 的 nginx 使用 `resolver 127.0.0.11` + 变量 `proxy_pass` 实现运行时 DNS 解析。
- **迁移**: 初始表通过 `Base.metadata.create_all` 创建，后续用 Alembic 迁移（使用 `IF NOT EXISTS` 保证幂等）。
