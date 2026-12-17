/** Tâches et projets (Partie 8.3) : suivi persistant des travaux en cours. */

import { useCallback, useEffect, useState } from "react";
import { createTask, deleteTask, listTasks, updateTask, type Task } from "../api/client";

const STATUS_LABEL: Record<Task["status"], string> = {
  open: "À faire",
  in_progress: "En cours",
  blocked: "Bloqué",
  done: "Terminé",
  cancelled: "Annulé",
};

const STATUSES = Object.keys(STATUS_LABEL) as Task["status"][];

export function ProjectsPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [filter, setFilter] = useState<string>("");
  const [title, setTitle] = useState("");
  const [due, setDue] = useState("");
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const result = await listTasks(filter || undefined);
      setTasks(result.tasks);
    } catch (exc) {
      setError(String(exc));
    }
  }, [filter]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const add = async () => {
    if (!title.trim()) return;
    try {
      await createTask(title.trim(), due || undefined);
      setTitle("");
      setDue("");
      await refresh();
    } catch (exc) {
      setError(String(exc));
    }
  };

  const setStatus = async (id: string, status: string) => {
    try {
      await updateTask(id, { status });
      await refresh();
    } catch (exc) {
      setError(String(exc));
    }
  };

  return (
    <div className="page">
      <div className="panel">
        <h2>Tâches et projets</h2>
        <div className="row-gap">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && void add()}
            placeholder="Nouvelle tâche ou projet…"
            style={{ flex: 1 }}
          />
          <input type="date" value={due} onChange={(e) => setDue(e.target.value)} />
          <button type="button" className="btn primary" onClick={() => void add()}>
            Ajouter
          </button>
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="">Tous les statuts</option>
            {STATUSES.map((status) => (
              <option key={status} value={status}>
                {STATUS_LABEL[status]}
              </option>
            ))}
          </select>
        </div>
        {error && <p className="chat-error">{error}</p>}
        <ul className="conv-list">
          {tasks.map((task) => (
            <li key={task.id}>
              <div className="conv-row">
                <strong>{task.title}</strong>
                <span className="muted">{task.due_at ? `échéance ${task.due_at}` : ""}</span>
                <select value={task.status} onChange={(e) => void setStatus(task.id, e.target.value)}>
                  {STATUSES.map((status) => (
                    <option key={status} value={status}>
                      {STATUS_LABEL[status]}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="btn danger"
                  onClick={async () => {
                    await deleteTask(task.id);
                    await refresh();
                  }}
                >
                  Supprimer
                </button>
              </div>
            </li>
          ))}
          {tasks.length === 0 && <p className="muted">Aucune tâche. GAYB les retient d'une session à l'autre.</p>}
        </ul>
      </div>
    </div>
  );
}
