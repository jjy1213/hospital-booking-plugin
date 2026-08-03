# API 设计

## 约定

- 后端根路径：`/api/v1`
- 数据格式：JSON
- 前端通过 OpenAPI 文档生成或校验客户端类型。
- 所有异步自动化操作先创建任务，避免 HTTP 请求长时间阻塞。

## 初始接口

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/v1/health` | 服务健康检查 |
| GET | `/api/v1/hospitals` | 查询医院 |
| GET | `/api/v1/hospitals/{hospital_id}/departments` | 查询科室 |
| GET | `/api/v1/departments/{department_id}/doctors` | 查询医生 |
| GET | `/api/v1/doctors/{doctor_id}/slots` | 查询号源 |
| POST | `/api/v1/tasks` | 创建预约/抢号任务 |
| GET | `/api/v1/tasks` | 查询任务 |
| GET | `/api/v1/tasks/{task_id}` | 查询任务详情和执行记录 |
| POST | `/api/v1/tasks/{task_id}/cancel` | 取消任务 |
| GET | `/api/v1/bookings` | 查询预约记录 |

## 任务状态

任务创建后状态为 `pending`，后台调度器会异步执行。成功后变为 `completed` 并创建
一条预约记录；普通 `appointment` 任务在没有号源时变为 `failed`；`snatch` 任务在
没有号源时保持 `pending`，以便下一个轮询周期继续查询。只有 `pending` 任务可以取消。

## MCP 映射

MCP 工具调用 Application 层，不调用 HTTP 路由。初始工具将与网页 API 保持
等价能力：查询医院、查询号源、创建任务、查询任务和查询预约记录。
