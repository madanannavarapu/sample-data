"use client";
import { useState, useEffect } from "react";
import { fetchDashboardStats } from "@/lib/api";
import Link from "next/link";

const STATUS_COLORS: Record<string, string> = {
  new: "bg-blue-500", contacted: "bg-yellow-500", qualified: "bg-purple-500",
  proposal: "bg-orange-500", won: "bg-green-500", lost: "bg-red-500",
};

export default function Home() {
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardStats()
      .then(setStats)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="max-w-5xl">
      <h1 className="text-2xl font-bold mb-4">Customer Lifecycle CRM</h1>
      <p className="mb-6 text-gray-600">Manage your leads, convert them to customers, and track every interaction.</p>

      {loading ? (
        <p className="text-gray-500 mb-6">Loading stats...</p>
      ) : stats ? (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
            <div className="bg-white rounded-lg shadow p-4">
              <p className="text-2xl font-bold">{stats.total_leads}</p>
              <p className="text-sm text-gray-500">Total Leads</p>
            </div>
            <div className="bg-white rounded-lg shadow p-4">
              <p className="text-2xl font-bold">{stats.total_customers}</p>
              <p className="text-sm text-gray-500">Customers</p>
            </div>
            <div className="bg-white rounded-lg shadow p-4">
              <p className="text-2xl font-bold">{stats.active_leads}</p>
              <p className="text-sm text-gray-500">Active Leads</p>
            </div>
            <div className="bg-white rounded-lg shadow p-4">
              <p className="text-2xl font-bold">{stats.conversion_rate}%</p>
              <p className="text-sm text-gray-500">Conversion Rate</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-6">
            <div className="bg-white rounded-lg shadow p-4">
              <h3 className="font-semibold mb-3 text-sm">Leads by Status</h3>
              {Object.entries(stats.leads_by_status).length === 0 ? (
                <p className="text-xs text-gray-400">No leads yet</p>
              ) : (
                <div className="space-y-2">
                  {Object.entries(stats.leads_by_status).map(([s, c]) => (
                    <div key={s} className="flex items-center gap-2 text-sm">
                      <span className={`w-2.5 h-2.5 rounded-full ${STATUS_COLORS[s] || "bg-gray-400"}`} />
                      <span className="capitalize flex-1">{s}</span>
                      <span className="font-semibold">{String(c)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <div className="bg-white rounded-lg shadow p-4">
              <h3 className="font-semibold mb-3 text-sm">Recent Activities</h3>
              {stats.recent_activities.length === 0 ? (
                <p className="text-xs text-gray-400">No activities yet</p>
              ) : (
                <div className="space-y-2">
                  {stats.recent_activities.map((a: any) => (
                    <div key={a.id} className="text-sm">
                      <span className="text-gray-800">{a.title}</span>
                      <span className="text-gray-400 ml-2 text-xs">
                        {a.created_at ? new Date(a.created_at).toLocaleDateString() : ""}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      ) : null}

      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <Link href="/leads" className="block p-6 bg-white rounded-lg shadow hover:shadow-md transition-shadow">
          <h2 className="font-semibold text-lg mb-1">Leads</h2>
          <p className="text-sm text-gray-500">Manage potential customers</p>
        </Link>
        <Link href="/customers" className="block p-6 bg-white rounded-lg shadow hover:shadow-md transition-shadow">
          <h2 className="font-semibold text-lg mb-1">Customers</h2>
          <p className="text-sm text-gray-500">View converted customers</p>
        </Link>
        <Link href="/activities" className="block p-6 bg-white rounded-lg shadow hover:shadow-md transition-shadow">
          <h2 className="font-semibold text-lg mb-1">Activities</h2>
          <p className="text-sm text-gray-500">Timeline of all interactions</p>
        </Link>
        <Link href="/tenant-requirements" className="block p-6 bg-white rounded-lg shadow hover:shadow-md transition-shadow">
          <h2 className="font-semibold text-lg mb-1">Tenant Demand</h2>
          <p className="text-sm text-gray-500">Fresh tenant requirements (14d)</p>
        </Link>
      </div>
    </div>
  );
}
