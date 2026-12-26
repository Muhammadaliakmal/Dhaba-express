/** API client for connecting the frontend to the backend. */

export const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export interface User {
  id: string;
  username: string;
  role: "customer" | "admin" | "kitchen_staff";
}

export interface Food {
  id: string;
  category_id: string;
  name: string;
  description: string | null;
  price: number;
  cook_seconds: number;
  is_available: boolean;
  customizations: Array<{ id: string; name: string; price_delta: number; is_required: boolean }>;
}

export type Portion = "regular" | "large" | "family";
export type Fulfillment = "pickup" | "delivery";
export type PaymentMethod = "advance_deposit" | "cod" | "pickup";

export interface OrderInput {
  items: Array<{ food_id: string; quantity: number; portion_size: Portion; customization_ids: string[] }>;
  pickup_delivery: Fulfillment;
  delivery_address?: string;
  payment_method: PaymentMethod;
  expected_total_cents?: number;
}

export interface OrderTotals {
  total_cents: number;
  subtotal_cents: number;
  tax_cents: number;
  delivery_fee_cents: number;
}

interface OrderItem {
  id: string;
  food_id: string;
  quantity: number;
  portion_size: Portion;
  customization_ids: string[];
  subtotal_cents: number;
}

export interface Order extends OrderTotals {
  id: string;
  status: string;
  payment_status: string | null;
  pickup_delivery: Fulfillment;
  delivery_address: string | null;
  created_at: string;
  items: OrderItem[];
}

export interface KitchenOrder {
  id: string;
  status: string;
  created_at: string;
  order_items: Array<OrderItem & { food_name: string }>;
}

export interface KitchenStatus {
  orders_preparing: number;
  orders_waiting: number;
  max_simultaneous_preparing: number;
  slots_available: number;
}

export interface DashboardStats {
  total_orders: number;
  orders_by_status: Record<string, number>;
  total_revenue_cents: number;
  average_order_value_cents: number;
  low_stock_ingredients: number;
}

export interface TrackingStatus {
  order_id: string;
  current_status: string;
  last_updated: string;
  estimated_delivery_minutes: number | null;
}

export interface Ticket {
  id: string;
  subject: string;
  message: string;
  status: string;
  admin_reply: string | null;
}

export function messageOf(error: unknown, fallback: string) {
  return error instanceof Error ? error.message : fallback;
}

export interface ApiError {
  detail: string | Array<{ msg: string }>;
  error_code?: string;
}

