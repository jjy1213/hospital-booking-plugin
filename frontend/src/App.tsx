import { FormEvent, useEffect, useState } from "react";
import { api, Booking, Department, Doctor, Hospital, Slot, Task } from "./api";

const today = new Date().toISOString().slice(0, 10);
const dateTime = (value: string) => new Intl.DateTimeFormat("zh-CN", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));

export default function App() {
  const [hospitals, setHospitals] = useState<Hospital[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [hospitalId, setHospitalId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [doctorId, setDoctorId] = useState("");
  const [targetDate, setTargetDate] = useState(today);
  const [taskType, setTaskType] = useState<"appointment" | "snatch">("appointment");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const refreshActivity = async () => {
    const [nextTasks, nextBookings] = await Promise.all([api.tasks(), api.bookings()]);
    setTasks(nextTasks);
    setBookings(nextBookings);
  };

  useEffect(() => {
    api.hospitals().then((items) => {
      setHospitals(items);
      setHospitalId(items[0]?.id ?? "");
    }).catch((reason: Error) => setError(reason.message));
    refreshActivity().catch((reason: Error) => setError(reason.message));
  }, []);

  useEffect(() => {
    if (!hospitalId) return;
    api.departments(hospitalId).then((items) => {
      setDepartments(items);
      setDepartmentId(items[0]?.id ?? "");
      setDoctors([]);
      setDoctorId("");
      setSlots([]);
    }).catch((reason: Error) => setError(reason.message));
  }, [hospitalId]);

  useEffect(() => {
    if (!departmentId) return;
    api.doctors(departmentId).then((items) => {
      setDoctors(items);
      setDoctorId(items[0]?.id ?? "");
      setSlots([]);
    }).catch((reason: Error) => setError(reason.message));
  }, [departmentId]);

  useEffect(() => {
    if (!doctorId) return;
    api.slots(doctorId).then(setSlots).catch((reason: Error) => setError(reason.message));
  }, [doctorId]);

  async function createTask(event: FormEvent) {
    event.preventDefault();
    if (!hospitalId) return;
    setError("");
    try {
      const task = await api.createTask({
        task_type: taskType, hospital_id: hospitalId, target_date: targetDate,
        department_id: departmentId || null, doctor_id: doctorId || null,
      });
      setNotice(`任务已创建：${taskType === "snatch" ? "自动抢号" : "自动预约"}`);
      await refreshActivity();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "创建任务失败");
    }
  }

  async function cancelTask(taskId: string) {
    setError("");
    try {
      await api.cancelTask(taskId);
      setNotice("任务已取消");
      await refreshActivity();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "取消任务失败");
    }
  }

  return <main className="page">
    <header className="hero">
      <p className="eyebrow">个人挂号助手</p>
      <h1>找到合适的号源，再交给任务持续跟进。</h1>
      <p>本地演示环境；不会保存任何真实凭据或健康信息。</p>
    </header>
    {error && <p className="message error">{error}</p>}
    {notice && <p className="message notice">{notice}</p>}

    <section className="card">
      <div className="section-heading"><div><p className="eyebrow">01 · 查询与创建</p><h2>预约条件</h2></div><button className="secondary" onClick={() => refreshActivity().catch((reason: Error) => setError(reason.message))}>刷新记录</button></div>
      <form className="form-grid" onSubmit={createTask}>
        <label>医院<select value={hospitalId} onChange={(event) => setHospitalId(event.target.value)}>{hospitals.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        <label>科室<select value={departmentId} onChange={(event) => setDepartmentId(event.target.value)}>{departments.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        <label>医生<select value={doctorId} onChange={(event) => setDoctorId(event.target.value)}>{doctors.map((item) => <option key={item.id} value={item.id}>{item.name}{item.title ? ` · ${item.title}` : ""}</option>)}</select></label>
        <label>目标日期<input type="date" min={today} value={targetDate} onChange={(event) => setTargetDate(event.target.value)} required /></label>
        <fieldset><legend>任务类型</legend><label><input type="radio" checked={taskType === "appointment"} onChange={() => setTaskType("appointment")} /> 自动预约</label><label><input type="radio" checked={taskType === "snatch"} onChange={() => setTaskType("snatch")} /> 自动抢号</label></fieldset>
        <button className="primary" type="submit">创建任务</button>
      </form>
      <div className="slots"><h3>所选医生号源</h3>{slots.length ? <ul>{slots.map((slot) => <li key={slot.id}><time>{dateTime(slot.start_at)}</time><span className={`badge ${slot.status}`}>{slot.status === "available" ? "可预约" : "已占用"}</span></li>)}</ul> : <p>尚无可展示的号源。</p>}</div>
    </section>

    <section className="card"><div className="section-heading"><div><p className="eyebrow">02 · 自动化任务</p><h2>执行状态与日志</h2></div></div>{tasks.length ? <div className="task-list">{tasks.map((task) => <TaskRow key={task.id} task={task} onCancel={cancelTask} />)}</div> : <p>尚未创建任务。</p>}</section>
    <section className="card"><div className="section-heading"><div><p className="eyebrow">03 · 结果</p><h2>预约记录</h2></div></div>{bookings.length ? <ul className="booking-list">{bookings.map((booking) => <li key={booking.id}><span>{dateTime(booking.appointment_at)}</span><span className="badge completed">{booking.status === "confirmed" ? "已确认" : booking.status}</span></li>)}</ul> : <p>暂无成功预约记录。</p>}</section>
  </main>;
}

function TaskRow({ task, onCancel }: { task: Task; onCancel: (id: string) => void }) {
  const [expanded, setExpanded] = useState(false);
  const [detail, setDetail] = useState<Task | null>(null);
  async function toggleDetail() {
    if (!expanded) setDetail(await api.task(task.id));
    setExpanded(!expanded);
  }
  return <article className="task"><div><strong>{task.task_type === "snatch" ? "自动抢号" : "自动预约"}</strong><span>目标日期：{task.target_date}</span></div><div className="task-actions"><span className={`badge ${task.status}`}>{task.status}</span><button className="link" onClick={() => void toggleDetail()}>日志</button>{task.status === "pending" && <button className="link danger" onClick={() => void onCancel(task.id)}>取消</button>}</div>{expanded && <ul className="logs">{detail?.runs?.map((run) => <li key={run.id}><span className={`badge ${run.status}`}>{run.status}</span>{run.message}</li>) ?? <li>加载中…</li>}</ul>}</article>;
}
