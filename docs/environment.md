# 开发与部署环境

## 开发环境

- Python 3.13
- uv
- Node.js LTS（前端）
- Docker Desktop（后续用于容器构建和本地验证）
- GitHub Codespaces（可选的云端开发环境）

## 本地配置

从 `.env.example` 创建 `.env`，填写本地运行所需配置。`.env`、`data/` 中的
数据库和浏览器会话文件、以及 `logs/` 均不得提交到 Git。

## Codespaces

Codespaces 只用于开发与测试。项目在 `.devcontainer/devcontainer.json` 定义 Python、uv、
Node.js 和 Playwright 浏览器依赖；密钥通过 Codespaces Secrets 提供，不写入仓库。

## 生产部署

后端以 Docker 容器部署到支持长期运行和持久化卷的托管平台。前端构建为静态文件，
由静态托管或后端反向代理提供。生产环境需要分别配置：

- 应用配置与密钥
- SQLite 持久化卷（或后续托管数据库）
- 浏览器状态的受保护持久化存储
- 日志收集与服务健康检查
