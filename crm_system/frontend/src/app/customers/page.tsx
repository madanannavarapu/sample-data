"use client";
import { useState, useEffect } from "react";
import { fetchCustomers } from "@/lib/api";
import Link from "next/link";

const PAGE_SIZE = 20;

export default function CustomersPage() {
  const [customers, setCustomers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const load = async (p: number, q?: string) => {
    setLoading(true);
    const params: Record<string, string> = {};
    if (q !== undefined ? q : search) params.search = q !== undefined ? q : search;
    params.skip = String((p - 1) * PAGE_SIZE);
    params.limit = String(PAGE_SIZE);
    setCustomers(await fetchCustomers(params));
    setLoading(false);
  };

  useEffect(() => { load(page); }, []);

  return (
    <div className="max-w-5xl">
      <h1 className="text-2xl font-bold mb-4">Customers</h1>
      <div className="flex gap-3 mb-4">
        <input placeholder="Search name..." value={search} onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === "Enter" && (setPage(1), load(1, search))} className="border rounded px-3 py-2 text-sm flex-1" />
      </div>
      {loading ? (
        <p className="text-gray-500">Loading...</p>
      ) : customers.length === 0 ? (
        <p className="text-gray-500">No customers yet. Convert a lead to create one.</p>
      ) : (
        <>
          <div className="bg-white rounded shadow overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-100 text-left">
                <tr>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Company</th>
                  <th className="px-4 py-3">Created</th>
                </tr>
              </thead>
              <tbody>
                {customers.map((c) => (
                  <tr key={c.id} className="border-t hover:bg-gray-50">
                    <td className="px-4 py-3 font-medium">
                      <Link href={`/customers/${c.id}`} className="text-gray-900 hover:underline">{c.name}</Link>
                    </td>
                    <td className="px-4 py-3 text-gray-600">{c.email || "-"}</td>
                    <td className="px-4 py-3 text-gray-600">{c.company_name || "-"}</td>
                    <td className="px-4 py-3 text-gray-600">{new Date(c.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between mt-4 text-sm">
            <span className="text-gray-500">Page {page}</span>
            <div className="flex gap-2">
              <button disabled={page <= 1} onClick={() => { setPage(page - 1); load(page - 1); }} className="px-3 py-1 border rounded disabled:opacity-40 hover:bg-gray-100">← Prev</button>
              <button onClick={() => { setPage(page + 1); load(page + 1); }} className="px-3 py-1 border rounded hover:bg-gray-100">Next →</button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
