# 社区养老服务管家（socialoldcare）

面向社区养老站点的业务系统（模块化单体）：老人档案、家属绑定、下单、智能派单、履约记录、评价与资金结算，并内置 AI Agent 辅助派单建议、服务准备简报与工作记录草稿。

当前版本：**v0.3.0**（后端版本号见 `apps/api/pyproject.toml`）。

## 仓库结构

```
apps/
  api/        FastAPI 后端（老人/订单/派单/结算/Agent，Python 3.12）
  admin/      管理后台（Vue 3 + Element Plus + Vite）
  h5/         家属端 H5（Vue 3 + Vite）
  miniapp/    微信小程序原生（暂不部署）
deploy/       Docker Compose 部署入口（唯一部署入口）
docs/         部署文档、UI 规范、Agent 设计文档
```

## 技术栈

- **后端**：FastAPI、SQLAlchemy 2、Alembic、PostgreSQL 16、MinIO、LangGraph（LLM 走 DeepSeek 兼容网关）
- **前端**：Vue 3、Vite 6、TypeScript；管理后台使用 Element Plus
- **工具链**：uv（Python 依赖）、pnpm（前端）、Docker Compose + Nginx（部署）

## 本地开发

### 后端（apps/api）

数据库与对象存储在远程服务器，本地需先通过 SSH 隧道访问（`~/.ssh/config` 中已配置 `oldcare`）：

```bash
ssh -N oldcare        # PG 5432 + MongoDB 27017 一并转发

cd apps/api
uv sync               # 按 uv.lock 还原 .venv
uv run uvicorn app.main:app --reload --port 8000
```

启动后：`/docs` 看接口文档，`/healthz` 健康检查。配置见 `apps/api/.env.example`（复制为 `.env` 后填写）。

### 前端

```bash
cd apps/admin && pnpm install && pnpm dev    # 管理后台
cd apps/h5    && pnpm install && pnpm dev    # 家属端 H5
```

## 测试与代码检查

```bash
cd apps/api
uv run pytest
uv run ruff check .
```

## 测试数据

基础数据在 `apps/api/sql/`（当前为 3 社区 / 10 家属 / 9 员工 / 20 老人的测试配置）。
重置测试数据（保留管理员与服务目录）：

```bash
cd apps/api
# 1) 执行 sql/reset/testdata_reset.sql（清业务与成员数据）
# 2) 重建基础数据
uv run python scripts/apply_sql.py
```

管理员账号用 `uv run python scripts/create_admin.py` 创建/重置。

## 部署

统一入口 `deploy/`，完整步骤见 [docs/部署文档.md](docs/部署文档.md)：

```bash
cd /opt/socialoldcare && git pull
cd deploy && docker compose build <服务名> && docker compose up -d
```

发版（按 tag）：见部署文档 §8.1；打 `vX.Y.Z` 标签后镜像 tag 与版本同步。

## 文档

| 文档 | 内容 |
| --- | --- |
| [docs/部署文档.md](docs/部署文档.md) | 服务器部署、变量说明、升级与排障 |
| [docs/UI设计规范.md](docs/UI设计规范.md) | 管理端 / H5 UI 规范 |
| [docs/Agent能力规划.md](docs/Agent能力规划.md) | Agent 能力路线图 |
| [docs/Agent能力设计稿.md](docs/Agent能力设计稿.md) | Agent 场景与提示词设计 |
| [docs/Agent管理端交互图.md](docs/Agent管理端交互图.md) | Agent 管理端交互 |
| [docs/Agent数据底座概要设计.md](docs/Agent数据底座概要设计.md) | Agent 数据底座设计 |
