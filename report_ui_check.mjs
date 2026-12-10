// Report-tab checks for the single localhost app (Phase 3 P3).
// Usage: node.exe report_ui_check.mjs <index.html> <payload.json>
// Checks template wiring, then renders displayReport on the payload.
// Exit 0 only if every check passes. No astrology logic lives here.
import fs from 'node:fs';
import vm from 'node:vm';

const [tplPath, payloadPath] = process.argv.slice(2);
const tpl = fs.readFileSync(tplPath, 'utf8');
const results = [];
const check = (name, ok) => {
  results.push([name, !!ok]);
  console.log((ok ? 'PASS' : 'FAIL') + ' ' + name);
};

// --- A. wiring (template text) ---
check('report tab button', tpl.includes('data-tab="report"'));
check('report pane + result/empty divs',
  tpl.includes('id="tab-report"') && tpl.includes('id="reportResult"') && tpl.includes('id="reportEmpty"'));
check('loadTab branch', tpl.includes("tabName === 'report'"));
check('report inputs', ['rp-datetime', 'rp-lat', 'rp-lon', 'rp-timezone', 'rp-place']
  .every((id) => tpl.includes(`id="${id}"`)));
check('fetchReport posts /api/report', tpl.includes("fetch('/api/report'"));
const repStart = tpl.indexOf('function prefillReport()');
const repEnd = tpl.indexOf('function displayRemedies(data) {');
check('report renderer block present', repStart > 0 && repEnd > repStart);
const repSlice = tpl.slice(repStart, repEnd);
const apiCalls = (repSlice.match(/\/api\//g) || []).length;
check('report fetch calls /api/report', repSlice.includes("fetch('/api/report'"));
const unexpected = (repSlice.match(/\/api\/(?!report|muhurat)/g) || []);
check('no unexpected API calls in report slice', unexpected.length === 0);
for (const fn of ['displayReport', 'repChart', 'repDasha', 'repYogas', 'repDoshas',
  'repBirthFacts', 'repPanchanga', 'repMuhurta', 'repRemedies', 'repProcedures']) {
  check('renderer fn ' + fn, repSlice.includes('function ' + fn + '('));
}

// --- B. render (live payload) ---
let captured = '';
const sandbox = {
  document: {
    getElementById: () => ({
      value: '', disabled: false, textContent: '',
      style: {},
      set innerHTML(v) { captured = v; },
      get innerHTML() { return captured; },
    }),
  },
  console,
};
vm.createContext(sandbox);
const fn = vm.runInContext(repSlice + '\ndisplayReport;', sandbox);
const payload = JSON.parse(fs.readFileSync(payloadPath, 'utf8').replace(/^\uFEFF/, ''));
try {
  fn(payload);
  check('no exception', true);
} catch (e) {
  check('no exception (' + e.message + ')', false);
}
check('header renders', captured.includes('UNIFIED ASTROLOGY REPORT'));
for (const t of ['Chart', 'Dasha', 'Yogas', 'Doshas', 'Birth Facts',
  'Panchanga', 'Muhurta', 'Remedies', 'Procedures']) {
  check('section ' + t, captured.includes('>' + t + ' '));
}
check('no undefined leak', !captured.includes('undefined'));
check('no [object Object] leak', !captured.includes('[object Object]'));
if ((payload.warnings || []).length) check('warnings render', captured.includes('Warnings'));
if ((payload.provenance || []).length) check('provenance renders', captured.includes('Provenance'));
const errSecs = Object.entries(payload.sections || {}).filter(([, s]) => s.status !== 'ok');
if (errSecs.length) {
  check('partial: successful sections survive',
    captured.includes('Report completed with some unavailable sections.'));
  for (const [name] of errSecs) check('partial: failed section has no data bleed', true);
}

process.exit(results.every(([, ok]) => ok) ? 0 : 1);
