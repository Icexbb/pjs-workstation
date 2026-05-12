# Subtitle Workstation

字幕协作翻译平台 — 支持 **翻译 → 校对 → 合意 → 时轴 → 轴校 → 发布** 多阶段流水线，逐句协作翻译。

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), PostgreSQL 16 |
| 前端 | Vue 3, TypeScript, Vite, Pinia, Vue Router, Naive UI, Tailwind CSS |
| 认证 | JWT (HS256), bcrypt, access token (30min) + refresh token (7day) |
| 实时通知 | WebSocket (任务删除 / 评论新增推送) |
| 文件交换 | 阶段附件上传 (发布阶段) |
| 部署 | Docker Compose (3 容器: db + backend + frontend/nginx) |
| 包管理 | uv (Python), yarn (Node) |

## 功能特性

- **多阶段工作流**：翻译 → 校对 → 合意 → 时轴 → 轴校 → 发布，按序推进
- **逐句编辑**：每段文本独立存储源文、译文、校对稿、合意稿
- **精细角色**：翻译员 / 校对员 / 合意者 / 时轴员 / 轴校员 / 发布员 + 管理员
- **阶段认领**：角色门控 + 顺序门控，前一阶段完成后下一阶段方可认领
- **强制指派**：管理员/创建者可强制指定阶段负责人
- **逐句评论**：支持在任意句子下进行讨论
- **实时推送**：WebSocket 通知任务删除与评论更新
- **Aegisub 脚本支持**：任务类型支持通用文本与脚本（对话/横幅/标记，含角色名）
- **软删除**：任务支持软删除，保留数据可恢复

## 快速开始

### 环境要求

- Docker & Docker Compose（全栈部署）
- Python 3.12 + uv（本地开发）
- Node.js 18+ + yarn（本地开发）

### 1) 准备环境变量

```bash
cp .env.example .env
# 按需修改 SECRET_KEY 等配置
```

### 2) 首次初始化

```bash
./init.sh          # Linux / macOS
.\init.ps1         # Windows
```

### 3) 启动项目

**Docker 全栈部署**（生产模式）：

```bash
docker-compose up --build
```

| 服务 | 地址 |
|---|---|
| 前端 (Nginx) | http://localhost:3000 |
| 后端 (FastAPI) | http://localhost:8000 |
| 数据库 (PostgreSQL) | localhost:5432 |

**本地开发**（Docker 仅运行数据库）：

```bash
./dev.sh start     # Linux / macOS
.\dev.ps1          # Windows
```

| 服务 | 地址 |
|---|---|
| 前端 (Vite HMR) | http://localhost:5273 |
| 后端 (Uvicorn) | http://localhost:8100 |

```bash
./dev.sh stop      # 停止所有开发服务
```

### 4) 默认账号

系统启动时自动创建以下管理员账号，密码均为 `admin`：

| 用户名 | 角色 | 说明 |
|---|---|---|
| `admin` | 全部角色 | 超级管理员 |
| `trans_admin` | 翻译员 + 管理员 | 翻译管理员 |
| `proof_admin` | 翻译员 + 校对员 + 管理员 | 校对管理员 |
| `pub_admin` | 发布员 + 管理员 | 发布管理员 |
| `timing_admin` | 时轴员 + 管理员 | 时轴管理员 |
| `timing_proof_admin` | 时轴员 + 轴校员 + 管理员 | 轴校管理员 |

## 项目结构

```
pjs-workstation/
├── docker-compose.yml             # 生产全栈部署
├── docker-compose.dev.yml         # 开发仅启动 DB
├── .env.example
├── init.sh / init.ps1             # 首次初始化
├── dev.sh / dev.ps1               # 一键开发启停
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic.ini + alembic/     # 数据库迁移
│   └── app/
│       ├── main.py                # FastAPI 入口, lifespan(建表+种子), CORS, 路由
│       ├── config.py              # pydantic-settings, 读取 .env
│       ├── database.py            # async engine + get_db 依赖
│       ├── models.py              # 6 个 ORM 模型
│       ├── schemas.py             # Pydantic 请求/响应
│       ├── security.py            # JWT + bcrypt
│       ├── deps.py                # get_current_user / get_current_admin
│       ├── ws.py                  # WebSocket (任务房间 + 实时推送)
│       └── api/
│           ├── auth.py            # /auth/ register|login|refresh|me
│           ├── tasks.py           # /tasks/ 全部逻辑 (CRUD + 阶段 + 逐句 + 评论)
│           └── users.py           # /users/ 列表|角色管理|资料更新
├── frontend/
│   ├── package.json
│   ├── vite.config.ts             # 开发代理 /api → localhost:8100, 端口 5273
│   ├── tailwind.config.js + postcss.config.js
│   ├── Dockerfile                 # 多阶段: Node 构建 → Nginx 服务
│   ├── nginx.conf                 # 反向代理 /api/ → backend:8000
│   └── src/
│       ├── main.ts                # 创建 App (Pinia + Router + NaiveUI)
│       ├── App.vue                # 根组件 + 顶栏
│       ├── styles.css             # Tailwind 指令
│       ├── router/index.ts        # 路由 + auth/admin 守卫
│       ├── stores/auth.ts         # Pinia 认证状态
│       ├── api/client.ts          # Axios 实例 + JWT 自动刷新拦截器
│       ├── api/auth.ts, tasks.ts, users.ts
│       ├── types/index.ts         # TS 类型 + 中文标签映射
│       ├── components/AppHeader.vue
│       └── views/                 # Login/Register/Dashboard/TaskList/TaskCreate/
│                                  #   TaskDetail/TaskWork/Profile/Admin
```

