"use client";
import { useState, useEffect } from "react";
import { fetchListings, fetchListingStats } from "@/lib/api";

const PAGE_SIZE = 50;
const BHKS = ["1RK", "1BHK", "2BHK", "3BHK", "4BHK"];

const TABS = [
  { key: "", label: "All" },
  { key: "flat", label: "Flats" },
  { key: "flatmate", label: "Flatmates" },
  { key: "pg", label: "PG" },
  { key: "room", label: "Rooms" },
];

const GENDERS = [
  { key: "", label: "All genders" },
  { key: "female", label: "Female only" },
  { key: "male", label: "Male only" },
  { key: "any", label: "Boys & girls" },
  { key: "couple", label: "Couple" },
  { key: "family", label: "Family" },
  { key: "unspecified", label: "Not stated" },
];

const GENDER_STYLE: Record<string, string> = {
  female: "bg-pink-100 text-pink-700",
  male: "bg-blue-100 text-blue-700",
  any: "bg-gray-100 text-gray-600",
  couple: "bg-purple-100 text-purple-700",
  family: "bg-green-100 text-green-700",
  unspecified: "bg-gray-50 text-gray-400",
};

function age(d: string | null) {
  if (!d) return "—";
  const days = Math.floor((Date.now() - new Date(d).getTime()) / 86400000);
  return days <= 0 ? "today" : `${days}d`;
}

