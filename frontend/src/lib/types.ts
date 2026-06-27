export type Location = "JO" | "SA";

export interface Product {
  id: number;
  title: string;
  description: string;
  price: number;
  location: Location;
  created_at: string;
}

export interface ProductPage {
  items: Product[];
  page: number;
  page_size: number;
  total: number;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export type Currency = "JOD" | "SAR";

export type PaymentMethod =
  | "visa"
  | "mastercard"
  | "apple_pay"
  | "paypal"
  | "mada"
  | "stc_pay"
  | "efawateercom"
  | "cliq"
  | "zain_cash";

export type PaymentStatus =
  | "pending"
  | "requires_action"
  | "authorized"
  | "captured"
  | "failed"
  | "refunded"
  | "cancelled";

export interface PaymentMethodsResponse {
  location: Location;
  currency: Currency;
  methods: PaymentMethod[];
}

export interface Payment {
  payment_id: number;
  product_id: number;
  amount: number;
  currency: Currency;
  method: PaymentMethod;
  status: PaymentStatus;
  provider: string;
  provider_ref: string | null;
  next_action_url: string | null;
  failure_reason: string | null;
  order_id: number | null;
  created_at: string;
}

export interface PaymentPage {
  items: Payment[];
  page: number;
  page_size: number;
  total: number;
}

export interface PaymentEvent {
  event_type: string;
  from_status: string | null;
  to_status: string | null;
  detail: string | null;
  created_at: string;
}

export interface ProfileStats {
  total_payments: number;
  by_status: Record<string, number>;
  captured_total: Record<string, number>;
}

export interface Profile {
  id: number;
  username: string;
  role: string;
  created_at: string;
  stats: ProfileStats;
}

export interface AdminRecentPayment {
  payment_id: number;
  username: string;
  method: PaymentMethod;
  amount: number;
  currency: Currency;
  status: PaymentStatus;
  created_at: string;
}

export interface AdminStats {
  users: { total: number; admins: number; regular: number };
  products: number;
  orders: number;
  payments_total: number;
  by_status: Record<string, number>;
  by_method: Record<string, number>;
  success_rate: number;
  captured_total: Record<string, number>;
  refunded_total: Record<string, number>;
  recent_payments: AdminRecentPayment[];
}