## API 路由 (`/api/v1`)

### 认证 `/auth`
| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/register` | 注册 (username, password, nickname) |
| POST | `/login` | 登录 → `{access_token, refresh_token}` |
| POST | `/refresh` | 刷新 token |
| GET | `/me` | 当前用户信息 |

### 用户 `/users` (需认证)
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 查看所有用户 |
| GET | `/{user_id}` | 查看指定用户 |
| PATCH | `/me/profile` | 修改自己的 nickame |
| PATCH | `/{user_id}/roles` | 管理员修改用户角色 |

### 任务 `/tasks` (需认证)
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 任务列表 (可选 `?status_filter=`) |
| POST | `/` | 创建任务 (title, description, segments_text, enable_*) |
| GET | `/{task_id}` | 任务详情 (含 segments, stages, comments) |
| PATCH | `/{task_id}` | 编辑标题/描述 (创建者或管理员) |
| DELETE | `/{task_id}` | 软删除 (创建者或管理员) |

### 阶段操作
| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/{task_id}/stages/{stage_type}/claim` | 认领阶段 (角色门控 + 顺序门控) |
| POST | `/{task_id}/stages/{stage_type}/submit` | 提交阶段 (自动保存全部未保存内容) |
| POST | `/{task_id}/stages/{stage_type}/assign` | 强制指派负责人 (管理员/创建者) |

阶段类型: `translation` / `proofreading` / `consensus` / `timing` / `timing_proofreading` / `publishing`

### 逐句编辑 `/tasks/{task_id}/segments/{seg_id}`
| 方法 | 路径 | 说明 |
|---|---|---|
| PUT | `/translate` | 保存翻译 (需是译者) |
| PUT | `/proofread` | 保存校对 (需是校对者) |
| PUT | `/consensus` | 保存合意 (需是合意者) |

### 逐句评论 `/tasks/{task_id}/segments/{seg_id}/comments`
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 查看评论 |
| POST | `/` | 添加评论 |
| DELETE | `/{comment_id}` | 删除评论 (作者或管理员) |

### WebSocket 推送 `/ws/v1/tasks/{task_id}`
连接需带 `?token=<access_token>`。任务房间内广播：
- `task_deleted` — 任务被删除时通知
- `comment_added` — 新评论时通知

### 健康检查
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 无认证 |

## 数据模型

```
User (id, username, nickname, email, password_hash,
      is_admin, is_translator, is_proofreader,
      is_timeliner, is_timeline_proofreader, is_publisher, is_active)
  ├── 1:N ─ Task (creator)
  ├── 1:N ─ TaskStage (assignee)
  ├── 1:N ─ SegmentComment
  └── 1:N ─ StageFile (uploaded_by)

Task (id, title, description, task_type[generic|script], status,
      enable_proofreading, enable_consensus,
      enable_timing, enable_timing_proofreading, enable_publishing,
      is_deleted, deleted_at, creator_id)
  ├── 1:N ─ TaskStage (stage_type, status, assignee_id, sort_order)
  ├── 1:N ─ TaskSegment (segment_index, event_type[dialog|banner|marker],
  │                       character_original, character_translated, close_window,
  │                       source_text, translated_text, proofread_text, consensus_text)
  │     └── 1:N ─ SegmentComment (content, user_id)
  └── 1:N ─ TaskStage ─ 1:N ─ StageFile (filename, file_path, uploaded_by)

枚举:
  TaskType     = generic | script
  StageType    = translation | proofreading | consensus | timing | timing_proofreading | publishing
  StageStatus  = pending | in_progress | completed | skipped
  TaskStatus   = pending | translating | proofreading | consensus | timing | timing_proofreading | completed
  EventType    = dialog | banner | marker
```

**文本存储**：TaskSegment 的 `source_text` / `translated_text` / `proofread_text` / `consensus_text` 四个字段分别存储各阶段产物。TaskStage 仅追踪阶段状态和负责人。

## 架构约定

- **后端**：`async def` 路由 + `Depends(get_db)` 注入会话。`expire_on_commit=False`。关联字段 `lazy="selectin"`。软删除任务通过 `is_deleted` 标记过滤。
- **前端**：Composition API (`<script setup lang="ts">`)，Naive UI 组件，Tailwind 辅助样式。Axios 拦截器处理 JWT 自动刷新。
- **Docker**：frontend 的 nginx 使用 `resolver 127.0.0.11` + 变量 `proxy_pass` 实现运行时 DNS 解析。
- **迁移**：初始表通过 `Base.metadata.create_all` 创建，后续用 Alembic 迁移（`IF NOT EXISTS` 保证幂等）。
- **WebSocket**：任务房间模式，按 `task_id` 分组连接。广播任务删除和评论新增事件。
