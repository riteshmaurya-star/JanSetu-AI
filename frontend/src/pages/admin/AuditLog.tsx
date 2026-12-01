import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Shield, AlertCircle } from "lucide-react";
import { Layout } from "@/components/Layout";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { EmptyState } from "@/components/EmptyState";
import { adminAPI } from "@/services/api";
import type { AuditLog } from "@/types";

export default function AuditLogPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [skip, setSkip] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const limit = 25;

  const loadLogs = async (offset: number) => {
    setLoading(true);
    setError("");
    try {
      const data = await adminAPI.getAuditLogs({ skip: offset, limit });
      setLogs(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load audit logs.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs(skip);
  }, [skip]);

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

        <div className="flex items-center gap-2">
          <Shield className="h-6 w-6 text-indigo-600" />
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Security Audit Log</h1>
            <p className="text-sm text-gray-500">
              Redacted trail of authentication, assignment, status, and administrative events.
            </p>
          </div>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-lg bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle className="h-4 w-4" />
            {error}
          </div>
        )}

        <div className="card overflow-x-auto">
          {loading ? (
            <div className="py-12">
              <LoadingSpinner />
            </div>
          ) : logs.length === 0 ? (
            <EmptyState title="No audit events" description="System activity will appear here." />
          ) : (
            <>
              <table className="min-w-full divide-y divide-gray-200 text-sm">
                <thead>
                  <tr className="text-left text-xs font-semibold uppercase tracking-wider text-gray-500">
                    <th className="px-4 py-3">Timestamp</th>
                    <th className="px-4 py-3">Action</th>
                    <th className="px-4 py-3">Resource</th>
                    <th className="px-4 py-3">Actor (Redacted)</th>
                    <th className="px-4 py-3">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {logs.map((log) => (
                    <tr key={log.id} className="hover:bg-gray-50">
                      <td className="whitespace-nowrap px-4 py-3 text-xs text-gray-500">
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-semibold text-indigo-700">
                        {log.action}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-xs text-gray-700">
                        {log.resource_type}: {log.resource_id.slice(0, 8)}…
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-xs text-gray-600">
                        {log.actor_label || log.actor_id.slice(0, 8)}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-gray-500">
                        {log.details || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div className="mt-4 flex items-center justify-between border-t border-gray-100 pt-4">
                <button
                  type="button"
                  onClick={() => setSkip(Math.max(0, skip - limit))}
                  disabled={skip === 0}
                  className="btn-secondary text-xs"
                >
                  Previous
                </button>
                <span className="text-xs text-gray-500">
                  Showing {skip + 1} – {skip + logs.length}
                </span>
                <button
                  type="button"
                  onClick={() => setSkip(skip + limit)}
                  disabled={logs.length < limit}
                  className="btn-secondary text-xs"
                >
                  Next
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </Layout>
  );
}
