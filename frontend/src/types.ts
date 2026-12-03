export interface Product {
  id: number;
  name: string;
  description: string;
  price: number;
  image: string;
  category: string;
  prep_time: number;
}

export interface User {
  token: string;
  username: string;
  role: string;
}

export interface Order {
  id: number;
  user_id: number;
  product_id: number;
  quantity: number;
  status: "new" | "preparing";
  priority: number;
  created_at: string;
  started_at: string | null;
  estimated_ready_at: string | null;
  name: string;
  image: string;
  prep_time: number;
  username?: string;
  remaining_seconds?: number;
  overdue?: boolean;
  cook_id?: number;
}

export interface CompletedOrder {
  id: number;
  original_order_id: number;
  user_id: number;
  product_id: number;
  quantity: number;
  priority: number;
  created_at: string;
  started_at: string | null;
  completed_at: string;
  estimated_ready_at: string | null;
  was_late: number;
  delay_seconds: number;
  name: string;
  username: string;
}

export interface Notification {
  id: number;
  message: string;
}

export type CartMap = Record<number, number>;