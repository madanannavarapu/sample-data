"use client";
import { useState, useEffect } from "react";
import { fetchActivities } from "@/lib/api";

const TYPE_ICONS: Record<string, string> = { call: "\u{1F4DE}", email: "\u{2709}", note: "\u{1F4DD}", meeting: "\u{1F4C5}", status_change: "\u{21BB}" };

export default function ActivitiesPage() {
  const [activities, setActivities] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [typeFilter, setTypeFilter] = useState("");

  useEffect(() => {
    setLoading(true);
    const params: Record<string, string> = {};
    if (typeFilter) params.activity_type = typeFilter;
    fetchActivities(params).then((a) => { setActivities(a); setLoading(false); });
  }, [typeFilter]);

  return (
    <div className="max-w-4xl">
      <h1 className="text-2xl font-bold mb-4">Activity Timeline</h1>
      <div className="mb-4">
        <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="border rounded px-3 py-2 text-sm bg-white">
          <option value="">All Types</option>
          {["call", "email", "note", "meeting", "status_change"].map((t) => (
            <option key={t} value={t}>{t.replace("_", " ")}</option>
          ))}
        </select>
      </div>
      {loading ? (
        <p className="text-gray-500">Loading...</p>
      ) : activities.length === 0 ? (
        <p className="text-gray-500">No activities found.</p>
      ) : (
        <div className="space-y-3">
          {activities.map((a) => (
            <div key={a.id} className="bg-white p-4 rounded shadow flex gap-3">
              <span className="text-2xl">{TYPE_ICONS[a.activity_type] || "\u{1F4CB}"}</span>
              <div className="flex-1">
                <p className="font-medium text-sm">{a.title}</p>
                {a.description && <p className="text-sm text-gray-500">{a.description}</p>}
                <p className="text-xs text-gray-400 mt-1">
                  {a.activity_type.replace("_", " ")}
                  {a.lead_id ? ` \u00B7 Lead #${a.lead_id}` : ""}
                  {a.customer_id ? ` \u00B7 Customer #${a.customer_id}` : ""}
                  {" \u00B7 "}
                  {new Date(a.created_at).toLocaleString()}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
