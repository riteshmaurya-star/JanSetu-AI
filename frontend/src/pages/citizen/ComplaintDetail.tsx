import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Sparkles,
  AlertTriangle,
  MapPin,
  Clock,
  Paperclip,
  Star,
  CheckCircle2,
  RotateCcw,
  AlertCircle,
} from "lucide-react";
import { Layout } from "@/components/Layout";
import { StatusBadge } from "@/components/StatusBadge";
import { PriorityBadge } from "@/components/PriorityBadge";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { useAuth } from "@/hooks/useAuth";
import { complaintsAPI } from "@/services/api";
import { CATEGORY_LABELS, type ComplaintDetail } from "@/types";

export default function ComplaintDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const [complaint, setComplaint] = useState<ComplaintDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Feedback state
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");
  const [feedbackLoading, setFeedbackLoading] = useState(false);
  const [feedbackError, setFeedbackError] = useState("");
  const [feedbackSuccess, setFeedbackSuccess] = useState("");

  // Reopen state
  const [reopening, setReopening] = useState(false);

  const loadDetail = async () => {
    if (!id) return;
    setLoading(true);
    setError("");
    try {
      const data = await complaintsAPI.getDetail(id);
      setComplaint(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load complaint details.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDetail();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const handleFeedback = async (e: FormEvent) => {
    e.preventDefault();
    if (!id) return;
    setFeedbackError("");
    setFeedbackSuccess("");
    setFeedbackLoading(true);
    try {
      await complaintsAPI.submitFeedback(id, {
        rating,
        comment: comment.trim() || undefined,
      });
      setFeedbackSuccess("Thank you! Your feedback has been recorded.");
      await loadDetail();
    } catch (err: unknown) {
      setFeedbackError(err instanceof Error ? err.message : "Failed to submit feedback.");
    } finally {
      setFeedbackLoading(false);
    }
  };

  const handleReopen = async () => {
    if (!id) return;
    setReopening(true);
    try {
      await complaintsAPI.updateStatus(id, {
        status: "reopened",
        note: "Reopened by citizen for further review",
      });
      await loadDetail();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not reopen complaint.");
    } finally {
      setReopening(false);
    }
  };

  const backHref =
    user?.role === "admin" ? "/admin" : user?.role === "officer" ? "/officer" : "/dashboard";

  return (
    <Layout>
      <div className="page-container max-w-4xl space-y-6">
        <Link
          to={backHref}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-gray-600 hover:text-indigo-600"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Dashboard
        </Link>

        {loading ? (
          <div className="py-16">
            <LoadingSpinner size="lg" />
          </div>
        ) : error ? (
          <div className="card flex items-center gap-3 bg-red-50 text-red-700">
            <AlertCircle className="h-5 w-5 shrink-0" />
            <span>{error}</span>
          </div>
        ) : complaint ? (
          <>
            {/* Main Card */}
            <div className="card space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-gray-100 pb-4">
                <div>
                  <span className="font-mono text-sm font-semibold text-indigo-600">
                    {complaint.reference_id}
                  </span>
                  <h1 className="mt-1 text-2xl font-bold text-gray-900">{complaint.title}</h1>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={complaint.status} />
                  <PriorityBadge priority={complaint.priority} />
                </div>
              </div>

              <p className="whitespace-pre-wrap text-sm leading-relaxed text-gray-700">
                {complaint.description}
              </p>

              <div className="grid gap-4 rounded-xl bg-gray-50 p-4 text-sm sm:grid-cols-2">
                <div>
                  <span className="text-xs font-medium uppercase text-gray-400">Category</span>
                  <p className="mt-0.5 font-medium text-gray-800">
                    {CATEGORY_LABELS[complaint.category || ""] || complaint.category || "Pending"}
                  </p>
                </div>
                <div>
                  <span className="text-xs font-medium uppercase text-gray-400">
                    Assigned Department / Officer
                  </span>
                  <p className="mt-0.5 font-medium text-gray-800">
                    {complaint.assigned_department_name || "Unassigned"}
                    {complaint.assigned_officer_name ? ` — ${complaint.assigned_officer_name}` : ""}
                  </p>
                </div>
                {complaint.location_text && (
                  <div className="sm:col-span-2">
                    <span className="text-xs font-medium uppercase text-gray-400">Location</span>
                    <p className="mt-0.5 flex items-center gap-1.5 font-medium text-gray-800">
                      <MapPin className="h-4 w-4 text-indigo-500" />
                      {complaint.location_text}
                      {complaint.location_lat !== null && complaint.location_lng !== null && (
                        <span className="text-xs text-gray-500">
                          ({complaint.location_lat}, {complaint.location_lng})
                        </span>
                      )}
                    </p>
                  </div>
                )}
              </div>

              {complaint.rejection_reason && (
                <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
                  <strong className="font-semibold">Rejection Reason:</strong>{" "}
                  {complaint.rejection_reason}
                </div>
              )}

              {/* AI Suggestion Badge */}
              {complaint.ai_assessment && (
                <div className="rounded-xl border border-indigo-100 bg-indigo-50/60 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2 text-sm font-semibold text-indigo-900">
                      <Sparkles className="h-4 w-4 text-indigo-600" />
                      AI Triage Suggestion (Advisory Only)
                    </div>
                    <span className="rounded-full bg-white px-2.5 py-0.5 text-xs font-medium text-indigo-700 ring-1 ring-indigo-200">
                      Confidence: {(complaint.ai_assessment.confidence * 100).toFixed(1)}% • v
                      {complaint.ai_assessment.model_version}
                    </span>
                  </div>
                  <p className="mt-2 text-sm text-indigo-800">
                    Suggested Category:{" "}
                    <strong>
                      {CATEGORY_LABELS[complaint.ai_assessment.suggested_category] ||
                        complaint.ai_assessment.suggested_category}
                    </strong>{" "}
                    | Suggested Priority:{" "}
                    <strong className="uppercase">{complaint.ai_assessment.suggested_priority}</strong>
                  </p>
                  {complaint.ai_assessment.manual_review_required && (
                    <div className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-amber-100 px-3 py-1 text-xs font-medium text-amber-800">
                      <AlertTriangle className="h-3.5 w-3.5" />
                      Flagged for manual officer review (low confidence or potential safety hazard)
                    </div>
                  )}
                </div>
              )}

              {/* Citizen reopen button when resolved */}
              {user?.role === "citizen" && complaint.status === "resolved" && (
                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={handleReopen}
                    disabled={reopening}
                    className="btn-secondary gap-2 text-sm"
                  >
                    <RotateCcw className="h-4 w-4" />
                    {reopening ? "Reopening…" : "Issue Not Fixed? Reopen Complaint"}
                  </button>
                </div>
              )}
            </div>

            {/* Private Evidence Attachments */}
            {complaint.attachments.length > 0 && (
              <div className="card space-y-4">
                <h2 className="flex items-center gap-2 text-lg font-semibold text-gray-900">
                  <Paperclip className="h-5 w-5 text-indigo-600" />
                  Evidence Attachments
                </h2>
                <div className="grid gap-4 sm:grid-cols-2">
                  {complaint.attachments.map((att) => {
                    const url = complaintsAPI.getAttachmentUrl(complaint.id, att.id);
                    return (
                      <div
                        key={att.id}
                        className="overflow-hidden rounded-xl border border-gray-200 bg-gray-50 p-3"
                      >
                        <img
                          src={url}
                          alt={att.original_filename}
                          className="mb-2 max-h-56 w-full rounded-lg object-contain bg-white"
                        />
                        <div className="flex items-center justify-between text-xs text-gray-600">
                          <span className="truncate font-medium">{att.original_filename}</span>
                          <a
                            href={url}
                            target="_blank"
                            rel="noreferrer"
                            className="font-semibold text-indigo-600 hover:underline"
                          >
                            Open
                          </a>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Status Timeline */}
            <div className="card space-y-4">
              <h2 className="flex items-center gap-2 text-lg font-semibold text-gray-900">
                <Clock className="h-5 w-5 text-indigo-600" />
                Status Timeline
              </h2>
              <ol className="relative ml-3 space-y-5 border-l-2 border-indigo-100 pl-6">
                {complaint.status_history.map((item) => (
                  <li key={item.id} className="relative">
                    <span className="absolute -left-[31px] top-1 flex h-4 w-4 items-center justify-center rounded-full bg-indigo-600 ring-4 ring-white" />
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge status={item.new_status} />
                      <span className="text-xs text-gray-500">
                        {new Date(item.created_at).toLocaleString()}
                      </span>
                      {item.changed_by_name && (
                        <span className="text-xs text-gray-500">by {item.changed_by_name}</span>
                      )}
                    </div>
                    {item.note && <p className="mt-1 text-sm text-gray-700">{item.note}</p>}
                  </li>
                ))}
              </ol>
            </div>

            {/* Citizen Feedback Section */}
            {complaint.status === "resolved" && (
              <div className="card space-y-4">
                <h2 className="flex items-center gap-2 text-lg font-semibold text-gray-900">
                  <Star className="h-5 w-5 text-amber-500" />
                  Citizen Resolution Feedback
                </h2>

                {complaint.feedbacks.length > 0 ? (
                  <div className="rounded-xl bg-emerald-50 p-4 text-sm text-emerald-900">
                    <div className="flex items-center gap-2 font-semibold">
                      <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                      Feedback Submitted — {complaint.feedbacks[0].rating} / 5 Stars
                    </div>
                    {complaint.feedbacks[0].comment && (
                      <p className="mt-1 text-emerald-800">{complaint.feedbacks[0].comment}</p>
                    )}
                  </div>
                ) : user?.role === "citizen" ? (
                  <form onSubmit={handleFeedback} className="space-y-4">
                    {feedbackError && (
                      <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                        {feedbackError}
                      </div>
                    )}
                    {feedbackSuccess && (
                      <div className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">
                        {feedbackSuccess}
                      </div>
                    )}

                    <div>
                      <label className="mb-1.5 block text-sm font-medium text-gray-700">
                        Satisfaction Rating
                      </label>
                      <div className="flex gap-2">
                        {[1, 2, 3, 4, 5].map((star) => (
                          <button
                            key={star}
                            type="button"
                            onClick={() => setRating(star)}
                            className={`rounded-lg border px-3 py-1.5 text-sm font-semibold transition-colors ${
                              rating >= star
                                ? "border-amber-400 bg-amber-50 text-amber-700"
                                : "border-gray-200 bg-white text-gray-500"
                            }`}
                          >
                            {star} ★
                          </button>
                        ))}
                      </div>
                    </div>

                    <div>
                      <label
                        htmlFor="feedbackComment"
                        className="mb-1.5 block text-sm font-medium text-gray-700"
                      >
                        Comments (Optional)
                      </label>
                      <textarea
                        id="feedbackComment"
                        rows={3}
                        value={comment}
                        onChange={(e) => setComment(e.target.value)}
                        className="input-field"
                        placeholder="Share your experience with the resolution…"
                      />
                    </div>

                    <button type="submit" disabled={feedbackLoading} className="btn-primary">
                      {feedbackLoading ? "Submitting…" : "Submit Feedback"}
                    </button>
                  </form>
                ) : (
                  <p className="text-sm text-gray-500">No feedback submitted by citizen yet.</p>
                )}
              </div>
            )}
          </>
        ) : null}
      </div>
    </Layout>
  );
}
