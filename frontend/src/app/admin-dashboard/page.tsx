"use client";

import React, { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiRequest } from "@/lib/api/client";
import { 
  TrendingUp, 
  ShieldAlert, 
  Activity, 
  CheckCircle2, 
  ArrowDownToLine, 
  Check, 
  X, 
  FileText
} from "lucide-react";
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  Cell, 
  PieChart, 
  Pie 
} from "recharts";

interface Metrics {
  total_outstanding_portfolio_principal: number;
  par_30_pct: number;
  par_90_pct: number;
  collection_rate_pct: number;
}

interface Application {
  id: string;
  borrower_phone?: string;
  amount: string;
  term_months: number;
  status: string;
  applied_at: string;
}

export default function AdminDashboard() {
  const queryClient = useQueryClient();
  const [isMounted, setIsMounted] = useState(false);

  // Avoid hydration mismatch error in Next.js App Router for dynamic SVGs
  useEffect(() => {
    setIsMounted(true);
  }, []);

  // ── Query Fetching Loops ─────────────────────────────────────────────
  const { data: metrics, isLoading: metricsLoading } = useQuery<Metrics>({
    queryKey: ["executiveMetrics"],
    queryFn: () => apiRequest("/loans/analytics/executive-metrics/").then(res => res.data),
  });

  const { data: applications = [], isLoading: appsLoading } = useQuery<Application[]>({
    queryKey: ["loanApplications"],
    queryFn: () => apiRequest("/loans/applications/").then(res => {
      if (res && !res.status) return res;
      return [];
    }),
  });

  // ── Underwriting Actions ──────────────────────────────────────────────
  const decisionMutation = useMutation({
    mutationFn: async ({ id, decision }: { id: string; decision: "approve" | "reject" }) => {
      return apiRequest(`/loans/applications/${id}/${decision}/`, {
        method: "POST",
        body: decision === "reject" ? JSON.stringify({ reason: "Underwriting policy rejection." }) : undefined
      });
    },
    onSuccess: (res) => {
      if (res?.status !== "error") {
        queryClient.invalidateQueries({ queryKey: ["executiveMetrics"] });
        queryClient.invalidateQueries({ queryKey: ["loanApplications"] });
      }
    }
  });

  const riskChartData = metrics ? [
    { name: "Healthy Portfolio", value: Math.max(0, 100 - (metrics.par_30_pct + metrics.par_90_pct)), color: "#10b981" },
    { name: "PAR 30 (Warning)", value: metrics.par_30_pct, color: "#f59e0b" },
    { name: "PAR 90 (Critical)", value: metrics.par_90_pct, color: "#ef4444" },
  ] : [];

  const collectionChartData = metrics ? [
    { name: "Collected", value: metrics.collection_rate_pct, color: "#10b981" },
    { name: "Outstanding", value: Math.max(0, 100 - metrics.collection_rate_pct), color: "#e2e8f0" }
  ] : [];

  if (metricsLoading || appsLoading) {
    return (
      <div className="flex h-screen w-full flex-col items-center justify-center space-y-4 bg-slate-50">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-blue-600 border-t-transparent"></div>
        <p className="text-sm font-medium text-slate-500">Syncing database parameters...</p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 space-y-8">
      {/* Title block with PDF/CSV export triggers */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-6">
        <div>
          <h1 className="text-3xl font-black text-slate-900 tracking-tight">👔 Underwriter Command Room</h1>
          <p className="text-slate-500 text-sm mt-1">Review live portfolio risk distributions and process application queues</p>
        </div>
        <div>
          <a
            href="/api/loans/analytics/export-csv/"
            download
            className="inline-flex items-center gap-2 px-4 py-2 bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 text-sm font-semibold rounded-lg shadow-sm transition"
          >
            <ArrowDownToLine className="h-4 w-4" />
            Export Portfolio CSV
          </a>
        </div>
      </div>

      {/* Analytical KPI Cards Grid */}
      {metrics && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm flex items-center gap-4">
            <div className="p-3 bg-emerald-50 text-emerald-600 rounded-lg">
              <Activity className="h-6 w-6" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Active Portfolio</span>
              <p className="text-xl font-black text-slate-800 mt-1">KES {metrics.total_outstanding_portfolio_principal.toLocaleString()}</p>
            </div>
          </div>

          <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm flex items-center gap-4">
            <div className="p-3 bg-amber-50 text-amber-600 rounded-lg">
              <ShieldAlert className="h-6 w-6" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">PAR 30 Days</span>
              <p className="text-xl font-black text-slate-800 mt-1">{metrics.par_30_pct}%</p>
            </div>
          </div>

          <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm flex items-center gap-4">
            <div className="p-3 bg-rose-50 text-rose-600 rounded-lg">
              <ShieldAlert className="h-6 w-6" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">PAR 90 Days</span>
              <p className="text-xl font-black text-slate-800 mt-1">{metrics.par_90_pct}%</p>
            </div>
          </div>

          <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm flex items-center gap-4">
            <div className="p-3 bg-blue-50 text-blue-600 rounded-lg">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Collection Rate</span>
              <p className="text-xl font-black text-slate-800 mt-1">{metrics.collection_rate_pct}%</p>
            </div>
          </div>
        </div>
      )}

      {/* Recharts Data Displays */}
      {metrics && isMounted && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Risk chart */}
          <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm col-span-2">
            <h3 className="text-md font-bold text-slate-800 mb-4">Portfolio Risk Quality Index</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={riskChartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                  <YAxis stroke="#94a3b8" fontSize={12} />
                  <Tooltip cursor={{ fill: '#f1f5f9' }} />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                    {riskChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Efficiency Gauge Card */}
          <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm flex flex-col justify-between">
            <h3 className="text-md font-bold text-slate-800 mb-2">Collection Efficiency</h3>
            <div className="h-44 relative flex items-center justify-center">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={collectionChartData}
                    innerRadius={60}
                    outerRadius={75}
                    paddingAngle={3}
                    dataKey="value"
                  >
                    {collectionChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                </PieChart>
              </ResponsiveContainer>
              <div className="absolute text-center">
                <p className="text-3xl font-black text-slate-800">{metrics.collection_rate_pct}%</p>
                <p className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-0.5">Efficiency Rate</p>
              </div>
            </div>
            <div className="space-y-2 border-t border-slate-100 pt-4 text-xs">
              <div className="flex justify-between items-center text-slate-600">
                <span className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-emerald-500"></span>
                  Collected Installments
                </span>
                <span className="font-bold">{metrics.collection_rate_pct}%</span>
              </div>
              <div className="flex justify-between items-center text-slate-600">
                <span className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-slate-200"></span>
                  Outstanding Principal
                </span>
                <span className="font-bold">{(100 - metrics.collection_rate_pct).toFixed(2)}%</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Credit Underwriting Queue Pipeline */}
      <div className="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
        <div className="px-6 py-5 border-b border-slate-100 flex items-center gap-2">
          <FileText className="h-5 w-5 text-blue-600" />
          <h3 className="text-lg font-bold text-slate-900">Underwriting Request Pipeline</h3>
        </div>

        <div className="overflow-x-auto">
          {applications.length > 0 ? (
            <table className="min-w-full divide-y divide-slate-100 text-sm">
              <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-xs">
                <tr>
                  <th className="py-3 px-6 text-left">Reference UUID</th>
                  <th className="py-3 px-6 text-right">Requested Allocation</th>
                  <th className="py-3 px-6 text-right">Duration Limit</th>
                  <th className="py-3 px-6 text-center">Processing Status</th>
                  <th className="py-3 px-6 text-right">Operational Underwriting Decisions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {applications.map((app) => (
                  <tr key={app.id} className="hover:bg-slate-50 transition-colors">
                    <td className="py-4 px-6 font-mono text-xs text-slate-400">{app.id}</td>
                    <td className="py-4 px-6 text-right font-semibold text-slate-900">KES {Number(app.amount).toLocaleString()}</td>
                    <td className="py-4 px-6 text-right text-slate-500 font-medium">{app.term_months} Months</td>
                    <td className="py-4 px-6 text-center">
                      <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-bold rounded-full border capitalize ${
                        app.status === 'submitted' || app.status === 'under_review'
                          ? 'bg-amber-50 text-amber-700 border-amber-100'
                          : app.status === 'approved' || app.status === 'disbursed' || app.status === 'active'
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-100'
                          : app.status === 'closed'
                          ? 'bg-blue-50 text-blue-700 border-blue-100'
                          : app.status === 'overdue' || app.status === 'defaulted'
                          ? 'bg-rose-50 text-rose-700 border-rose-100'
                          : 'bg-slate-100 text-slate-700 border-slate-200'
                      }`}>
                        {(app.status === 'submitted' || app.status === 'under_review') && (
                          <span className="h-1.5 w-1.5 rounded-full bg-amber-500 animate-pulse"></span>
                        )}
                        {app.status}
                      </span>
                    </td>
                    <td className="py-4 px-6 text-right">
                      {app.status === 'submitted' ? (
                        <div className="inline-flex gap-2">
                          <button
                            onClick={() => decisionMutation.mutate({ id: app.id, decision: "approve" })}
                            disabled={decisionMutation.isPending}
                            className="inline-flex items-center gap-1 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-300 text-white text-xs font-bold rounded-lg transition"
                          >
                            <Check className="h-3.5 w-3.5" />
                            Approve Loan
                          </button>
                          <button
                            onClick={() => decisionMutation.mutate({ id: app.id, decision: "reject" })}
                            disabled={decisionMutation.isPending}
                            className="inline-flex items-center gap-1 px-3 py-1.5 bg-rose-50 hover:bg-rose-100 border border-rose-100 disabled:bg-slate-50 text-rose-700 text-xs font-bold rounded-lg transition"
                          >
                            <X className="h-3.5 w-3.5" />
                            Reject Proposal
                          </button>
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400 font-semibold italic">Processed</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="py-12 flex flex-col items-center justify-center text-slate-400 space-y-2">
              <CheckCircle2 className="h-10 w-10 text-slate-300" />
              <p className="text-sm">Workspace queue cleared! No active applications require underwriting action.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}