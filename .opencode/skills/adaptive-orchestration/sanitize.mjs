// sanitize.mjs — data-safety + tool schema fix for OmniRoute
// ponytail: naive regex, upgrade to structured PII detector if needed

export function sanitize(text) {
  if (!text) return "";
  let out = String(text);
  // Secrets
  out = out.replace(/sk-[A-Za-z0-9]{20,}/g, "***REDACTED***");
  out = out.replace(/AKIA[0-9A-Z]{16}/g, "***REDACTED***");
  out = out.replace(/ghp_[A-Za-z0-9]{36}/g, "***REDACTED***");
  out = out.replace(/AIza[0-9A-Za-z\-_]{35}/g, "***REDACTED***");
  out = out.replace(/-----BEGIN .* PRIVATE KEY-----/g, "***REDACTED***");
  out = out.replace(/Bearer [A-Za-z0-9\-_\.]{20,}/g, "Bearer ***REDACTED***");
  out = out.replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, "***EMAIL***");
  // PII-ish numbers (Aadhaar-like 12 digits, PAN-like)
  out = out.replace(/\b\d{10,16}\b/g, "***PII***");
  // Paths to secrets
  out = out.replace(/\.env[^\s]*/gi, "***ENV***");
  out = out.replace(/storage\.sqlite[^\s]*/gi, "***DB***");
  return out;
}

export function sanitizeToolSchema(schema) {
  if (!schema || typeof schema !== "object") return schema;
  const clone = JSON.parse(JSON.stringify(schema));
  function walk(o) {
    if (!o || typeof o !== "object") return;
    if (Array.isArray(o)) { o.forEach(walk); return; }
    // ponytail: O(n) recursive walk, per-tool limits if many tools
    delete o.prefixItems;
    delete o.unevaluatedProperties;
    delete o.unevaluatedItems;
    // Gemini doesn't support 2020-12 prefixItems etc.
    for (const k of Object.keys(o)) walk(o[k]);
  }
  walk(clone);
  return clone;
}

// self-check
if (import.meta.url === `file://${process.argv[1]}` || import.meta.main) {
  const t = sanitize("my key sk-abc12345678901234567890 and email test@example.com");
  console.assert(t.includes("***REDACTED***"), "secret redaction failed");
  console.assert(t.includes("***EMAIL***"), "email redaction failed");
  const s = sanitizeToolSchema({ type: "object", prefixItems: [1], properties: { a: { prefixItems: true } } });
  console.assert(!s.prefixItems && !s.properties.a.prefixItems, "schema sanitize failed");
  console.log("sanitize.mjs self-check OK");
}