class ApiClient {
  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`;
    const headers: HeadersInit = {
      "Content-Type": "application/json",
      ...options.headers,
    };

    // Add auth token if available
    if (typeof window !== "undefined") {
      const token = localStorage.getItem("access_token");
      if (token) {
        (headers as Record<string, string>)["Authorization"] = `Bearer ${token}`;
      }
    }

    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const errorData: ApiError = await response.json().catch(() => ({ detail: "Unknown error" }));
      const detail = errorData.detail;
      throw new Error((Array.isArray(detail) ? detail.map(({ msg }) => msg).join(". ") : detail) || `API error: ${response.status}`);
    }

    return response.json();
  }

  // Auth
  async register(data: { username: string; email: string; password: string }) {
    return this.request("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async login(data: { username: string; password: string }) {
    return this.request<{ access_token: string; refresh_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async refreshToken(refreshToken: string) {
    return this.request("/auth/refresh-token", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  }

  // Menu
  async getCategories() {
    return this.request<Array<{ id: string; name: string }>>("/menu/categories");
  }

  async getFoods(params?: { category_id?: string; available_only?: boolean }) {
    const searchParams = new URLSearchParams();
    if (params?.category_id) searchParams.set("category_id", params.category_id);
    if (params?.available_only !== undefined) searchParams.set("available_only", String(params.available_only));
    return this.request<Food[]>(`/menu/foods?${searchParams.toString()}`);
  }

  async getFood(foodId: string) {
    return this.request<Food>(`/menu/foods/${foodId}`);
  }

  // Orders
  async quoteOrder(data: OrderInput) {
    return this.request<OrderTotals & { customization_cents: number }>("/orders/quote", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async createOrder(data: OrderInput) {
    return this.request<Order>("/orders", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async getOrders(params?: { status?: string }) {
    const searchParams = new URLSearchParams();
    if (params?.status) searchParams.set("status", params.status);
    return this.request<Order[]>(`/orders?${searchParams.toString()}`);
  }

  async getOrder(orderId: string) {
    return this.request<Order>(`/orders/${orderId}`);
  }

  async modifyOrder(orderId: string, data: { item_id: string; quantity?: number; customization_ids?: string[] }) {
    return this.request<Order>(`/orders/${orderId}/modify`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async cancelOrder(orderId: string) {
    return this.request<Order>(`/orders/${orderId}/cancel`, {
      method: "POST",
    });
  }

  async trackOrder(orderId: string) {
    return this.request<TrackingStatus>(`/orders/${orderId}/track`);
  }

  // Payments
  async createPayment(data: { order_id: string; method: string; amount_cents: number }) {
    return this.request("/payments", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async verifyPayment(paymentId: string) {
    return this.request(`/payments/verify/${paymentId}`, {
      method: "POST",
    });
  }

  async getPayment(orderId: string) {
    return this.request<{ id: string; status: string }>(`/payments/order/${orderId}`);
  }

  // Kitchen
  async getKitchenQueue() {
    return this.request<KitchenOrder[]>("/kitchen/queue");
  }

  async getActiveKitchenOrders() {
    return this.request<KitchenOrder[]>("/kitchen/active");
  }

  async getKitchenStatus() {
    return this.request<KitchenStatus>("/kitchen/status");
  }

  async startPreparing(orderId: string) {
    return this.request(`/kitchen/orders/${orderId}/start`, {
      method: "POST",
    });
  }

  async updateKitchenOrderStatus(orderId: string, status: string) {
    return this.request(`/kitchen/orders/${orderId}/update-status`, {
      method: "POST",
      body: JSON.stringify({ status }),
    });
  }

  // Inventory
  async getIngredients(params?: { low_stock_only?: boolean }) {
    const searchParams = new URLSearchParams();
    if (params?.low_stock_only) searchParams.set("low_stock_only", "true");
    return this.request(`/inventory/ingredients?${searchParams.toString()}`);
  }

  async updateIngredient(ingredientId: string, data: { current_stock?: number; minimum_stock?: number }) {
    return this.request(`/inventory/ingredients/${ingredientId}`, {
      method: "PUT",
      body: JSON.stringify(data),
    });
  }

  // Delivery
  async getDeliveryZones() {
    return this.request("/delivery/zones");
  }

  async calculateDeliveryFee(data: { distance_km: number; is_delivery?: boolean }) {
    return this.request("/delivery/fee", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  // Weather
  async getWeatherEstimate(lat?: number, lng?: number) {
    const params = new URLSearchParams();
    if (lat) params.set("lat", String(lat));
    if (lng) params.set("lng", String(lng));
    return this.request(`/weather/estimate?${params.toString()}`);
  }

  // Support
  async createSupportTicket(data: { subject: string; message: string }) {
    return this.request<Ticket>("/support/tickets", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async getSupportTickets(params?: { status?: string }) {
    const searchParams = new URLSearchParams();
    if (params?.status) searchParams.set("status", params.status);
    return this.request<Ticket[]>(`/support/tickets?${searchParams.toString()}`);
  }

  async replyToTicket(ticketId: string, reply: string, status: string) {
    return this.request<Ticket>(`/support/tickets/${ticketId}/reply`, {
      method: "PUT", body: JSON.stringify({ reply, status }),
    });
  }

  // Admin
  async getDashboardStats() {
    return this.request<DashboardStats>("/admin/dashboard/stats");
  }

  async getAdminOrders(params?: { status?: string }) {
    const searchParams = new URLSearchParams();
    if (params?.status) searchParams.set("status", params.status);
    return this.request<Order[]>(`/admin/orders?${searchParams.toString()}`);
  }

  async updateOrderStatus(orderId: string, status: string) {
    return this.request<Order>(`/admin/orders/${orderId}/status`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    });
  }

  async getAdminIngredients() {
    return this.request("/inventory/ingredients");
  }

  async createStaff(data: { username: string; email: string; role: string; password: string }) {
    return this.request("/admin/staff", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async getTaxConfig() {
    return this.request<{ tax_percentage: number }>("/admin/taxes");
  }

  async updateTaxConfig(taxPercentage: number) {
    return this.request<{ tax_percentage: number }>("/admin/taxes", {
      method: "PUT", body: JSON.stringify({ tax_percentage: taxPercentage }),
    });
  }

  async generateReport(format: string = "json", dateFrom?: string, dateTo?: string) {
    const searchParams = new URLSearchParams({ format });
    if (dateFrom) searchParams.set("date_from", dateFrom);
    if (dateTo) searchParams.set("date_to", dateTo);
    return this.request(`/admin/reports?${searchParams.toString()}`);
  }
}

export const api = new ApiClient();
