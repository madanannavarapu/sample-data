"use client";
import { useState, useEffect } from "react";

export default function TenantRequirementsPage() {
  const [rows, setRows] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [city, setCity] = useState("");
  const [bhk, setBhk] = useState("");
  const [gender, setGender] = useState("");

  const load = async () => {
    setLoading(true);
    const token = localStorage.getItem("crm_token");
    const params = new URLSearchParams();
    if (city) params.set("city", city);
    if (bhk) params.set("bhk", bhk);
    if (gender) params.set("gender", gender);
    const res = await fetch(`/api/tenant-requirements?${params}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await res.json();
    setRows(data.items);
    setTotal(data.total);
    setLoading(false);
  };

  useEffect(() => { load(); }, [city, bhk, gender]);

  return (
    <div className="max-w-7xl">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold">Tenant Demand</h1>
        <div className="text-sm text-gray-500">{total} requirements (last 14 days)</div>
      </div>
      <div className="flex flex-wrap gap-2 mb-4">
        <select value={city} onChange={(e) => setCity(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All cities</option>
          <option value="bangalore">Bangalore</option>
          <option value="pune">Pune</option>
          <option value="delhi">Delhi</option>
        </select>
        <select value={bhk} onChange={(e) => setBhk(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All BHK</option>
          {["1RK", "1BHK", "2BHK", "3BHK", "4BHK"].map((b) => <option key={b} value={b}>{b}</option>)}
        </select>
        <select value={gender} onChange={(e) => setGender(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All genders</option>
          <option value="female">Female</option>
          <option value="male">Male</option>
          <option value="any">Any</option>
          <option value="couple">Couple</option>
          <option value="family">Family</option>
        </select>
      </div>
      <div className="bg-white rounded shadow overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-left text-gray-600">
            <tr>
              <th className="px-3 py-2">City</th>
              <th className="px-3 py-2">Area</th>
              <th className="px-3 py-2">BHK</th>
              <th className="px-3 py-2">Budget</th>
              <th className="px-3 py-2">For</th>
              <th className="px-3 py-2">Phone</th>
              <th className="px-3 py-2">Posted</th>
              <th className="px-3 py-2">Source</th>
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={8} className="px-3 py-6 text-center text-gray-400">Loading…</td></tr>}
            {!loading && rows.length === 0 && <tr><td colSpan={8} className="px-3 py-6 text-center text-gray-400">No requirements match.</td></tr>}
            {!loading && rows.map((r: any) => (
              <tr key={r.id} className="border-t hover:bg-gray-50" title={r.raw_text}>
                <td className="px-3 py-2 capitalize">{r.city}</td>
                <td className="px-3 py-2">{r.locality}</td>
                <td className="px-3 py-2">{r.bhk || "—"}</td>
                <td className="px-3 py-2">{r.budget ? `₹${r.budget.toLocaleString("en-IN")}` : "—"}</td>
                <td className="px-3 py-2">{r.gender_pref}</td>
                <td className="px-3 py-2 font-mono text-xs">{r.phone || "—"}</td>
                <td className="px-3 py-2 text-gray-500">{r.posted_at ? new Date(r.posted_at).toLocaleDateString() : "—"}</td>
                <td className="px-3 py-2 text-xs">{r.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
