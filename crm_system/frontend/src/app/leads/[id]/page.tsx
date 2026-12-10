"use client";
import { useState, useEffect, use } from "react";
import {
  fetchLead, updateLead, fetchLeadActivities, addLeadActivity,
  fetchLeadComments, addLeadComment, convertLead,
} from "@/lib/api";
import Link from "next/link";

const TYPE_ICONS: Record<string, string> = { call: "\u{1F4DE}", email: "\u{2709}", note: "\u{1F4DD}", meeting: "\u{1F4C5}", status_change: "\u{21BB}" };

export default function LeadDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const leadId = Number(id);
  const [lead, setLead] = useState<any>(null);
  const [activities, setActivities] = useState<any[]>([]);
  const [comments, setComments] = useState<any[]>([]);
  const [actForm, setActForm] = useState({ activity_type: "note", title: "", description: "" });
  const [commentBody, setCommentBody] = useState("");
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState<any>({});

  const load = async () => {
    const [l, a, c] = await Promise.all([fetchLead(leadId), fetchLeadActivities(leadId), fetchLeadComments(leadId)]);
    setLead(l); setActivities(a); setComments(c);
  };

  useEffect(() => { load(); }, [leadId]);

  const handleUpdate = async () => {
    await updateLead(leadId, editForm);
    setEditing(false);
    load();
  };

  const handleConvert = async () => {
    if (!confirm("Convert this lead to a customer?")) return;
    const result = await convertLead(leadId);
    alert(`Converted! Customer ID: ${result.customer_id}`);
    load();
  };

  const handleAddActivity = async (e: React.FormEvent) => {
    e.preventDefault();
    await addLeadActivity(leadId, actForm);
    setActForm({ activity_type: "note", title: "", description: "" });
    load();
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    await addLeadComment(leadId, { body: commentBody });
    setCommentBody("");
    load();
  };

  if (!lead) return <p className="text-gray-500">Loading...</p>;

  return (
    <div className="max-w-5xl">
      <div className="flex items-center gap-3 mb-4">
        <Link href="/leads" className="text-gray-500 hover:text-gray-700">&larr; Leads</Link>
        <h1 className="text-2xl font-bold">{lead.name}</h1>
        {lead.status !== "won" && (
          <button onClick={handleConvert} className="ml-auto bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700 text-sm">
            Convert to Customer
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Info Card */}
        <div className="bg-white p-4 rounded shadow">
          <div className="flex justify-between items-center mb-3">
            <h2 className="font-semibold">Lead Info</h2>
            {!editing && <button onClick={() => { setEditing(true); setEditForm(lead); }} className="text-sm text-gray-500 hover:underline">Edit</button>}
          </div>
          {editing ? (
            <div className="space-y-2">
              {["name", "email", "phone", "company", "source", "notes"].map((f) => (
                <div key={f}>
                  <label className="text-xs text-gray-500 capitalize">{f}</label>
                  <input value={editForm[f] || ""} onChange={(e) => setEditForm({ ...editForm, [f]: e.target.value })} className="w-full border rounded px-2 py-1 text-sm" />
                </div>
              ))}
              <div className="flex gap-2">
                <button onClick={handleUpdate} className="bg-gray-900 text-white px-3 py-1 rounded text-sm">Save</button>
                <button onClick={() => setEditing(false)} className="text-gray-500 text-sm">Cancel</button>
              </div>
            </div>
          ) : (
            <dl className="text-sm space-y-1">
              <div className="flex"><dt className="w-24 text-gray-500">Email:</dt><dd>{lead.email || "-"}</dd></div>
              <div className="flex"><dt className="w-24 text-gray-500">Phone:</dt><dd>{lead.phone || "-"}</dd></div>
              <div className="flex"><dt className="w-24 text-gray-500">Company:</dt><dd>{lead.company || "-"}</dd></div>
              <div className="flex"><dt className="w-24 text-gray-500">Source:</dt><dd>{lead.source || "-"}</dd></div>
              <div className="flex"><dt className="w-24 text-gray-500">Status:</dt><dd className="font-medium">{lead.status}</dd></div>
              <div className="flex"><dt className="w-24 text-gray-500">Score:</dt><dd>{lead.score}</dd></div>
              <div className="flex"><dt className="w-24 text-gray-500">Created:</dt><dd>{new Date(lead.created_at).toLocaleDateString()}</dd></div>
              {lead.notes && <div className="flex"><dt className="w-24 text-gray-500">Notes:</dt><dd>{lead.notes}</dd></div>}
            </dl>
          )}
        </div>

        {/* Activity Timeline */}
        <div className="bg-white p-4 rounded shadow">
          <h2 className="font-semibold mb-3">Activity Timeline</h2>
          {activities.length === 0 ? (
            <p className="text-gray-400 text-sm">No activities yet.</p>
          ) : (
            <div className="space-y-3 max-h-80 overflow-y-auto">
              {activities.map((a) => (
                <div key={a.id} className="flex gap-3 text-sm">
                  <span className="text-xl">{TYPE_ICONS[a.activity_type] || "\u{1F4CB}"}</span>
                  <div>
                    <p className="font-medium">{a.title}</p>
                    {a.description && <p className="text-gray-500">{a.description}</p>}
                    <p className="text-xs text-gray-400">{new Date(a.created_at).toLocaleString()}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
          <form onSubmit={handleAddActivity} className="mt-3 border-t pt-3 space-y-2">
            <select value={actForm.activity_type} onChange={(e) => setActForm({ ...actForm, activity_type: e.target.value })} className="border rounded px-2 py-1 text-sm">
              {["call", "email", "note", "meeting"].map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
            <input placeholder="Title" required value={actForm.title} onChange={(e) => setActForm({ ...actForm, title: e.target.value })} className="w-full border rounded px-2 py-1 text-sm" />
            <input placeholder="Description" value={actForm.description} onChange={(e) => setActForm({ ...actForm, description: e.target.value })} className="w-full border rounded px-2 py-1 text-sm" />
            <button type="submit" className="bg-gray-900 text-white px-3 py-1 rounded text-sm">Add Activity</button>
          </form>
        </div>
      </div>

      {/* Comments */}
      <div className="bg-white p-4 rounded shadow mt-6">
        <h2 className="font-semibold mb-3">Comments</h2>
        {comments.length === 0 ? (
          <p className="text-gray-400 text-sm">No comments yet.</p>
        ) : (
          <div className="space-y-2 mb-3">
            {comments.map((c) => (
              <div key={c.id} className="text-sm border-b pb-2">
                <p>{c.body}</p>
                <p className="text-xs text-gray-400">{c.author} &middot; {new Date(c.created_at).toLocaleString()}</p>
              </div>
            ))}
          </div>
        )}
        <form onSubmit={handleAddComment} className="flex gap-2">
          <input placeholder="Add a comment..." required value={commentBody} onChange={(e) => setCommentBody(e.target.value)} className="flex-1 border rounded px-3 py-1 text-sm" />
          <button type="submit" className="bg-gray-900 text-white px-3 py-1 rounded text-sm">Post</button>
        </form>
      </div>
    </div>
  );
}
