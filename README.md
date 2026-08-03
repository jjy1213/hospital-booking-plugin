# Hospital Booking Plugin

## 项目介绍

一个供个人使用的医院挂号插件。

支持：

- 查询医院
- 查询医生
- 查询号源
- 自动预约
- 自动抢号

## 技术栈

Python
FastAPI
SQLite
Playwright
APScheduler

## 本地运行

后端终端：

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cd backend
uvicorn src.main:app --reload
```

前端终端：

```bash
cd frontend
npm install
npm run dev
```

打开 `http://127.0.0.1:5173` 使用页面；后端 OpenAPI 文档位于
`http://127.0.0.1:8000/docs`。首次启动会创建本地 SQLite 数据库并写入不含真实信息的
示例医院、科室、医生和号源，方便验证完整流程。

运行测试：

```bash
cd backend
pytest
```

## 项目状态

MVP v0.1：已提供本地查询目录、号源查询、自动预约/抢号任务创建、查看、取消及预约记录 API。
本地演示适配器与 APScheduler 会轮询执行待处理任务，并将成功结果写入预约记录。
真实医院接入仍待通过独立适配器实现。
