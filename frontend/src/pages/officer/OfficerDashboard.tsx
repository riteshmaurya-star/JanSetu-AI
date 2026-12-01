import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  Search,
  Sparkles,
  AlertTriangle,
  Upload,
  CheckCircle2,
  AlertCircle,
  ExternalLink,
} from "lucide-react";
import { Layout } from "@/components/Layout";
import { StatusBadge } from "@/components/StatusBadge";
import { PriorityBadge } from "@/components/PriorityBadge";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { EmptyState } from "@/components/EmptyState";
import { complaintsAPI } from "@/services/api";
import {
  CATEGORY_LABELS,
  type Complaint,
  type ComplaintDetail,
  type ComplaintStatus,
} from "@/types";

const TRANSITIONS: Record<ComplaintStatus, ComplaintStatus[]> = {
  submitted: ["assigned", "rejected"],
  assigned: ["under_review", "rejected"],
  under_review: ["in_progress", "rejected"],
  in_progress: ["resolved", "rejected"],
  resolved: ["reopened"],
  reopened: ["assigned"],
  rejected: [],
};

export default function OfficerDashboard() {
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [selected, setSelected] = useState<ComplaintDetail | null>(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState("");

  // Action form
  const [nextStatus, setNextStatus] = useState<string>("");
  const [note, setNote] = useState("");
  const [rejectionReason, setRejectionReason] = useState("");
  const [evidenceFile, setEvidenceFile] = useState<File | null>(null);
  const [actionMsg, setActionMsg] = useState("");
  const [actionErr, setActionErr] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadQueue = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await complaintsAPI.list({
        status: statusFilter || undefined,
        priority: priorityFilter || undefined,
        search: search.trim() || undefined,
        limit: 100,
      });
      setComplaints(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load officer queue.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadQueue();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, priorityFilter]);

  const openComplaint = async (id: string) => {
    setDetailLoading(true);
    setActionMsg("");
    setActionErr("");
    setNote("");
    setRejectionReason("");
    setEvidenceFile(null);
    try {
      const detail = await complaintsAPI.getDetail(id);
      setSelected(detail);
      const allowed = TRANSITIONS[detail.status] || [];
      setNextStatus(allowed[0] || "");
    } catch (err: unknown) {
      setActionErr(err instanceof Error ? err.message : "Failed to load complaint details.");
    } finally {
      setDetailLoading(false);
    }
  };

  const handleUpdate = async (e: FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    setActionMsg("");
    setActionErr("");
    setSubmitting(true);

    try {
      if (evidenceFile) {
        await complaintsAPI.uploadAttachment(selected.id, evidenceFile);
      }
      if (nextStatus) {
        await complaintsAPI.updateStatus(selected.id, {
          status: nextStatus,
          note: note.trim() || undefined,
          rejection_reason: nextStatus === "rejected" ? rejectionReason.trim() : undefined,
        });
      }
      setActionMsg("Complaint updated successfully.");
      setNote("");
      setRejectionReason("");
      setEvidenceFile(null);
      await Promise.all([loadQueue(), openComplaint(selected.id)]);
    } catch (err: unknown) {
      setActionErr(err instanceof Error ? err.message : "Update failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout>
      <div className="page-container space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Officer Grievance Queue</h1>
          <p className="mt-1 text-sm text-gray-500">
            Review complaints assigned to you or your department, inspect AI triage hints, and
            update resolution progress.
          </p>
        </div>

        {/* Filters */}
        <div className="card flex flex-col gap-3 sm:flex-row sm:items-center">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              loadQueue();
            }}
            className="relative flex-1"
          >
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by reference ID (e.g. JS-2026-000001) or keyword…"
              className="input-field pl-9"
            />
          </form>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input-field sm:w-44"
            aria-label="Filter by status"
          >
            <option value="">All Statuses</option>
            <option value="assigned">Assigned</option>
            <option value="under_review">Under Review</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
            <option value="rejected">Rejected</option>
          </select>
          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="input-field sm:w-40"
            aria-label="Filter by priority"
          >
            <option value="">All Priorities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </div>

        {error && (
          <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700">{error}</div>
        )}

        <div className="grid gap-6 lg:grid-cols-5">
          {/* Left: Queue List */}
          <div className="card lg:col-span-2">
            <h2 className="mb-4 text-base font-semibold text-gray-900">
              Assigned Queue ({complaints.length})
            </h2>

            {loading ? (
              <div className="py-10">
                <LoadingSpinner />
              </div>
            ) : complaints.length === 0 ? (
              <EmptyState
                title="Queue is empty"
                description="No complaints are currently assigned to you or your department."
              />
            ) : (
              <div className="divide-y divide-gray-100">
                {complaints.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => openComplaint(c.id)}
                    className={`w-full rounded-lg p-3 text-left transition-colors ${
                      selected?.id === c.id ? "bg-indigo-50" : "hover:bg-gray-50"
                    }`}
                  >
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-mono text-xs font-semibold text-indigo-600">
                        {c.reference_id}
                      </span>
                      <StatusBadge status={c.status} />
                      <PriorityBadge priority={c.priority} />
                    </div>
                    <p className="mt-1 font-medium text-gray-900 line-clamp-1">{c.title}</p>
                    <p className="mt-0.5 text-xs text-gray-500">
                      {CATEGORY_LABELS[c.category || ""] || c.category} •{" "}
                      {new Date(c.created_at).toLocaleDateString()}
                    </p>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Right: Detail & Workflow Panel */}
          <div className="card lg:col-span-3">
            {detailLoading ? (
              <div className="py-12">
                <LoadingSpinner />
              </div>
            ) : !selected ? (
              <EmptyState
                title="Select a complaint"
                description="Choose a grievance from the left queue to inspect AI suggestions and update its status."
              />
            ) : (
              <div className="space-y-5">
                <div className="flex items-start justify-between gap-3 border-b border-gray-100 pb-4">
                  <div>
                    <span className="font-mono text-xs font-semibold text-indigo-600">
                      {selected.reference_id}
                    </span>
                    <h2 className="mt-0.5 text-xl font-bold text-gray-900">{selected.title}</h2>
                  </div>
                  <Link
                    to={`/complaints/${selected.id}`}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline"
                  >
                    Full Page
                    <ExternalLink className="h-3.5 w-3.5" />
                  </Link>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={selected.status} />
                  <PriorityBadge priority={selected.priority} />
                  <span className="text-xs text-gray-500">
                    Category: {CATEGORY_LABELS[selected.category || ""] || selected.category}
                  </span>
                </div>

                <p className="whitespace-pre-wrap text-sm text-gray-700">{selected.description}</p>

                {selected.ai_assessment && (
                  <div className="rounded-xl border border-indigo-100 bg-indigo-50/60 p-4 text-sm">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-semibold text-indigo-900">
                        <Sparkles className="h-4 w-4 text-indigo-600" />
                        AI Suggestion
                      </span>
                      <span className="text-xs font-medium text-indigo-700">
                        {(selected.ai_assessment.confidence * 100).toFixed(1)}% confidence
                      </span>
                    </div>
                    <p className="mt-1 text-indigo-800">
                      Category:{" "}
                      <strong>
                        {CATEGORY_LABELS[selected.ai_assessment.suggested_category] ||
                          selected.ai_assessment.suggested_category}
                      </strong>{" "}
                      • Priority:{" "}
                      <strong className="uppercase">
                        {selected.ai_assessment.suggested_priority}
                      </strong>
                    </p>
                    {selected.ai_assessment.manual_review_required && (
                      <div className="mt-2 flex items-center gap-1.5 rounded-lg bg-amber-100 px-3 py-1.5 text-xs font-semibold text-amber-800">
                        <AlertTriangle className="h-4 w-4 shrink-0" />
                        Manual Review Required — verify category and hazard severity carefully.
                      </div>
                    )}
                  </div>
                )}

                {actionErr && (
                  <div className="flex items-center gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
                    <AlertCircle className="h-4 w-4 shrink-0" />
                    {actionErr}
                  </div>
                )}
                {actionMsg && (
                  <div className="flex items-center gap-2 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">
                    <CheckCircle2 className="h-4 w-4 shrink-0" />
                    {actionMsg}
                  </div>
                )}

                <form onSubmit={handleUpdate} className="space-y-4 border-t border-gray-100 pt-4">
                  <h3 className="text-sm font-semibold text-gray-900">Update Status & Evidence</h3>

                  {(TRANSITIONS[selected.status] || []).length > 0 ? (
                    <div>
                      <label className="mb-1 block text-xs font-medium text-gray-600">
                        Next Status
                      </label>
                      <select
                        value={nextStatus}
                        onChange={(e) => setNextStatus(e.target.value)}
                        className="input-field"
                      >
                        <option value="">Keep current ({selected.status})</option>
                        {(TRANSITIONS[selected.status] || []).map((st) => (
                          <option key={st} value={st}>
                            {st.replace("_", " ").toUpperCase()}
                          </option>
                        ))}
                      </select>
                    </div>
                  ) : (
                    <p className="text-xs text-gray-500">
                      No further status transitions from <strong>{selected.status}</strong>.
                    </p>
                  )}

                  {nextStatus === "rejected" && (
                    <div>
                      <label className="mb-1 block text-xs font-medium text-red-700">
                        Rejection Reason (Required)
                      </label>
                      <input
                        type="text"
                        required
                        value={rejectionReason}
                        onChange={(e) => setRejectionReason(e.target.value)}
                        className="input-field"
                        placeholder="State clear reason for rejection…"
                      />
                    </div>
                  )}

                  <div>
                    <label className="mb-1 block text-xs font-medium text-gray-600">
                      Officer Note
                    </label>
                    <textarea
                      rows={2}
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                      className="input-field"
                      placeholder="Inspection notes or action taken…"
                    />
                  </div>

                  <div>
                    <label className="mb-1 block text-xs font-medium text-gray-600">
                      Upload Resolution Evidence (JPEG/PNG/WebP, max 5MB)
                    </label>
                    <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-gray-300 bg-gray-50 px-3 py-2 text-xs text-gray-700 hover:bg-gray-100">
                      <Upload className="h-4 w-4 text-gray-500" />
                      <span>{evidenceFile ? evidenceFile.name : "Choose image file…"}</span>
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        onChange={(e) => setEvidenceFile(e.target.files?.[0] || null)}
                        className="hidden"
                      />
                    </label>
                  </div>

                  <button
                    type="submit"
                    disabled={submitting || (!nextStatus && !evidenceFile)}
                    className="btn-primary w-full"
                  >
                    {submitting ? "Saving…" : "Save Update"}
                  </button>
                </form>
              </div>
            )}
          </div>
        </div>
      </div>
    </Layout>
  );
}
