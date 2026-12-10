const BASE = "/api";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("crm_token");
}

async function request<T>(path: string, opts?: RequestInit): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(opts?.headers as Record<string, string> || {}),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${BASE}${path}`, { ...opts, headers });
  if (res.status === 204) return undefined as T;
  if (res.status === 401) {
    if (typeof window !== "undefined") {
      localStorage.removeItem("crm_token");
      localStorage.removeItem("crm_user");
      window.location.href = "/login";
    }
    throw new Error("Unauthorized");
  }
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  return res.json();
}

// Auth
export const login = (data: { username: string; password: string }) =>
  request<{ access_token: string; user: { id: number; username: string; role: string } }>("/auth/login", {
    method: "POST",
    body: JSON.stringify(data),
  });
export const register = (data: { username: string; password: string; role?: string }) =>
  request<any>("/auth/register", { method: "POST", body: JSON.stringify(data) });
export const fetchMe = () => request<any>("/auth/me");
export const fetchUsers = () => request<any[]>("/auth/users");

// Leads
export const fetchLeads = (params?: Record<string, string>) =>
  request<any[]>(`/leads${params ? "?" + new URLSearchParams(params) : ""}`);
export const fetchLead = (id: number) => request<any>(`/leads/${id}`);
export const createLead = (data: any) =>
  request<any>("/leads", { method: "POST", body: JSON.stringify(data) });
export const updateLead = (id: number, data: any) =>
  request<any>(`/leads/${id}`, { method: "PUT", body: JSON.stringify(data) });
export const deleteLead = (id: number) =>
  request<any>(`/leads/${id}`, { method: "DELETE" });
export const convertLead = (id: number) =>
  request<any>(`/leads/${id}/convert`, { method: "POST" });

// Lead Activities
export const fetchLeadActivities = (id: number) => request<any[]>(`/leads/${id}/activities`);
export const addLeadActivity = (id: number, data: any) =>
  request<any>(`/leads/${id}/activities`, { method: "POST", body: JSON.stringify(data) });

// Lead Comments
export const fetchLeadComments = (id: number) => request<any[]>(`/leads/${id}/comments`);
export const addLeadComment = (id: number, data: any) =>
  request<any>(`/leads/${id}/comments`, { method: "POST", body: JSON.stringify(data) });

// Customers
export const fetchCustomers = (params?: Record<string, string>) =>
  request<any[]>(`/customers${params ? "?" + new URLSearchParams(params) : ""}`);
export const fetchCustomer = (id: number) => request<any>(`/customers/${id}`);
export const updateCustomer = (id: number, data: any) =>
  request<any>(`/customers/${id}`, { method: "PUT", body: JSON.stringify(data) });

// Customer Sub-resources
export const fetchCustomerActivities = (id: number) => request<any[]>(`/customers/${id}/activities`);
export const fetchCustomerPayments = (id: number) => request<any[]>(`/customers/${id}/payments`);
export const addPayment = (id: number, data: any) =>
  request<any>(`/customers/${id}/payments`, { method: "POST", body: JSON.stringify(data) });
export const fetchCustomerFeatures = (id: number) => request<any[]>(`/customers/${id}/features`);
export const addFeature = (id: number, data: any) =>
  request<any>(`/customers/${id}/features`, { method: "POST", body: JSON.stringify(data) });
export const fetchCustomerIssues = (id: number) => request<any[]>(`/customers/${id}/issues`);
export const addIssue = (id: number, data: any) =>
  request<any>(`/customers/${id}/issues`, { method: "POST", body: JSON.stringify(data) });
export const updateIssue = (id: number, data: any) =>
  request<any>(`/customers/issues/${id}`, { method: "PUT", body: JSON.stringify(data) });
export const fetchCustomerFeedback = (id: number) => request<any[]>(`/customers/${id}/feedback`);
export const addFeedback = (id: number, data: any) =>
  request<any>(`/customers/${id}/feedback`, { method: "POST", body: JSON.stringify(data) });

export const fetchDashboardStats = () => request<any>("/dashboard/stats");

// Rentals (ingested listings)
export const fetchListings = (params?: Record<string, string>) =>
  request<{ total: number; items: any[] }>(`/listings${params ? "?" + new URLSearchParams(params) : ""}`);
export const fetchListingStats = () => request<any>("/listings/stats");

// Activities (global)
export const fetchActivities = (params?: Record<string, string>) =>
  request<any[]>(`/activities${params ? "?" + new URLSearchParams(params) : ""}`);
