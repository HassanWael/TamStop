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

export interface Order {
  order_id: number;
  product_id: number;
  price: number;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}