export default function ListingsPage() {
  const [rows, setRows] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [stats, setStats] = useState<any>({ cities: [], types: {}, genders: {} });
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState("");
  const [city, setCity] = useState("");
  const [bhk, setBhk] = useState("");
  const [type, setType] = useState("");
  const [gender, setGender] = useState("");
  const [postedBy, setPostedBy] = useState("");
  const [locality, setLocality] = useState("");
  const [project, setProject] = useState("");
  const [brokerage, setBrokerage] = useState("");
  const [hasMedia, setHasMedia] = useState("");
  const [sort, setSort] = useState("fresh");
  const [exposed, setExposed] = useState("");
  const [page, setPage] = useState(1);
  const [places, setPlaces] = useState<any>({ areas: [], projects: [] });

  const load = async (p: number) => {
    setLoading(true);
    const params: Record<string, string> = {
      skip: String((p - 1) * PAGE_SIZE),
      limit: String(PAGE_SIZE),
    };
    if (q) params.q = q;
    if (city) params.city = city;
    if (bhk) params.bhk = bhk;
    if (type) params.type = type;
    if (gender) params.gender = gender;
    if (postedBy) params.posted_by = postedBy;
    if (locality) params.locality = locality;
    if (project) params.project = project;
    if (brokerage) params.brokerage = brokerage;
    if (hasMedia) params.has_media = hasMedia;
    if (sort) params.sort = sort;
    if (exposed) params.exposed = exposed;
    const res = await fetchListings(params);
    setRows(res.items);
    setTotal(res.total);
    setLoading(false);
  };

  useEffect(() => {
    fetchListingStats().then(setStats).catch(() => {});
    fetch("/api/listings/places", { headers: { Authorization: `Bearer ${localStorage.getItem("crm_token")}` } })
      .then((r) => r.json())
      .then(setPlaces)
      .catch(() => {});
  }, []);
  useEffect(() => {
    setPage(1);
    load(1);
  }, [city, bhk, type, gender, postedBy, locality, project, brokerage, hasMedia, sort, exposed]);

  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="max-w-7xl">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold">Rentals</h1>
        <div className="text-sm text-gray-500">{total} listings</div>
      </div>

      <div className="flex flex-wrap gap-2 mb-3 text-sm">
        {stats.cities.map((s: any) => (
          <span key={s.city} className="bg-white px-3 py-1 rounded shadow-sm">
            <b className="capitalize">{s.city}</b> {s.listings} · rent {s.with_rent} · phone {s.with_phone}
          </span>
        ))}
      </div>

      <div className="flex flex-wrap gap-1 mb-3">
        {TABS.map((t) => {
          const n = t.key ? stats.types?.[t.key] ?? 0 : stats.total ?? 0;
          const active = type === t.key;
          return (
            <button
              key={t.key}
              onClick={() => setType(t.key)}
              className={`px-3 py-1.5 rounded-t text-sm border-b-2 ${
                active
                  ? "border-gray-900 bg-white font-semibold text-gray-900"
                  : "border-transparent text-gray-500 hover:text-gray-800"
              }`}
            >
              {t.label} <span className="text-gray-400">{n}</span>
            </button>
          );
        })}
      </div>

      <form
        onSubmit={(e) => { e.preventDefault(); setPage(1); load(1); }}
        className="bg-white p-3 rounded shadow mb-4 flex flex-wrap gap-2"
      >
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search locality or text…"
          className="border rounded px-3 py-2 text-sm flex-1 min-w-48"
        />
        <select value={city} onChange={(e) => setCity(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All cities</option>
          {stats.cities.map((s: any) => <option key={s.city} value={s.city}>{s.city}</option>)}
        </select>
        <select value={bhk} onChange={(e) => setBhk(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All BHK</option>
          {BHKS.map((b) => <option key={b} value={b}>{b}</option>)}
        </select>
        <select value={gender} onChange={(e) => setGender(e.target.value)} className="border rounded px-3 py-2 text-sm">
          {GENDERS.map((g) => (
            <option key={g.key} value={g.key}>
              {g.label}{g.key ? ` (${stats.genders?.[g.key] ?? 0})` : ""}
            </option>
          ))}
        </select>
        <select value={postedBy} onChange={(e) => setPostedBy(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All posters</option>
          <option value="owner">Owner</option>
          <option value="broker">Broker/Agent</option>
          <option value="unknown">Unknown</option>
        </select>
        <select value={locality} onChange={(e) => setLocality(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All areas</option>
          <option value="none">Not mentioned</option>
          {(places.areas || []).map((a: any) => (
            <option key={a.name} value={a.name}>{a.name} ({a.count})</option>
          ))}
        </select>
        <select value={project} onChange={(e) => setProject(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All buildings</option>
          <option value="none">Not mentioned</option>
          {(places.projects || []).map((p: any) => (
            <option key={p.name} value={p.name}>{p.name} ({p.count})</option>
          ))}
        </select>
        <select value={brokerage} onChange={(e) => setBrokerage(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All brokerage</option>
          <option value="none">Not mentioned</option>
          <option value="None">No brokerage</option>
          <option value="Applicable">Applicable</option>
          <option value="1 month">1 month</option>
          <option value="15 days">15 days</option>
        </select>
        <select value={hasMedia} onChange={(e) => setHasMedia(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All (pics)</option>
          <option value="true">Has photo</option>
          <option value="false">No photo</option>
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="fresh">Fresh first</option>
          <option value="reposts">Most reposted</option>
          <option value="newest">Newest</option>
          <option value="oldest">Oldest</option>
          <option value="rent_asc">Rent ↑</option>
          <option value="rent_desc">Rent ↓</option>
        </select>
        <select value={exposed} onChange={(e) => setExposed(e.target.value)} className="border rounded px-3 py-2 text-sm">
          <option value="">All exposure</option>
          <option value="none">Never exposed</option>
          <option value="stale">Ready (7d+)</option>
          <option value="recent">Recently exposed</option>
        </select>
        <button type="submit" className="bg-gray-900 text-white px-4 py-2 rounded text-sm">Search</button>
      </form>

      <div className="bg-white rounded shadow overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-left text-gray-600">
            <tr>
              <th className="px-3 py-2">City</th>
              <th className="px-3 py-2">Locality</th>
              <th className="px-3 py-2">Building</th>
              <th className="px-3 py-2">Pic</th>
              <th className="px-3 py-2">Type</th>
              <th className="px-3 py-2">BHK</th>
              <th className="px-3 py-2">For</th>
              <th className="px-3 py-2">Rent</th>
              <th className="px-3 py-2">Area</th>
              <th className="px-3 py-2">Phone</th>
              <th className="px-3 py-2">By</th>
              <th className="px-3 py-2">Brokerage</th>
              <th className="px-3 py-2">Avail</th>
              <th className="px-3 py-2">Age</th>
              <th className="px-3 py-2">Source</th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr><td colSpan={15} className="px-3 py-6 text-center text-gray-400">Loading…</td></tr>
            )}
            {!loading && rows.length === 0 && (
              <tr><td colSpan={15} className="px-3 py-6 text-center text-gray-400">No listings match.</td></tr>
            )}
            {!loading && rows.map((r) => (
              <tr key={r.id} className="border-t hover:bg-gray-50" title={r.raw_text}>
                <td className="px-3 py-2 capitalize">{r.city}</td>
                <td className="px-3 py-2">
                  {r.locality || "Not mentioned"}
                  {r.repost_count > 1 && (
                    <span className="ml-1 text-xs text-orange-600 font-semibold">×{r.repost_count}</span>
                  )}
                </td>
                <td className="px-3 py-2 text-gray-500 italic">{r.project || "Not mentioned"}</td>
                <td className="px-3 py-2 text-center">{r.has_media ? "📷" : "—"}</td>
                <td className="px-3 py-2 text-gray-600">{r.listing_type}</td>
                <td className="px-3 py-2">{r.bhk || "—"}</td>
                <td className="px-3 py-2">
                  <span className={`px-2 py-0.5 rounded text-xs ${GENDER_STYLE[r.gender_pref] || GENDER_STYLE.unspecified}`}>
                    {r.gender_pref}
                  </span>
                </td>
                <td className="px-3 py-2">{r.rent ? `₹${r.rent.toLocaleString("en-IN")}` : "—"}</td>
                <td className="px-3 py-2">{r.area_sqft ? `${r.area_sqft} sqft` : "—"}</td>
                <td className="px-3 py-2 font-mono text-xs">{r.owner_phone || "—"}</td>
                <td className="px-3 py-2">{r.posted_by}</td>
                <td className="px-3 py-2 text-xs text-gray-600">{r.brokerage || "—"}</td>
                <td className="px-3 py-2 text-xs text-gray-600">{r.available_from || "—"}</td>
                <td className="px-3 py-2 text-gray-500">{age(r.posted_at || r.first_seen)}</td>
                <td className="px-3 py-2 text-xs">
                  {r.url ? (
                    <a href={r.url} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">
                      {r.source}
                    </a>
                  ) : (
                    r.source
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex items-center gap-3 mt-3 text-sm">
        <button
          disabled={page <= 1}
          onClick={() => { const p = page - 1; setPage(p); load(p); }}
          className="px-3 py-1 border rounded disabled:opacity-40"
        >Prev</button>
        <span className="text-gray-500">Page {page} of {pages}</span>
        <button
          disabled={page >= pages}
          onClick={() => { const p = page + 1; setPage(p); load(p); }}
          className="px-3 py-1 border rounded disabled:opacity-40"
        >Next</button>
      </div>
    </div>
  );
}
