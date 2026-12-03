import { useEffect, useState } from "react";
import { api, setToken } from "./api";
import type { CartMap, CompletedOrder, Order, Product, User } from "./types";
import Auth from "./components/Auth";
import Menu from "./components/Menu";
import Cart from "./components/Cart";
import Queue from "./components/Queue";
import Completed from "./components/Completed";
import MyOrders from "./components/MyOrders";
import "./styles.css";

type Tab = "menu" | "orders" | "queue" | "completed";

export default function App() {
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("user");
    return raw ? (JSON.parse(raw) as User) : null;
  });
  const [products, setProducts] = useState<Product[]>([]);
  const [cart, setCart] = useState<CartMap>({});
  const [tab, setTab] = useState<Tab>("menu");
  const [queue, setQueue] = useState<Order[]>([]);
  const [completed, setCompleted] = useState<CompletedOrder[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [showAuth, setShowAuth] = useState<boolean>(false);
  const [toast, setToast] = useState<string | null>(null);

  const loggedIn = user !== null;

  useEffect(() => {
    api.products().then(setProducts).catch(() => {});
  }, []);

  useEffect(() => {
    if (!loggedIn) return;
    const load = (): void => {
      api.queue().then(setQueue).catch(() => {});
      api.completed().then(setCompleted).catch(() => {});
      api.myOrders().then(setOrders).catch(() => {});
      
      api.getNotifications().then((notifs) => {
        if (notifs.length > 0) {
          setToast(notifs[0].message);
          setTimeout(() => setToast(null), 5000);
        }
      }).catch(() => {});
    };
    load();
    const t = window.setInterval(load, 2000);
    return () => window.clearInterval(t);
  }, [loggedIn]);

  const onAuth = (u: User): void => {
    setUser(u);
    localStorage.setItem("user", JSON.stringify(u));
    setShowAuth(false);
  };

  const logout = (): void => {
    localStorage.clear();
    setToken("");
    setUser(null);
  };

  const addToCart = (id: number): void => setCart((c) => ({ ...c, [id]: (c[id] ?? 0) + 1 }));
  const removeFromCart = (id: number): void => setCart((c) => {
      const n: CartMap = { ...c };
      if ((n[id] ?? 0) > 1) n[id] -= 1;
      else delete n[id];
      return n;
  });

  return (
    <div className="app">
      <header className="header">
        <div className="logo">🍔 FastFood</div>
        <nav>
          <button className={tab === "menu" ? "active" : ""} onClick={() => setTab("menu")}>Меню</button>
          <button className={tab === "orders" ? "active" : ""} onClick={() => setTab("orders")}>Мои заказы</button>
          
          {loggedIn && (
            <button className={tab === "queue" ? "active" : ""} onClick={() => setTab("queue")}>Кухня</button>
          )}
          
          <button className={tab === "completed" ? "active" : ""} onClick={() => setTab("completed")}>Выполнено</button>
        </nav>
        <div className="user">
          {user ? (
            <>
              <span>{user.username}</span>
              <button onClick={logout}>Выйти</button>
            </>
          ) : (
            <button className="btn-primary" onClick={() => setShowAuth(true)}>Войти</button>
          )}
        </div>
      </header>

      <main>
        {tab === "menu" && (
          <div className="layout">
            <Menu products={products} cart={cart} addToCart={addToCart} removeFromCart={removeFromCart} />
            <Cart products={products} cart={cart} setCart={setCart} loggedIn={loggedIn} onCheckout={() => setTab("orders")} />
          </div>
        )}
        {tab === "orders" && <MyOrders orders={orders} />}
        
        {/* Передаем только orders, кнопок больше нет */}
        {tab === "queue" && loggedIn && <Queue orders={queue} />}
        
        {tab === "completed" && <Completed rows={completed} />}
      </main>

      {toast && <div className="toast-notification">🔔 {toast}</div>}
      {showAuth && <Auth onAuth={onAuth} onClose={() => setShowAuth(false)} />}
    </div>
  );
}