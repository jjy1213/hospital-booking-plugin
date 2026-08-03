const baseUrl = import.meta.env.VITE_API_BASE_URL ?? "";

export type Hospital = { id: string; name: string; adapter_key: string; enabled: boolean };
export type Department = { id: string; hospital_id: string; name: string };
export type Doctor = { id: string; hospital_id: string; department_id: string; name: string; title: string | null };
export type Slot = { id: string; doctor_id: string; start_at: string; status: string };
export type TaskRun = { id: string; started_at: string; finished_at: string | null; status: string; message: string };
export type Task = { id: string; task_type: "appointment" | "snatch"; hospital_id: string; department_id: string | null; doctor_id: string | null; target_date: string; status: string; created_at: string; runs?: TaskRun[] };
export type Booking = { id: string; task_id: string | null; hospital_id: string; doctor_id: string; appointment_at: string; status: string };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${baseUrl}/api/v1${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `请求失败（${response.status}）`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  hospitals: () => request<Hospital[]>("/hospitals"),
  departments: (hospitalId: string) => request<Department[]>(`/hospitals/${hospitalId}/departments`),
  doctors: (departmentId: string) => request<Doctor[]>(`/departments/${departmentId}/doctors`),
  slots: (doctorId: string) => request<Slot[]>(`/doctors/${doctorId}/slots`),
  tasks: () => request<Task[]>("/tasks"),
  task: (taskId: string) => request<Task>(`/tasks/${taskId}`),
  bookings: () => request<Booking[]>("/bookings"),
  createTask: (body: Omit<Task, "id" | "status" | "created_at">) => request<Task>("/tasks", { method: "POST", body: JSON.stringify(body) }),
  cancelTask: (taskId: string) => request<Task>(`/tasks/${taskId}/cancel`, { method: "POST" }),
};
