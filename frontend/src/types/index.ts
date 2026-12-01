export type UserRole = "citizen" | "officer" | "admin";

export interface User {
  id: string;
  email: string;
  display_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export type ComplaintStatus =
  | "submitted"
  | "assigned"
  | "under_review"
  | "in_progress"
  | "resolved"
  | "rejected"
  | "reopened";

export type ComplaintCategory =
  | "roads_transport"
  | "water_supply"
  | "electricity"
  | "sanitation"
  | "public_safety"
  | "other";

export type PriorityLevel = "low" | "medium" | "high" | "critical";

export const CATEGORY_LABELS: Record<string, string> = {
  roads_transport: "Roads & Transport",
  water_supply: "Water Supply",
  electricity: "Electricity",
  sanitation: "Sanitation",
  public_safety: "Public Safety",
  other: "Other",
};

export interface Complaint {
  id: string;
  reference_id: string;
  title: string;
  status: ComplaintStatus;
  category: string | null;
  priority: PriorityLevel;
  location_text: string | null;
  citizen_id: string;
  citizen_name: string | null;
  assigned_department_id: string | null;
  assigned_department_name: string | null;
  assigned_officer_id: string | null;
  assigned_officer_name: string | null;
  created_at: string;
  updated_at: string;
}

export interface ComplaintSummary {
  total: number;
  pending: number;
  in_progress: number;
  resolved: number;
}

export interface AIAssessment {
  suggested_category: string;
  confidence: number;
  model_version: string;
  manual_review_required: boolean;
  suggested_priority: PriorityLevel;
}

export interface StatusHistory {
  id: string;
  old_status: string | null;
  new_status: ComplaintStatus;
  changed_by_id: string;
  changed_by_name: string | null;
  note: string | null;
  created_at: string;
}

export interface Attachment {
  id: string;
  original_filename: string;
  content_type: string;
  file_size: number;
  created_at: string;
}

export interface Feedback {
  id: string;
  rating: number;
  comment: string | null;
  created_at: string;
}

export interface ComplaintDetail {
  id: string;
  reference_id: string;
  citizen_id: string;
  citizen_name: string | null;
  title: string;
  description: string;
  category: string | null;
  priority: PriorityLevel;
  status: ComplaintStatus;
  location_text: string | null;
  location_lat: number | null;
  location_lng: number | null;
  assigned_department_id: string | null;
  assigned_department_name: string | null;
  assigned_officer_id: string | null;
  assigned_officer_name: string | null;
  rejection_reason: string | null;
  created_at: string;
  updated_at: string;
  ai_assessment: AIAssessment | null;
  status_history: StatusHistory[];
  attachments: Attachment[];
  feedbacks: Feedback[];
}

export interface Department {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
}

export interface OfficerProfile {
  id: string;
  user_id: string;
  department_id: string;
  designation: string | null;
  user: User | null;
  department: Department | null;
}

export interface Metrics {
  total: number;
  by_status: Record<string, number>;
  by_category: Record<string, number>;
  by_department: Record<string, number>;
}

export interface AuditLog {
  id: string;
  actor_id: string;
  actor_label: string | null;
  action: string;
  resource_type: string;
  resource_id: string;
  details: string | null;
  created_at: string;
}
