import type { CompletedOrder } from "../types";

interface Props {
  rows: CompletedOrder[];
}

export default function Completed({ rows }: Props) {
  return (
    <table className="completed-table">
      <thead>
        <tr>
          <th>#</th>
          <th>Товар</th>
          <th>Кол-во</th>
          <th>Клиент</th>
          <th>Приоритет</th>
          <th>Готов</th>
          <th>Опоздание</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.id} className={r.was_late ? "late" : ""}>
            <td>{r.original_order_id}</td>
            <td>{r.name}</td>
            <td>{r.quantity}</td>
            <td>{r.username}</td>
            <td>{r.priority}</td>
            <td>{new Date(r.completed_at).toLocaleTimeString()}</td>
            <td>{r.was_late ? `+${r.delay_seconds}с` : "—"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}