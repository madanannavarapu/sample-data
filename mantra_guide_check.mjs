// Mantra Guide tab checks (presentation content only).
// Usage: node.exe mantra_guide_check.mjs <index.html>
// Verifies wiring, verbatim mantra/deity content, and the Brahma-time
// fetch against stubbed /api/muhurat responses. No astrology logic here.
import fs from 'node:fs';
import vm from 'node:vm';

const [tplPath] = process.argv.slice(2);
const tpl = fs.readFileSync(tplPath, 'utf8');
const results = [];
const check = (name, ok) => {
  results.push([name, !!ok]);
  console.log((ok ? 'PASS' : 'FAIL') + ' ' + name);
};

// --- A. wiring ---
check('guide tab button', tpl.includes('data-tab="mantra"'));
check('guide pane', tpl.includes('id="tab-mantra"'));
check('loadTab branch', tpl.includes("tabName === 'mantra'"));
check('fetch fn present', tpl.includes('function fetchMantraGuide('));
check('brahma time slot', tpl.includes('id="mg-brahma-time"'));
const gStart = tpl.indexOf('async function fetchMantraGuide');
const gEnd = tpl.indexOf('function displayRemedies(data) {');
check('guide JS block present', gStart > 0 && gEnd > gStart);
const gSlice = tpl.slice(gStart, gEnd);
check('guide calls only /api/muhurat', (gSlice.match(/\/api\//g) || []).length === 1);

// --- B. verbatim content (must match repo constants) ---
for (const s of ['Hram Hreem Hraum Sah Suryaya Namaha', 'Shram Shreem Shraum Sah Chandramase Namaha',
  'Kling Kling Kling Sauh Mangalaya Namaha', 'Bram Breem Broum Sah Budhaya Namaha',
  'Gram Greem Graum Sah Gurave Namaha', 'Dram Dreem Droum Sah Shukraya Namaha',
  'Pram Preem Proum Sah Shanaishcharaya Namaha', 'Raam Rahave Namaha', 'Kem Ketave Namaha']) {
  check('mantra: ' + s.slice(0, 24), tpl.includes(s));
}
for (const s of ['Lord Shiva / Agni', 'Goddess Parvati / Gauri (or Shiva)', 'Lord Kartikeya',
  'Lord Vishnu', 'Lord Brahma / Indra', 'Goddess Lakshmi',
  'Lord Yama / Lord Hanuman', 'Goddess Durga', 'Lord Ganesha', 'Om Gam Ganapataye Namaha',
  'Om Namah Shivaya', 'Om Durgayei Namaha', 'Om Kartikeyaya Namaha',
  'Om Namo Narayanaya', 'Om Brahmaye Namaha',
  'Om Shreem Mahalakshmayei Namaha', 'Om Hanumate Namaha', 'Om Dum Durgayei Namaha',
  'Ruling Deity']) {
  check('content: ' + s.slice(0, 28), tpl.includes(s));
}
check('safety box', tpl.includes('Large-fee "activations" are a red flag'));
check('sourcing footer', tpl.includes('No personalization, no outcome promises'));

// --- C. runtime: success + failure paths ---
function makeSandbox(fetchImpl) {
  const els = {};
  return {
    sandbox: {
      document: {
        getElementById: (id) => (els[id] || (els[id] = { textContent: '' })),
      },
      fetch: fetchImpl,
      console,
    },
    els,
  };
}
const fnSrc = gSlice + '\nfetchMantraGuide;';
{
  const { sandbox, els } = makeSandbox(async () => ({
    ok: true,
    json: async () => ({ muhurat_windows: [{ start_time: '04:33', end_time: '05:21' }] }),
  }));
  vm.createContext(sandbox);
  await vm.runInContext(fnSrc, sandbox)();
  check('brahma time filled', els['mg-brahma-time'].textContent === '04:33 – 05:21');
}
{
  const { sandbox, els } = makeSandbox(async () => { throw new Error('down'); });
  vm.createContext(sandbox);
  await vm.runInContext(fnSrc, sandbox)();
  check('fallback on failure', els['mg-brahma-time'].textContent === 'see Panchanga tab');
}

process.exit(results.every(([, ok]) => ok) ? 0 : 1);
