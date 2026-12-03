import type { Order } from "../types";

interface Props {
  orders: Order[];
}

export default function MyOrders({ orders }: Props) {
  if (!orders.length) {
    return (
      <p className="empty" style={{ padding: 40, textAlign: "center" }}>
        Заказов пока нет
      </p>
    );
  }

  return (
    <div className="queue">
      {orders.map((o) => (
        <div key={o.id} className="q-card">
          <div>
            <b>#{o.id}</b> {o.image} {o.name} × {o.quantity}
            <div className="small">
              Статус: {o.status === "new" ? "⏳ В очереди" : `👨‍🍳 Готовит Повар №${o.cook_id}`}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}