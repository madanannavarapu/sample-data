"use client";
import { useState, useEffect } from "react";
import Link from "next/link";

const OPERATORS = ["equals", "ne", "gt", "gte", "lt", "lte", "contains", "gt_zero"];
const ACTION_TYPES = ["notify", "assign", "set_status", "tag"];
const CONDITION_FIELDS = [
  { value: "lead.status", label: "Lead status" },
  { value: "lead.score", label: "Lead score" },
  { value: "lead.source", label: "Lead source" },
  { value: "activity.type", label: "Activity type" },
  { value: "activity.title", label: "Activity title" },
];

export default function RulesPage() {
  const [rules, setRules] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: "", description: "", is_active: true, conditions: [] as any[], actions: [] as any[] });

  const load = async () => {
    setLoading(true);
    try {
      const res = await fetch("/api/rules");
      const data = await res.json();
      setRules(data);
    } catch (e) {
      console.error(e);
    }
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await fetch("/api/rules", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(form),
    });
    setForm({ name: "", description: "", is_active: true, conditions: [], actions: [] });
    setShowForm(false);
    load();
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this rule?")) return;
    await fetch(`/api/rules/${id}`, { method: "DELETE" });
    load();
  };

  const toggleActive = async (id: number, active: boolean) => {
    await fetch(`/api/rules/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_active: !active }),
    });
    load();
  };

  return (
    <div className="max-w-4xl">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold">Rules</h1>
        <button onClick={() => setShowForm(!showForm)} className="bg-gray-900 text-white px-4 py-2 rounded hover:bg-gray-700 text-sm">
          {showForm ? "Cancel" : "+ New Rule"}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="bg-white p-4 rounded shadow mb-4 space-y-3">
          <input placeholder="Rule name" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full border rounded px-3 py-2 text-sm" />
          <input placeholder="Description (optional)" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full border rounded px-3 py-2 text-sm" />

          <h3 className="font-semibold text-sm pt-2 border-t">Conditions</h3>
          {form.conditions.map((c: any, i: number) => (
            <div key={i} className="flex gap-2 items-center">
              <select value={c.field} onChange={(e) => { const v = [...form.conditions]; v[i].field = e.target.value; setForm({ ...form, conditions: v }); }} className="border rounded px-2 py-1 text-sm">
                {CONDITION_FIELDS.map(f => <option key={f.value} value={f.value}>{f.label}</option>)}
              </select>
              <select value={c.operator} onChange={(e) => { const v = [...form.conditions]; v[i].operator = e.target.value; setForm({ ...form, conditions: v }); }} className="border rounded px-2 py-1 text-sm">
                {OPERATORS.map(o => <option key={o} value={o}>{o}</option>)}
              </select>
              <input placeholder="Value" value={c.value} onChange={(e) => { const v = [...form.conditions]; v[i].value = e.target.value; setForm({ ...form, conditions: v }); }} className="flex-1 border rounded px-2 py-1 text-sm" />
              <button type="button" onClick={() => { const v = form.conditions.filter((_: any, idx: number) => idx !== i); setForm({ ...form, conditions: v }); }} className="text-red-500 text-sm">Remove</button>
            </div>
          ))}
          <button type="button" onClick={() => setForm({ ...form, conditions: [...form.conditions, { field: "lead.status", operator: "equals", value: "", priority: 0 }] })} className="text-sm text-gray-600 hover:underline">+ Add condition</button>

          <h3 className="font-semibold text-sm pt-2 border-t">Actions</h3>
          {form.actions.map((a: any, i: number) => (
            <div key={i} className="flex gap-2 items-center">
              <select value={a.action_type} onChange={(e) => { const v = [...form.actions]; v[i].action_type = e.target.value; setForm({ ...form, actions: v }); }} className="border rounded px-2 py-1 text-sm">
                {ACTION_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
              </select>
              <input placeholder="Target (user_id)" value={a.target} onChange={(e) => { const v = [...form.actions]; v[i].target = e.target.value; setForm({ ...form, actions: v }); }} className="flex-1 border rounded px-2 py-1 text-sm" />
              <button type="button" onClick={() => { const v = form.actions.filter((_: any, idx: number) => idx !== i); setForm({ ...form, actions: v }); }} className="text-red-500 text-sm">Remove</button>
            </div>
          ))}
          <button type="button" onClick={() => setForm({ ...form, actions: [...form.actions, { action_type: "notify", target: "", payload: {}, priority: 0 }] })} className="text-sm text-gray-600 hover:underline">+ Add action</button>

          <button type="submit" className="bg-gray-900 text-white px-4 py-2 rounded text-sm">Create Rule</button>
        </form>
      )}

      {loading ? (
        <p className="text-gray-500">Loading...</p>
      ) : rules.length === 0 ? (
        <p className="text-gray-500">No rules yet.</p>
      ) : (
        <div className="space-y-2">
          {rules.map((r) => (
            <div key={r.id} className="bg-white p-4 rounded shadow flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <span className="font-semibold">{r.name}</span>
                  <span className={`px-2 py-0.5 rounded-full text-xs ${r.is_active ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-500"}`}>
                    {r.is_active ? "active" : "inactive"}
                  </span>
                </div>
                {r.description && <p className="text-sm text-gray-500 mt-1">{r.description}</p>}
                <div className="text-xs text-gray-400 mt-1">
                  {r.conditions.length} condition(s) \u00B7 {r.actions.length} action(s)
                </div>
              </div>
              <div className="flex gap-2">
                <button onClick={() => toggleActive(r.id, r.is_active)} className="text-sm text-gray-500 hover:underline">
                  {r.is_active ? "Pause" : "Resume"}
                </button>
                <button onClick={() => handleDelete(r.id)} className="text-sm text-red-500 hover:underline">Delete</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
