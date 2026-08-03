# 数据模型

## 存储策略

MVP 使用 SQLite，数据库文件位于本地 `data/` 目录。生产部署时应把数据库
卷挂载到持久化存储；切换到托管数据库不应改变领域模型或应用服务接口。

## 初始实体

| 实体 | 目的 | 核心字段 |
| --- | --- | --- |
| Hospital | 医院基础信息 | id、name、adapter_key、enabled |
| Department | 医院科室 | id、hospital_id、name、external_id |
| Doctor | 医生信息 | id、hospital_id、department_id、name、external_id |
| AppointmentTask | 预约或抢号任务 | id、task_type、target_date、status、created_at |
| TaskRun | 单次任务执行记录 | id、task_id、started_at、finished_at、status、message |
| Booking | 已成功预约的记录 | id、task_id、hospital_id、doctor_id、appointment_at、status |

## 关系

```text
Hospital 1─* Department 1─* Doctor
Hospital 1─* Booking
AppointmentTask 1─* TaskRun
AppointmentTask 0─1 Booking
```

## 数据保护

- 不在业务表保存明文密码、验证码或完整浏览器会话。
- Playwright storage state 存放于运行时私有目录，并由部署平台的密钥/卷机制保护。
- 日志只记录可诊断的任务信息，避免记录身份证号、手机号等敏感字段。
