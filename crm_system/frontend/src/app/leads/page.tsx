"use client";
import { useState, useEffect } from "react";
import { fetchLeads, createLead, deleteLead } from "@/lib/api";
import Link from "next/link";

const STATUS_COLORS: Record<string, string> = {
  new: "bg-blue-100 text-blue-700",
  contacted: "bg-yellow-100 text-yellow-700",
  qualified: "bg-purple-100 text-purple-700",
  proposal: "bg-orange-100 text-orange-700",
  won: "bg-green-100 text-green-700",
  lost: "bg-red-100 text-red-700",
};

const PAGE_SIZE = 20;

export default function LeadsPage() {
  const [leads, setLeads] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", phone: "", company: "", source: "" });

  const load = async (p: number) => {
    setLoading(true);
    const params: Record<string, string> = {};
    if (statusFilter) params.status = statusFilter;
    if (search) params.search = search;
    params.skip = String((p - 1) * PAGE_SIZE);
    params.limit = String(PAGE_SIZE);
    setLeads(await fetchLeads(params));
    setLoading(false);
  };

  useEffect(() => { setPage(1); load(1); }, [statusFilter]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await createLead(form);
    setForm({ name: "", email: "", phone: "", company: "", source: "" });
    setShowForm(false);
    setPage(1); load(1);
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this lead?")) return;
    await deleteLead(id);
    load(page);
  };

  return (
    <div className="max-w-6xl">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold">Leads</h1>
        <button onClick={() => setShowForm(!showForm)} className="bg-gray-900 text-white px-4 py-2 rounded hover:bg-gray-700 text-sm">
          {showForm ? "Cancel" : "+ New Lead"}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="bg-white p-4 rounded shadow mb-4 grid grid-cols-1 sm:grid-cols-5 gap-3">
          <input placeholder="Name *" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="border rounded px-3 py-2 text-sm" />
          <input placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="border rounded px-3 py-2 text-sm" />
          <input placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="border rounded px-3 py-2 text-sm" />
          <input placeholder="Company" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} className="border rounded px-3 py-2 text-sm" />
          <input placeholder="Source" value={form.source} onChange={(e) => setForm({ ...form, source: e.target.value })} className="border rounded px-3 py-2 text-sm" />
          <button type="submit" className="bg-gray-900 text-white px-4 py-2 rounded text-sm sm:col-span-5">Create Lead</button>
        </form>
      )}

      <div className="flex gap-3 mb-4">
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="border rounded px-3 py-2 text-sm bg-white">
          <option value="">All Statuses</option>
          {["new", "contacted", "qualified", "proposal", "won", "lost"].map((s) => (
            <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
          ))}
        </select>
        <input placeholder="Search name..." value={search} onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === "Enter" && (setPage(1), load(1))} className="border rounded px-3 py-2 text-sm flex-1" />
      </div>

      {loading ? (
        <p className="text-gray-500">Loading...</p>
      ) : leads.length === 0 ? (
        <p className="text-gray-500">No leads found.</p>
      ) : (
        <div className="bg-white rounded shadow overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-100 text-left">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Company</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Score</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {leads.map((l) => (
                <tr key={l.id} className="border-t hover:bg-gray-50">
                  <td className="px-4 py-3 font-medium">
                    <Link href={`/leads/${l.id}`} className="text-gray-900 hover:underline">{l.name}</Link>
                  </td>
                  <td className="px-4 py-3 text-gray-600">{l.email || "-"}</td>
                  <td className="px-4 py-3 text-gray-600">{l.company || "-"}</td>
                  <td className="px-4 py-3 text-gray-600">{l.source || "-"}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${STATUS_COLORS[l.status] || "bg-gray-100"}`}>
                      {l.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">{l.score}</td>
                  <td className="px-4 py-3">
                    <Link href={`/leads/${l.id}`} className="text-gray-900 hover:underline mr-3">View</Link>
                    <button onClick={() => handleDelete(l.id)} className="text-red-500 hover:underline">Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="flex items-center justify-between mt-4 text-sm">
        <span className="text-gray-500">Page {page}</span>
        <div className="flex gap-2">
          <button disabled={page <= 1} onClick={() => { setPage(page - 1); load(page - 1); }} className="px-3 py-1 border rounded disabled:opacity-40 hover:bg-gray-100">← Prev</button>
          <button onClick={() => { setPage(page + 1); load(page + 1); }} className="px-3 py-1 border rounded hover:bg-gray-100">Next →</button>
        </div>
      </div>
    </div>
  );
}
