import { clearToken, getToken } from "@/lib/auth";
import type { Location, Order, Product, ProductPage, TokenResponse } from "@/lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, options: RequestInit = {}, authenticated = true): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (authenticated) {
    const token = getToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });

  // An expired/invalid token on a protected call: drop it and send the user back to login.
  if (response.status === 401 && authenticated) {
    clearToken();
    if (typeof window !== "undefined") window.location.href = "/login";
    throw new ApiError(401, "Unauthorized");
  }

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      // response had no JSON body; keep the status text
    }
    throw new ApiError(response.status, detail);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  login: (username: string, password: string) =>
    request<TokenResponse>(
      "/auth/login",
      { method: "POST", body: JSON.stringify({ username, password }) },
      false,
    ),

  getProducts: (page: number, pageSize: number, location?: Location) => {
    const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
    if (location) params.set("location", location);
    return request<ProductPage>(`/products?${params.toString()}`);
  },

  getProduct: (id: number) => request<Product>(`/products/${id}`),

  createOrder: (productId: number) =>
    request<Order>("/orders", { method: "POST", body: JSON.stringify({ product_id: productId }) }),
};
