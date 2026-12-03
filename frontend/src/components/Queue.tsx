import type { Order } from "../types";

interface Props {
  orders: Order[];
}

export default function Queue({ orders }: Props) {
  if (!orders.length) {
    return <p className="empty" style={{ padding: 40, textAlign: "center" }}>Очередь пуста</p>;
  }

  return (
    <div className="queue">
      {orders.map((o) => {
        const overdue: boolean = !!o.overdue;
        const remaining: number = Math.round(o.remaining_seconds ?? 0);
        const isCooking = o.status === "preparing";

        return (
          <div
            key={o.id}
            className={["q-card", isCooking ? "cooking" : "", overdue ? "overdue" : ""].filter(Boolean).join(" ")}
          >
            <div>
              <b>#{o.id}</b> {o.image} {o.name} × {o.quantity} — <i>{o.username}</i>
              <div className="small">
                Приоритет: {o.priority} •{" "}
                {isCooking ? (
                  <span style={{ color: "#DA291C", fontWeight: "bold" }}>
                    👨‍🍳 Повар №{o.cook_id} готовит
                  </span>
                ) : (
                  "⏳ Ожидает свободного повара"
                )}
              </div>
            </div>
            <div className="q-actions">
              {isCooking && (
                <span className={overdue ? "time-bad" : "time-good"} style={{ fontSize: "16px" }}>
                  {overdue ? `Опоздание ${Math.abs(remaining)}с` : `Готово через ${remaining}с`}
                </span>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}