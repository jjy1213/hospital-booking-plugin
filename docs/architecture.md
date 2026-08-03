# 系统架构

## 架构目标

项目采用前后端分离的 Monorepo。网页端和 ChatGPT 均通过明确的后端边界
访问挂号能力；浏览器自动化与医院差异不会泄漏到调用方。

```text
Web Browser ─┐
             ├─> FastAPI Backend ─> Booking Service ─> Hospital Adapter
ChatGPT ─> MCP ┘        │                                     │
                         ├─> APScheduler                      └─> Hospital Website/API
                         └─> SQLite
```

## 目标仓库结构

```text
hospital-booking-plugin/
├── frontend/             # React + TypeScript + Vite 网页端
├── backend/              # FastAPI 服务
│   ├── src/
│   └── tests/
├── .devcontainer/        # GitHub Codespaces 开发环境
├── docs/                 # 项目设计文档
├── infra/                # Docker 与部署配置
├── scripts/
├── config/
├── data/                 # 本地运行时数据，不提交
└── logs/                 # 本地运行日志，不提交
```

## 后端分层

- API/MCP 层：请求校验、响应序列化和入口协议。
- Application 层：查询、创建任务、取消任务等用例编排。
- Domain 层：预约任务、号源与预约记录的业务规则。
- Infrastructure 层：SQLite、APScheduler、Playwright 与医院适配器。

## 集成边界

`HospitalAdapter` 是访问医院网站/API 的唯一入口。每个医院独立实现适配器，
不得让 FastAPI 路由、MCP 工具或前端直接依赖网站页面结构。

当前 `demo` 适配器只操作本地示例号源，用于端到端开发和测试。调度器只调用
Application 层的任务执行服务；接入真实医院时，应新增对应的 `HospitalAdapter`
实现，而不是在路由或调度器中加入页面自动化逻辑。

## 部署边界

- GitHub Codespaces：开发、调试与测试环境。
- Docker：可复现的后端运行镜像及最终云端部署单元。
- 生产运行时：需要持续运行的托管服务，不能依赖会自动休眠的 Codespaces。
