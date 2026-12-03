import { useState } from "react";
import { api } from "../api";
import type { CartMap, Product } from "../types";

interface Props {
  products: Product[];
  cart: CartMap;
  setCart: React.Dispatch<React.SetStateAction<CartMap>>;
  loggedIn: boolean;
  onCheckout?: () => void;
}

export default function Cart({ products, cart, setCart, loggedIn, onCheckout }: Props) {
  const [msg, setMsg] = useState<string>("");

  const items: Product[] = products.filter((p) => (cart[p.id] ?? 0) > 0);
  const total: number = items.reduce((s, p) => s + p.price * (cart[p.id] ?? 0), 0);

  const submit = async (): Promise<void> => {
    if (!loggedIn) {
      setMsg("Войдите, чтобы заказать");
      return;
    }
    try {
      await api.createOrder(
        items.map((p) => ({ product_id: p.id, quantity: cart[p.id] ?? 0 }))
      );
      setCart({});
      setMsg("Заказ принят!");
      onCheckout?.();
    } catch (e) {
      setMsg((e as Error).message);
    }
  };

  return (
    <aside className="cart">
      <h3>Корзина</h3>
      {!items.length && <p className="empty">Пусто</p>}
      {items.map((p) => (
        <div key={p.id} className="cart-row">
          <span>
            {p.image} {p.name} × {cart[p.id]}
          </span>
          <b>{p.price * (cart[p.id] ?? 0)} ₽</b>
        </div>
      ))}
      <div className="total">
        Итого: <b>{total} ₽</b>
      </div>
      <button className="btn-primary" onClick={submit} disabled={!items.length}>
        {loggedIn ? "Оформить заказ" : "Войдите для заказа"}
      </button>
      {msg && <div className="msg">{msg}</div>}
    </aside>
  );
}