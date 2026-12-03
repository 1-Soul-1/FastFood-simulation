import type { CompletedOrder, Order, Product, Notification } from "./types";

const API = "/api";
let token: string = localStorage.getItem("token") ?? "";

export const setToken = (t: string): void => {
  token = t;
  if (t) localStorage.setItem("token", t);
  else localStorage.removeItem("token");
};

interface LoginResponse { token: string; username: string; role: string; }
interface OkResponse { ok: boolean; was_late?: boolean; delay_seconds?: number; }

async function req<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(opts.headers as Record<string, string> | undefined),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(API + path, { ...opts, headers });
  
  if (!res.ok && res.status === 502) {
    const msg = "Бэкенд недоступен (502). Запущен ли python server.py?";
    console.error("❌ ОШИБКА API:", msg);
    throw new Error(msg);
  }

  const data = await res.json().catch(() => ({}));
  
  if (!res.ok) {
    const msg = (data as { error?: string }).error ?? `Ошибка сервера: ${res.status}`;
    
    // ЯВНЫЙ ВЫВОД В КОНСОЛЬ
    console.error("❌ ОШИБКА АВТОРИЗАЦИИ:", msg);
    
    throw new Error(msg);
  }
  return data as T;
}

export interface CartItem { product_id: number; quantity: number; }

export const api = {
  register: (username: string, password: string): Promise<OkResponse> =>
    req<OkResponse>("/register", { method: "POST", body: JSON.stringify({ username, password }) }),

  login: (username: string, password: string): Promise<LoginResponse> =>
    req<LoginResponse>("/login", { method: "POST", body: JSON.stringify({ username, password }) }),

  products: (): Promise<Product[]> => req<Product[]>("/products"),
  createOrder: (items: CartItem[]): Promise<OkResponse> => req<OkResponse>("/orders", { method: "POST", body: JSON.stringify({ items }) }),
  myOrders: (): Promise<Order[]> => req<Order[]>("/orders"),
  queue: (): Promise<Order[]> => req<Order[]>("/queue"),
  start: (id: number): Promise<OkResponse> => req<OkResponse>(`/orders/${id}/start`, { method: "POST" }),
  complete: (id: number): Promise<OkResponse> => req<OkResponse>(`/orders/${id}/complete`, { method: "POST" }),
  completed: (): Promise<CompletedOrder[]> => req<CompletedOrder[]>("/completed"),
  getNotifications: (): Promise<Notification[]> => req<Notification[]>("/notifications"),
};