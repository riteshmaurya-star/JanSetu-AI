import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  FilePlus,
  Clock,
  CheckCircle2,
  Loader2,
  ClipboardList,
  Search,
  MapPin,
  ArrowRight,
  AlertCircle,
} from "lucide-react";
import { Layout } from "@/components/Layout";
import { StatusBadge } from "@/components/StatusBadge";
import { PriorityBadge } from "@/components/PriorityBadge";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { EmptyState } from "@/components/EmptyState";
import { complaintsAPI } from "@/services/api";
import { CATEGORY_LABELS, type Complaint, type ComplaintSummary } from "@/types";

export default function CitizenDashboard() {
  const [summary, setSummary] = useState<ComplaintSummary>({
    total: 0,
    pending: 0,
    in_progress: 0,
    resolved: 0,
  });
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [sumData, listData] = await Promise.all([
        complaintsAPI.getSummary(),
        complaintsAPI.list({
          status: statusFilter || undefined,
          search: search.trim() || undefined,
          limit: 50,
        }),
      ]);
      setSummary(sumData);
      setComplaints(listData);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadData();
  };

  const summaryCards = [
    {
      label: "Total Complaints",
      value: summary.total,
      icon: <ClipboardList className="h-5 w-5 text-indigo-600" />,
      bg: "bg-indigo-50",
    },
    {
      label: "Pending",
      value: summary.pending,
      icon: <Clock className="h-5 w-5 text-amber-600" />,
      bg: "bg-amber-50",
    },
    {
      label: "In Progress",
      value: summary.in_progress,
      icon: <Loader2 className="h-5 w-5 text-orange-600" />,
      bg: "bg-orange-50",
    },
    {
      label: "Resolved",
      value: summary.resolved,
      icon: <CheckCircle2 className="h-5 w-5 text-emerald-600" />,
      bg: "bg-emerald-50",
    },
  ];

  return (
    <Layout>
      <div className="page-container space-y-8">
        {/* Header */}
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Citizen Dashboard</h1>
            <p className="mt-1 text-sm text-gray-500">
              Track your submitted grievances and view real-time status updates.
            </p>
          </div>
          <Link to="/submit" className="btn-primary gap-2">
            <FilePlus className="h-4 w-4" />
            Submit New Complaint
          </Link>
        </div>

        {/* Summary Cards */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {summaryCards.map((card) => (
            <div key={card.label} className="card flex items-center gap-4">
              <div className={`flex h-12 w-12 items-center justify-center rounded-xl ${card.bg}`}>
                {card.icon}
              </div>
              <div>
                <p className="text-sm font-medium text-gray-500">{card.label}</p>
                <p className="text-2xl font-bold text-gray-900">{card.value}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Filters */}
        <div className="card">
          <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <h2 className="text-lg font-semibold text-gray-900">My Grievances</h2>
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
              <form onSubmit={handleSearch} className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search reference or title…"
                  className="input-field pl-9 sm:w-64"
                />
              </form>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="input-field sm:w-44"
                aria-label="Filter by status"
              >
                <option value="">All Statuses</option>
                <option value="submitted">Submitted</option>
                <option value="assigned">Assigned</option>
                <option value="under_review">Under Review</option>
                <option value="in_progress">In Progress</option>
                <option value="resolved">Resolved</option>
                <option value="reopened">Reopened</option>
                <option value="rejected">Rejected</option>
              </select>
            </div>
          </div>

          {error && (
            <div className="mb-4 flex items-center justify-between rounded-lg bg-red-50 p-4 text-sm text-red-700">
              <span className="flex items-center gap-2">
                <AlertCircle className="h-4 w-4" />
                {error}
              </span>
              <button onClick={loadData} className="font-semibold underline">
                Retry
              </button>
            </div>
          )}

          {loading ? (
            <div className="py-12">
              <LoadingSpinner size="md" />
            </div>
          ) : complaints.length === 0 ? (
            <EmptyState
              title="No complaints found"
              description="You haven't submitted any grievances matching these filters yet."
              action={
                <Link to="/submit" className="btn-primary gap-2">
                  <FilePlus className="h-4 w-4" />
                  Submit Your First Complaint
                </Link>
              }
            />
          ) : (
            <div className="divide-y divide-gray-100">
              {complaints.map((c) => (
                <Link
                  key={c.id}
                  to={`/complaints/${c.id}`}
                  className="flex flex-col justify-between gap-3 py-4 transition-colors hover:bg-gray-50/70 sm:flex-row sm:items-center sm:px-2"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-indigo-600">
                        {c.reference_id}
                      </span>
                      <StatusBadge status={c.status} />
                      <PriorityBadge priority={c.priority} />
                    </div>
                    <h3 className="font-medium text-gray-900">{c.title}</h3>
                    <div className="flex flex-wrap items-center gap-4 text-xs text-gray-500">
                      <span>{CATEGORY_LABELS[c.category || ""] || c.category || "Pending"}</span>
                      {c.location_text && (
                        <span className="inline-flex items-center gap-1">
                          <MapPin className="h-3.5 w-3.5" />
                          {c.location_text}
                        </span>
                      )}
                      <span>Submitted {new Date(c.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1 text-sm font-medium text-indigo-600">
                    View Details
                    <ArrowRight className="h-4 w-4" />
                  </span>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}
