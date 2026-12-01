import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, CheckCircle2, AlertCircle, UserCheck } from "lucide-react";
import { Layout } from "@/components/Layout";
import { StatusBadge } from "@/components/StatusBadge";
import { PriorityBadge } from "@/components/PriorityBadge";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { EmptyState } from "@/components/EmptyState";
import { adminAPI, complaintsAPI } from "@/services/api";
import {
  CATEGORY_LABELS,
  type Complaint,
  type Department,
  type OfficerProfile,
} from "@/types";

export default function AssignComplaint() {
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [officers, setOfficers] = useState<OfficerProfile[]>([]);
  const [selectedDept, setSelectedDept] = useState<Record<string, string>>({});
  const [selectedOfficer, setSelectedOfficer] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [assigningId, setAssigningId] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [c, d, o] = await Promise.all([
        complaintsAPI.list({ limit: 100 }),
        adminAPI.getDepartments(),
        adminAPI.getOfficers(),
      ]);
      setComplaints(c);
      setDepartments(d);
      setOfficers(o);

      const deptDefaults: Record<string, string> = {};
      const officerDefaults: Record<string, string> = {};
      c.forEach((item) => {
        deptDefaults[item.id] = item.assigned_department_id || (d[0]?.id ?? "");
        officerDefaults[item.id] = item.assigned_officer_id || "";
      });
      setSelectedDept(deptDefaults);
      setSelectedOfficer(officerDefaults);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load assignments.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleAssign = async (complaintId: string) => {
    const deptId = selectedDept[complaintId];
    if (!deptId) return;
    setAssigningId(complaintId);
    setMessage("");
    setError("");

    try {
      await complaintsAPI.assign(complaintId, {
        department_id: deptId,
        officer_id: selectedOfficer[complaintId] || undefined,
      });
      setMessage("Complaint assigned successfully.");
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Assignment failed.");
    } finally {
      setAssigningId(null);
    }
  };

  return (
    <Layout>
      <div className="page-container space-y-6">
        <Link
          to="/admin"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-gray-600 hover:text-indigo-600"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Admin Overview
        </Link>

        <div>
          <h1 className="text-2xl font-bold text-gray-900">Assign & Route Grievances</h1>
          <p className="mt-1 text-sm text-gray-500">
            Assign complaints to civic departments and individual officers.
          </p>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-lg bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle className="h-4 w-4" />
            {error}
          </div>
        )}
        {message && (
          <div className="flex items-center gap-2 rounded-lg bg-emerald-50 p-4 text-sm text-emerald-700">
            <CheckCircle2 className="h-4 w-4" />
            {message}
          </div>
        )}

        <div className="card">
          {loading ? (
            <div className="py-12">
              <LoadingSpinner />
            </div>
          ) : complaints.length === 0 ? (
            <EmptyState
              title="No complaints to assign"
              description="Submitted grievances will appear here for department routing."
            />
          ) : (
            <div className="divide-y divide-gray-100">
              {complaints.map((c) => (
                <div
                  key={c.id}
                  className="flex flex-col justify-between gap-4 py-4 lg:flex-row lg:items-center"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        to={`/complaints/${c.id}`}
                        className="font-mono text-xs font-semibold text-indigo-600 hover:underline"
                      >
                        {c.reference_id}
                      </Link>
                      <StatusBadge status={c.status} />
                      <PriorityBadge priority={c.priority} />
                    </div>
                    <p className="font-medium text-gray-900">{c.title}</p>
                    <p className="text-xs text-gray-500">
                      Category: {CATEGORY_LABELS[c.category || ""] || c.category || "Unknown"} •
                      Current: {c.assigned_department_name || "Unassigned"}
                      {c.assigned_officer_name ? ` (${c.assigned_officer_name})` : ""}
                    </p>
                  </div>

                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
                    <select
                      value={selectedDept[c.id] || ""}
                      onChange={(e) =>
                        setSelectedDept((prev) => ({ ...prev, [c.id]: e.target.value }))
                      }
                      className="input-field sm:w-48"
                      aria-label="Select department"
                    >
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.name}
                        </option>
                      ))}
                    </select>

                    <select
                      value={selectedOfficer[c.id] || ""}
                      onChange={(e) =>
                        setSelectedOfficer((prev) => ({ ...prev, [c.id]: e.target.value }))
                      }
                      className="input-field sm:w-48"
                      aria-label="Select officer"
                    >
                      <option value="">Department Queue (Any Officer)</option>
                      {officers.map((o) => (
                        <option key={o.user_id} value={o.user_id}>
                          {o.user?.display_name || o.user_id} ({o.department?.name})
                        </option>
                      ))}
                    </select>

                    <button
                      type="button"
                      onClick={() => handleAssign(c.id)}
                      disabled={assigningId === c.id}
                      className="btn-primary gap-1.5 whitespace-nowrap text-sm"
                    >
                      <UserCheck className="h-4 w-4" />
                      {assigningId === c.id ? "Assigning…" : "Assign"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}
