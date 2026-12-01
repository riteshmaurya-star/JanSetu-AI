import type {
  AuditLog,
  Attachment,
  Complaint,
  ComplaintDetail,
  ComplaintSummary,
  Department,
  Feedback,
  Metrics,
  OfficerProfile,
  User,
} from "@/types";

const API_ORIGIN = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const API_BASE = `${API_ORIGIN}/api/v1`;

// In-memory CSRF fallback for cross-origin separate-project deployments (never stored in localStorage)
let memoryCsrfToken: string | null = null;

function getCookie(name: string): string | null {
  const matches = document.cookie.match(
    new RegExp("(?:^|; )" + name.replace(/([.$?*|{}()[\]\\/+^])/g, "\\$1") + "=([^;]*)")
  );
  return matches ? decodeURIComponent(matches[1]) : null;
}

function getActiveCsrfToken(): string | null {
  return getCookie("csrf_token") || memoryCsrfToken;
}

export class APIError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "APIError";
    this.status = status;
    this.detail = detail;
  }
}

async function fetchAPI(url: string, options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers);

  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const method = (options.method || "GET").toUpperCase();
  if (["POST", "PATCH", "PUT", "DELETE"].includes(method)) {
    let csrfToken = getActiveCsrfToken();
    if (!csrfToken) {
      // Seed CSRF cookie/header if missing before state-changing call
      try {
        const csrfRes = await fetch(`${API_BASE}/auth/csrf-token`, { credentials: "include" });
        const headerToken = csrfRes.headers.get("X-CSRF-Token");
        if (headerToken) memoryCsrfToken = headerToken;
        csrfToken = getActiveCsrfToken();
      } catch {
        // ignore
      }
    }
    if (csrfToken) {
      headers.set("X-CSRF-Token", csrfToken);
    }
  }

  const response = await fetch(`${API_BASE}${url}`, {
    ...options,
    headers,
    credentials: "include",
  });

  const respCsrf = response.headers.get("X-CSRF-Token");
  if (respCsrf) {
    memoryCsrfToken = respCsrf;
  }

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (body.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // keep default detail
    }
    throw new APIError(response.status, detail);
  }

  return response;
}

export const authAPI = {
  async register(data: { email: string; display_name: string; password: string }): Promise<User> {
    const res = await fetchAPI("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    });
    return res.json();
  },

  async login(data: { email: string; password: string }): Promise<User> {
    const res = await fetchAPI("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    });
    return res.json();
  },

  async logout(): Promise<{ message: string }> {
    const res = await fetchAPI("/auth/logout", { method: "POST" });
    return res.json();
  },

  async getMe(): Promise<User> {
    const res = await fetchAPI("/auth/me");
    return res.json();
  },

  async getCSRFToken(): Promise<{ csrf_token: string }> {
    const res = await fetchAPI("/auth/csrf-token");
    return res.json();
  },

  async forgotPassword(email: string): Promise<{ message: string }> {
    const res = await fetchAPI("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
    return res.json();
  },
};

export const complaintsAPI = {
  async create(formData: FormData): Promise<ComplaintDetail> {
    const res = await fetchAPI("/complaints/", {
      method: "POST",
      body: formData,
    });
    return res.json();
  },

  async getSummary(): Promise<ComplaintSummary> {
    const res = await fetchAPI("/complaints/summary");
    return res.json();
  },

  async list(params?: {
    status?: string;
    priority?: string;
    search?: string;
    skip?: number;
    limit?: number;
  }): Promise<Complaint[]> {
    const query = new URLSearchParams();
    if (params?.status) query.set("status", params.status);
    if (params?.priority) query.set("priority", params.priority);
    if (params?.search) query.set("search", params.search);
    if (params?.skip !== undefined) query.set("skip", String(params.skip));
    if (params?.limit !== undefined) query.set("limit", String(params.limit));
    const qs = query.toString();
    const res = await fetchAPI(`/complaints/${qs ? `?${qs}` : ""}`);
    return res.json();
  },

  async getDetail(id: string): Promise<ComplaintDetail> {
    const res = await fetchAPI(`/complaints/${id}`);
    return res.json();
  },

  async updateStatus(
    id: string,
    data: { status: string; note?: string; rejection_reason?: string }
  ): Promise<ComplaintDetail> {
    const res = await fetchAPI(`/complaints/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
    return res.json();
  },

  async assign(
    id: string,
    data: { department_id: string; officer_id?: string; note?: string }
  ): Promise<ComplaintDetail> {
    const res = await fetchAPI(`/complaints/${id}/assign`, {
      method: "POST",
      body: JSON.stringify(data),
    });
    return res.json();
  },

  async uploadAttachment(id: string, file: File): Promise<Attachment> {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetchAPI(`/complaints/${id}/attachments`, {
      method: "POST",
      body: formData,
    });
    return res.json();
  },

  getAttachmentUrl(complaintId: string, attachmentId: string): string {
    return `${API_BASE}/complaints/${complaintId}/attachments/${attachmentId}`;
  },

  async submitFeedback(id: string, data: { rating: number; comment?: string }): Promise<Feedback> {
    const res = await fetchAPI(`/complaints/${id}/feedback`, {
      method: "POST",
      body: JSON.stringify(data),
    });
    return res.json();
  },
};

export const adminAPI = {
  async getMetrics(): Promise<Metrics> {
    const res = await fetchAPI("/admin/metrics");
    return res.json();
  },

  async getAuditLogs(params?: { skip?: number; limit?: number }): Promise<AuditLog[]> {
    const query = new URLSearchParams();
    if (params?.skip !== undefined) query.set("skip", String(params.skip));
    if (params?.limit !== undefined) query.set("limit", String(params.limit));
    const qs = query.toString();
    const res = await fetchAPI(`/admin/audit-logs${qs ? `?${qs}` : ""}`);
    return res.json();
  },

  async getDepartments(): Promise<Department[]> {
    const res = await fetchAPI("/admin/departments");
    return res.json();
  },

  async createDepartment(data: { name: string; description?: string }): Promise<Department> {
    const res = await fetchAPI("/admin/departments", {
      method: "POST",
      body: JSON.stringify(data),
    });
    return res.json();
  },

  async getOfficers(): Promise<OfficerProfile[]> {
    const res = await fetchAPI("/admin/officers");
    return res.json();
  },

  async createOfficer(data: {
    email: string;
    display_name: string;
    password: string;
    department_id: string;
    designation?: string;
  }): Promise<OfficerProfile> {
    const res = await fetchAPI("/admin/officers", {
      method: "POST",
      body: JSON.stringify(data),
    });
    return res.json();
  },
};
