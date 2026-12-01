import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  BarChart3,
  Building2,
  ClipboardList,
  Shield,
  Users,
  Plus,
  ArrowRight,
  AlertCircle,
  CheckCircle2,
} from "lucide-react";
import { Layout } from "@/components/Layout";
import { StatusBadge } from "@/components/StatusBadge";
import { PriorityBadge } from "@/components/PriorityBadge";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { adminAPI, complaintsAPI } from "@/services/api";
import {
  CATEGORY_LABELS,
  type Complaint,
  type Department,
  type Metrics,
  type OfficerProfile,
} from "@/types";

export default function AdminDashboard() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [recentComplaints, setRecentComplaints] = useState<Complaint[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [officers, setOfficers] = useState<OfficerProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Department form
  const [deptName, setDeptName] = useState("");
  const [deptDesc, setDeptDesc] = useState("");
  const [deptMsg, setDeptMsg] = useState("");

  // Officer form
  const [offName, setOffName] = useState("");
  const [offEmail, setOffEmail] = useState("");
  const [offPass, setOffPass] = useState("");
  const [offDept, setOffDept] = useState("");
  const [offDesig, setOffDesig] = useState("");
  const [offMsg, setOffMsg] = useState("");
  const [mgmtError, setMgmtError] = useState("");

  const loadAll = async () => {
    setLoading(true);
    setError("");
    try {
      const [m, c, d, o] = await Promise.all([
        adminAPI.getMetrics(),
        complaintsAPI.list({ limit: 8 }),
        adminAPI.getDepartments(),
        adminAPI.getOfficers(),
      ]);
      setMetrics(m);
      setRecentComplaints(c);
      setDepartments(d);
      setOfficers(o);
      if (d.length > 0 && !offDept) {
        setOffDept(d[0].id);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load admin overview.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCreateDept = async (e: FormEvent) => {
    e.preventDefault();
    setMgmtError("");
    setDeptMsg("");
    try {
      await adminAPI.createDepartment({
        name: deptName.trim(),
        description: deptDesc.trim() || undefined,
      });
      setDeptName("");
      setDeptDesc("");
      setDeptMsg("Department added.");
      await loadAll();
    } catch (err: unknown) {
      setMgmtError(err instanceof Error ? err.message : "Failed to add department.");
    }
  };

  const handleCreateOfficer = async (e: FormEvent) => {
    e.preventDefault();
    setMgmtError("");
    setOffMsg("");
    try {
      await adminAPI.createOfficer({
        display_name: offName.trim(),
        email: offEmail.trim(),
        password: offPass,
        department_id: offDept,
        designation: offDesig.trim() || undefined,
      });
      setOffName("");
      setOffEmail("");
      setOffPass("");
      setOffDesig("");
      setOffMsg("Officer account created.");
      await loadAll();
    } catch (err: unknown) {
      setMgmtError(err instanceof Error ? err.message : "Failed to create officer.");
    }
  };

  const renderBarList = (title: string, data: Record<string, number>, total: number, labelMap?: Record<string, string>) => {
    const entries = Object.entries(data);
    return (
      <div className="card space-y-4">
        <h3 className="flex items-center gap-2 text-base font-semibold text-gray-900">
          <BarChart3 className="h-4 w-4 text-indigo-600" />
          {title}
        </h3>
        {entries.length === 0 ? (
          <p className="text-sm text-gray-500">No data recorded yet.</p>
        ) : (
          <div className="space-y-3">
            {entries.map(([key, count]) => {
              const pct = total > 0 ? Math.round((count / total) * 100) : 0;
              return (
                <div key={key} className="space-y-1">
                  <div className="flex justify-between text-xs font-medium text-gray-700">
                    <span>{labelMap?.[key] || key.replace(/_/g, " ")}</span>
                    <span>
                      {count} ({pct}%)
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-gray-100">
                    <div
                      className="h-full rounded-full bg-indigo-600 transition-all"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    );
  };

  return (
    <Layout>
      <div className="page-container space-y-8">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Administration Portal</h1>
            <p className="mt-1 text-sm text-gray-500">
              System-wide metrics, complaint routing, department management, and audit logs.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to="/admin/assign" className="btn-primary gap-2 text-sm">
              <ClipboardList className="h-4 w-4" />
              Assign Complaints
            </Link>
            <Link to="/admin/audit" className="btn-secondary gap-2 text-sm">
              <Shield className="h-4 w-4" />
              Audit Logs
            </Link>
          </div>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-lg bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle className="h-4 w-4" />
            {error}
          </div>
        )}

        {loading || !metrics ? (
          <div className="py-16">
            <LoadingSpinner size="lg" />
          </div>
        ) : (
          <>
            {/* Top KPI Cards */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="card">
                <p className="text-sm font-medium text-gray-500">Total Grievances</p>
                <p className="mt-1 text-3xl font-bold text-gray-900">{metrics.total}</p>
              </div>
              <div className="card">
                <p className="text-sm font-medium text-gray-500">Unassigned / Submitted</p>
                <p className="mt-1 text-3xl font-bold text-amber-600">
                  {metrics.by_status["submitted"] || 0}
                </p>
              </div>
              <div className="card">
                <p className="text-sm font-medium text-gray-500">Resolved</p>
                <p className="mt-1 text-3xl font-bold text-emerald-600">
                  {metrics.by_status["resolved"] || 0}
                </p>
              </div>
              <div className="card">
                <p className="text-sm font-medium text-gray-500">Active Departments / Officers</p>
                <p className="mt-1 text-3xl font-bold text-indigo-600">
                  {departments.length} / {officers.length}
                </p>
              </div>
            </div>

            {/* Breakdowns */}
            <div className="grid gap-6 lg:grid-cols-3">
              {renderBarList("By Status", metrics.by_status, metrics.total)}
              {renderBarList("By Category", metrics.by_category, metrics.total, CATEGORY_LABELS)}
              {renderBarList("By Department", metrics.by_department, metrics.total)}
            </div>

            {/* Recent Complaints */}
            <div className="card space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold text-gray-900">Recent Grievances</h2>
                <Link
                  to="/admin/assign"
                  className="inline-flex items-center gap-1 text-sm font-medium text-indigo-600 hover:underline"
                >
                  Manage Assignments
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>

              {recentComplaints.length === 0 ? (
                <p className="text-sm text-gray-500">No complaints submitted yet.</p>
              ) : (
                <div className="divide-y divide-gray-100">
                  {recentComplaints.map((c) => (
                    <Link
                      key={c.id}
                      to={`/complaints/${c.id}`}
                      className="flex flex-col justify-between gap-2 py-3 hover:bg-gray-50 sm:flex-row sm:items-center sm:px-2"
                    >
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-xs font-semibold text-indigo-600">
                            {c.reference_id}
                          </span>
                          <StatusBadge status={c.status} />
                          <PriorityBadge priority={c.priority} />
                        </div>
                        <p className="mt-0.5 text-sm font-medium text-gray-900">{c.title}</p>
                      </div>
                      <span className="text-xs text-gray-500">
                        {c.assigned_department_name || "Unassigned"}
                      </span>
                    </Link>
                  ))}
                </div>
              )}
            </div>

            {/* Department & Officer Management */}
            {mgmtError && (
              <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{mgmtError}</div>
            )}

            <div className="grid gap-6 lg:grid-cols-2">
              {/* Departments */}
              <div className="card space-y-4">
                <h2 className="flex items-center gap-2 text-lg font-semibold text-gray-900">
                  <Building2 className="h-5 w-5 text-indigo-600" />
                  Departments ({departments.length})
                </h2>
                {deptMsg && (
                  <div className="flex items-center gap-2 rounded-lg bg-emerald-50 p-2.5 text-xs text-emerald-700">
                    <CheckCircle2 className="h-4 w-4" />
                    {deptMsg}
                  </div>
                )}
                <ul className="max-h-48 space-y-2 overflow-y-auto text-sm">
                  {departments.map((d) => (
                    <li key={d.id} className="rounded-lg bg-gray-50 px-3 py-2">
                      <p className="font-medium text-gray-900">{d.name}</p>
                      {d.description && <p className="text-xs text-gray-500">{d.description}</p>}
                    </li>
                  ))}
                </ul>

                <form onSubmit={handleCreateDept} className="space-y-3 border-t border-gray-100 pt-4">
                  <p className="text-xs font-semibold uppercase text-gray-500">Add Department</p>
                  <input
                    type="text"
                    required
                    value={deptName}
                    onChange={(e) => setDeptName(e.target.value)}
                    placeholder="Department name"
                    className="input-field"
                  />
                  <input
                    type="text"
                    value={deptDesc}
                    onChange={(e) => setDeptDesc(e.target.value)}
                    placeholder="Description (optional)"
                    className="input-field"
                  />
                  <button type="submit" className="btn-secondary w-full gap-1.5 text-sm">
                    <Plus className="h-4 w-4" />
                    Add Department
                  </button>
                </form>
              </div>

              {/* Officers */}
              <div className="card space-y-4">
                <h2 className="flex items-center gap-2 text-lg font-semibold text-gray-900">
                  <Users className="h-5 w-5 text-indigo-600" />
                  Officers ({officers.length})
                </h2>
                {offMsg && (
                  <div className="flex items-center gap-2 rounded-lg bg-emerald-50 p-2.5 text-xs text-emerald-700">
                    <CheckCircle2 className="h-4 w-4" />
                    {offMsg}
                  </div>
                )}
                <ul className="max-h-48 space-y-2 overflow-y-auto text-sm">
                  {officers.map((o) => (
                    <li key={o.id} className="rounded-lg bg-gray-50 px-3 py-2">
                      <p className="font-medium text-gray-900">
                        {o.user?.display_name || "Officer"}{" "}
                        <span className="text-xs text-gray-500">({o.user?.email})</span>
                      </p>
                      <p className="text-xs text-indigo-600">
                        {o.department?.name || "Department"} • {o.designation || "Officer"}
                      </p>
                    </li>
                  ))}
                </ul>

                <form
                  onSubmit={handleCreateOfficer}
                  className="space-y-3 border-t border-gray-100 pt-4"
                >
                  <p className="text-xs font-semibold uppercase text-gray-500">Create Officer</p>
                  <div className="grid gap-2 sm:grid-cols-2">
                    <input
                      type="text"
                      required
                      value={offName}
                      onChange={(e) => setOffName(e.target.value)}
                      placeholder="Officer name"
                      className="input-field"
                    />
                    <input
                      type="email"
                      required
                      value={offEmail}
                      onChange={(e) => setOffEmail(e.target.value)}
                      placeholder="Email"
                      className="input-field"
                    />
                  </div>
                  <div className="grid gap-2 sm:grid-cols-2">
                    <input
                      type="password"
                      required
                      minLength={8}
                      value={offPass}
                      onChange={(e) => setOffPass(e.target.value)}
                      placeholder="Temp password (min 8)"
                      className="input-field"
                    />
                    <select
                      required
                      value={offDept}
                      onChange={(e) => setOffDept(e.target.value)}
                      className="input-field"
                    >
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <input
                    type="text"
                    value={offDesig}
                    onChange={(e) => setOffDesig(e.target.value)}
                    placeholder="Designation (optional)"
                    className="input-field"
                  />
                  <button type="submit" className="btn-secondary w-full gap-1.5 text-sm">
                    <Plus className="h-4 w-4" />
                    Add Officer
                  </button>
                </form>
              </div>
            </div>
          </>
        )}
      </div>
    </Layout>
  );
}
