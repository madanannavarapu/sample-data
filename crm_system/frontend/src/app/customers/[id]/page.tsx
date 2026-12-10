"use client";
import { useState, useEffect, use } from "react";
import {
  fetchCustomer, fetchCustomerPayments, addPayment,
  fetchCustomerFeatures, addFeature,
  fetchCustomerIssues, addIssue, updateIssue,
  fetchCustomerFeedback, addFeedback,
  fetchCustomerActivities,
} from "@/lib/api";
import Link from "next/link";

const TABS = ["Overview", "Payments", "Features", "Issues", "Feedback"] as const;

export default function CustomerDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const custId = Number(id);
  const [cust, setCust] = useState<any>(null);
  const [tab, setTab] = useState<string>("Overview");
  const [payments, setPayments] = useState<any[]>([]);
  const [features, setFeatures] = useState<any[]>([]);
  const [issues, setIssues] = useState<any[]>([]);
  const [feedback, setFeedback] = useState<any[]>([]);
  const [activities, setActivities] = useState<any[]>([]);

  // Forms
  const [payForm, setPayForm] = useState({ amount: "", payment_type: "subscription", invoice_number: "" });
  const [featForm, setFeatForm] = useState({ feature_name: "", price: "" });
  const [issueForm, setIssueForm] = useState({ title: "", description: "", priority: "medium" });
  const [fbForm, setFbForm] = useState({ rating: "5", comments: "" });

  const load = async () => {
    const c = await fetchCustomer(custId);
    setCust(c);
    const [p, f, i, fb, a] = await Promise.all([
      fetchCustomerPayments(custId), fetchCustomerFeatures(custId),
      fetchCustomerIssues(custId), fetchCustomerFeedback(custId),
      fetchCustomerActivities(custId),
    ]);
    setPayments(p); setFeatures(f); setIssues(i); setFeedback(fb); setActivities(a);
  };

  useEffect(() => { load(); }, [custId]);

  const handleAddPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    await addPayment(custId, { ...payForm, amount: Number(payForm.amount) });
    setPayForm({ amount: "", payment_type: "subscription", invoice_number: "" });
    load();
  };

  const handleAddFeature = async (e: React.FormEvent) => {
    e.preventDefault();
    await addFeature(custId, { feature_name: featForm.feature_name, price: featForm.price ? Number(featForm.price) : undefined });
    setFeatForm({ feature_name: "", price: "" });
    load();
  };

  const handleAddIssue = async (e: React.FormEvent) => {
    e.preventDefault();
    await addIssue(custId, issueForm);
    setIssueForm({ title: "", description: "", priority: "medium" });
    load();
  };

  const handleResolveIssue = async (issueId: number) => {
    await updateIssue(issueId, { status: "resolved" });
    load();
  };

  const handleAddFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    await addFeedback(custId, { ...fbForm, rating: Number(fbForm.rating) });
    setFbForm({ rating: "5", comments: "" });
    load();
  };

  if (!cust) return <p className="text-gray-500">Loading...</p>;

  return (
    <div className="max-w-5xl">
      <div className="flex items-center gap-3 mb-4">
        <Link href="/customers" className="text-gray-500 hover:text-gray-700">&larr; Customers</Link>
        <h1 className="text-2xl font-bold">{cust.name}</h1>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b mb-4">
        {TABS.map((t) => (
          <button key={t} onClick={() => setTab(t)} className={`px-4 py-2 text-sm font-medium -mb-px ${tab === t ? "border-b-2 border-gray-900 text-gray-900" : "text-gray-500 hover:text-gray-700"}`}>
            {t}
          </button>
        ))}
      </div>

      {/* Overview */}
      {tab === "Overview" && (
        <div className="space-y-4">
          <div className="bg-white p-4 rounded shadow">
            <dl className="text-sm space-y-1">
              <div className="flex"><dt className="w-28 text-gray-500">Email:</dt><dd>{cust.email || "-"}</dd></div>
              <div className="flex"><dt className="w-28 text-gray-500">Phone:</dt><dd>{cust.phone || "-"}</dd></div>
              <div className="flex"><dt className="w-28 text-gray-500">Company:</dt><dd>{cust.company_name || "-"}</dd></div>
              <div className="flex"><dt className="w-28 text-gray-500">Created:</dt><dd>{new Date(cust.created_at).toLocaleDateString()}</dd></div>
            </dl>
          </div>
          <div className="bg-white p-4 rounded shadow">
            <h3 className="font-semibold text-sm mb-2">Recent Activities</h3>
            {activities.length === 0 ? <p className="text-gray-400 text-sm">None</p> : (
              <div className="space-y-2">
                {activities.slice(0, 5).map((a: any) => (
                  <div key={a.id} className="text-sm">
                    <p className="font-medium">{a.title}</p>
                    <p className="text-xs text-gray-400">{a.activity_type} &middot; {new Date(a.created_at).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Payments */}
      {tab === "Payments" && (
        <div className="space-y-4">
          <div className="bg-white p-4 rounded shadow overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-gray-500"><tr><th className="pb-2">Amount</th><th className="pb-2">Type</th><th className="pb-2">Status</th><th className="pb-2">Invoice</th></tr></thead>
              <tbody>
                {payments.length === 0 ? <tr><td className="py-3 text-gray-400" colSpan={4}>No payments</td></tr> : payments.map((p) => (
                  <tr key={p.id} className="border-t"><td className="py-2">${p.amount?.toFixed(2)}</td><td>{p.payment_type}</td><td>{p.status}</td><td>{p.invoice_number || "-"}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <form onSubmit={handleAddPayment} className="bg-white p-4 rounded shadow flex gap-2 items-end flex-wrap">
            <input type="number" step="0.01" placeholder="Amount" required value={payForm.amount} onChange={(e) => setPayForm({ ...payForm, amount: e.target.value })} className="border rounded px-2 py-1 text-sm w-28" />
            <select value={payForm.payment_type} onChange={(e) => setPayForm({ ...payForm, payment_type: e.target.value })} className="border rounded px-2 py-1 text-sm">
              <option value="subscription">Subscription</option>
              <option value="one_time">One-time</option>
              <option value="refund">Refund</option>
            </select>
            <input placeholder="Invoice #" value={payForm.invoice_number} onChange={(e) => setPayForm({ ...payForm, invoice_number: e.target.value })} className="border rounded px-2 py-1 text-sm" />
            <button type="submit" className="bg-gray-900 text-white px-3 py-1 rounded text-sm">Add</button>
          </form>
        </div>
      )}

      {/* Features */}
      {tab === "Features" && (
        <div className="space-y-4">
          <div className="bg-white p-4 rounded shadow overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-gray-500"><tr><th className="pb-2">Feature</th><th className="pb-2">Status</th><th className="pb-2">Price</th></tr></thead>
              <tbody>
                {features.length === 0 ? <tr><td className="py-3 text-gray-400" colSpan={3}>No features</td></tr> : features.map((f) => (
                  <tr key={f.id} className="border-t"><td className="py-2">{f.feature_name}</td><td>{f.status}</td><td>{f.price ? `$${f.price.toFixed(2)}` : "-"}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <form onSubmit={handleAddFeature} className="bg-white p-4 rounded shadow flex gap-2 items-end flex-wrap">
            <input placeholder="Feature name" required value={featForm.feature_name} onChange={(e) => setFeatForm({ ...featForm, feature_name: e.target.value })} className="border rounded px-2 py-1 text-sm flex-1" />
            <input type="number" step="0.01" placeholder="Price" value={featForm.price} onChange={(e) => setFeatForm({ ...featForm, price: e.target.value })} className="border rounded px-2 py-1 text-sm w-24" />
            <button type="submit" className="bg-gray-900 text-white px-3 py-1 rounded text-sm">Add</button>
          </form>
        </div>
      )}

      {/* Issues */}
      {tab === "Issues" && (
        <div className="space-y-4">
          <div className="bg-white p-4 rounded shadow overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-gray-500"><tr><th className="pb-2">Title</th><th className="pb-2">Priority</th><th className="pb-2">Status</th><th className="pb-2">Action</th></tr></thead>
              <tbody>
                {issues.length === 0 ? <tr><td className="py-3 text-gray-400" colSpan={4}>No issues</td></tr> : issues.map((i) => (
                  <tr key={i.id} className="border-t">
                    <td className="py-2">{i.title}</td>
                    <td>{i.priority}</td>
                    <td>{i.status}</td>
                    <td>{i.status !== "resolved" && <button onClick={() => handleResolveIssue(i.id)} className="text-green-600 hover:underline text-sm">Resolve</button>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <form onSubmit={handleAddIssue} className="bg-white p-4 rounded shadow flex gap-2 items-end flex-wrap">
            <input placeholder="Title" required value={issueForm.title} onChange={(e) => setIssueForm({ ...issueForm, title: e.target.value })} className="border rounded px-2 py-1 text-sm flex-1" />
            <select value={issueForm.priority} onChange={(e) => setIssueForm({ ...issueForm, priority: e.target.value })} className="border rounded px-2 py-1 text-sm">
              {["low", "medium", "high", "critical"].map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
            <button type="submit" className="bg-gray-900 text-white px-3 py-1 rounded text-sm">Add</button>
          </form>
        </div>
      )}

      {/* Feedback */}
      {tab === "Feedback" && (
        <div className="space-y-4">
          <div className="bg-white p-4 rounded shadow">
            {feedback.length === 0 ? <p className="text-gray-400 text-sm">No feedback</p> : (
              <div className="space-y-2">
                {feedback.map((f) => (
                  <div key={f.id} className="text-sm border-b pb-2">
                    <p className="font-medium">{"★".repeat(f.rating)}{"☆".repeat(5 - f.rating)}</p>
                    {f.comments && <p className="text-gray-600">{f.comments}</p>}
                    <p className="text-xs text-gray-400">{new Date(f.created_at).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
          <form onSubmit={handleAddFeedback} className="bg-white p-4 rounded shadow space-y-2">
            <div>
              <label className="text-xs text-gray-500">Rating (1-5)</label>
              <select value={fbForm.rating} onChange={(e) => setFbForm({ ...fbForm, rating: e.target.value })} className="block border rounded px-2 py-1 text-sm">
                {[1, 2, 3, 4, 5].map((r) => <option key={r} value={r}>{r}</option>)}
              </select>
            </div>
            <input placeholder="Comments" value={fbForm.comments} onChange={(e) => setFbForm({ ...fbForm, comments: e.target.value })} className="w-full border rounded px-2 py-1 text-sm" />
            <button type="submit" className="bg-gray-900 text-white px-3 py-1 rounded text-sm">Submit Feedback</button>
          </form>
        </div>
      )}
    </div>
  );
}
