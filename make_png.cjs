const { chromium } = require('C:\\Users\\Admin\\AppData\\Roaming\\npm\\node_modules\\omniroute\\node_modules\\playwright-core');

const svgHtml = `<!DOCTYPE html>
<html><head><style>*{margin:0;padding:0;}body{background:white;}</style></head>
<body>
<svg xmlns="http://www.w3.org/2000/svg" width="816" height="576" viewBox="0 0 816 576">
<style>text{font-family:Arial,sans-serif}.title{font-size:18px;font-weight:bold;text-anchor:middle}.subtitle{font-size:9px;text-anchor:middle;fill:#666}.zone-label{font-size:8px;font-weight:bold}.cell-label{font-size:11px;font-weight:bold;text-anchor:middle}.cell-size{font-size:7px;text-anchor:middle;fill:#666}.counter{font-size:8px;text-anchor:middle;fill:#e67e22;font-weight:bold}.aisle-text{font-size:8px;text-anchor:middle;fill:#666}.kitchen-text{font-size:9px;font-weight:bold;text-anchor:middle;fill:#1e8449}.entry-text{font-size:9px;font-weight:bold;text-anchor:middle;fill:#1a5276}.axis{font-size:8px;font-weight:bold}</style>
<rect x="0" y="0" width="816" height="576" fill="white" stroke="black" stroke-width="3"/>
<text x="408" y="30" class="title">GYROS DINING AREA (1,599 sq.ft)</text>
<text x="408" y="42" class="subtitle">Scale: 1 ft = 10 px | Outer wall: 339px x 572px</text>
<text x="20" y="72" class="zone-label">Z=57ft</text>
<text x="408" y="82" class="counter">&lt;- 3ft Counter Aisle -&gt;</text>
<rect x="40" y="90" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="70" y="100" class="cell-label">B6</text><text x="70" y="107" class="cell-size">3s</text>
<rect x="120" y="90" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="100" class="cell-label">T18</text><text x="150" y="107" class="cell-size">4s</text>
<rect x="200" y="90" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="230" y="100" class="cell-label">T30</text><text x="230" y="107" class="cell-size">6s</text>
<rect x="280" y="90" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="100" class="cell-label">T29</text><text x="310" y="107" class="cell-size">6s</text>
<rect x="360" y="90" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="390" y="100" class="cell-label">T28</text><text x="390" y="107" class="cell-size">6s</text>
<rect x="440" y="90" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="470" y="100" class="cell-label">T27</text><text x="470" y="107" class="cell-size">6s</text>
<rect x="520" y="90" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="550" y="100" class="cell-label">T26</text><text x="550" y="107" class="cell-size">6s</text>
<rect x="600" y="90" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="630" y="100" class="cell-label">T25</text><text x="630" y="107" class="cell-size">6s</text>
<rect x="680" y="90" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="710" y="100" class="cell-label">B12</text><text x="710" y="107" class="cell-size">3s</text>
<rect x="40" y="120" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="70" y="130" class="cell-label">B5</text><text x="70" y="137" class="cell-size">3s</text>
<rect x="120" y="120" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="130" class="cell-label">T17</text><text x="150" y="137" class="cell-size">4s</text>
<rect x="200" y="120" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="230" y="130" class="cell-label">T24</text><text x="230" y="137" class="cell-size">6s</text>
<rect x="280" y="120" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="130" class="cell-label">T23</text><text x="310" y="137" class="cell-size">6s</text>
<rect x="360" y="120" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="390" y="130" class="cell-label">T22</text><text x="390" y="137" class="cell-size">6s</text>
<rect x="440" y="120" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="470" y="130" class="cell-label">T21</text><text x="470" y="137" class="cell-size">6s</text>
<rect x="520" y="120" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="550" y="130" class="cell-label">T20</text><text x="550" y="137" class="cell-size">6s</text>
<rect x="600" y="120" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="630" y="130" class="cell-label">T19</text><text x="630" y="137" class="cell-size">6s</text>
<rect x="680" y="120" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="710" y="130" class="cell-label">B11</text><text x="710" y="137" class="cell-size">3s</text>
<rect x="40" y="150" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="70" y="160" class="cell-label">B4</text><text x="70" y="167" class="cell-size">3s</text>
<rect x="120" y="150" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="160" class="cell-label">T16</text><text x="150" y="167" class="cell-size">4s</text>
<rect x="200" y="150" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="230" y="160" class="cell-label">T26</text><text x="230" y="167" class="cell-size">6s</text>
<rect x="280" y="150" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="160" class="cell-label">T25</text><text x="310" y="167" class="cell-size">6s</text>
<rect x="360" y="150" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="390" y="160" class="cell-label">T24</text><text x="390" y="167" class="cell-size">6s</text>
<rect x="440" y="150" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="470" y="160" class="cell-label">T23</text><text x="470" y="167" class="cell-size">6s</text>
<rect x="520" y="150" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="550" y="160" class="cell-label">T22</text><text x="550" y="167" class="cell-size">6s</text>
<rect x="600" y="150" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="630" y="160" class="cell-label">T21</text><text x="630" y="167" class="cell-size">6s</text>
<rect x="680" y="150" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="710" y="160" class="cell-label">B10</text><text x="710" y="167" class="cell-size">3s</text>
<rect x="40" y="180" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="70" y="190" class="cell-label">B3</text><text x="70" y="197" class="cell-size">3s</text>
<rect x="120" y="180" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="190" class="cell-label">T15</text><text x="150" y="197" class="cell-size">4s</text>
<rect x="200" y="180" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="230" y="190" class="cell-label">T24</text><text x="230" y="197" class="cell-size">6s</text>
<rect x="280" y="180" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="190" class="cell-label">T23</text><text x="310" y="197" class="cell-size">6s</text>
<rect x="360" y="180" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="390" y="190" class="cell-label">T22</text><text x="390" y="197" class="cell-size">6s</text>
<rect x="440" y="180" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="470" y="190" class="cell-label">T21</text><text x="470" y="197" class="cell-size">6s</text>
<rect x="520" y="180" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="550" y="190" class="cell-label">T20</text><text x="550" y="197" class="cell-size">6s</text>
<rect x="600" y="180" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="630" y="190" class="cell-label">T19</text><text x="630" y="197" class="cell-size">6s</text>
<rect x="680" y="180" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="710" y="190" class="cell-label">B9</text><text x="710" y="197" class="cell-size">3s</text>
<rect x="40" y="210" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="70" y="220" class="cell-label">B2</text><text x="70" y="227" class="cell-size">3s</text>
<rect x="120" y="210" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="220" class="cell-label">T14</text><text x="150" y="227" class="cell-size">4s</text>
<rect x="200" y="210" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="230" y="220" class="cell-label">T22</text><text x="230" y="227" class="cell-size">6s</text>
<rect x="280" y="210" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="220" class="cell-label">T21</text><text x="310" y="227" class="cell-size">6s</text>
<rect x="360" y="210" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="390" y="220" class="cell-label">T20</text><text x="390" y="227" class="cell-size">6s</text>
<rect x="440" y="210" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="470" y="220" class="cell-label">T19</text><text x="470" y="227" class="cell-size">6s</text>
<rect x="520" y="210" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="550" y="220" class="cell-label">T18</text><text x="550" y="227" class="cell-size">6s</text>
<rect x="600" y="210" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="630" y="220" class="cell-label">T17</text><text x="630" y="227" class="cell-size">6s</text>
<rect x="680" y="210" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="710" y="220" class="cell-label">B8</text><text x="710" y="227" class="cell-size">3s</text>
<rect x="40" y="240" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="70" y="250" class="cell-label">B1</text><text x="70" y="257" class="cell-size">3s</text>
<rect x="120" y="240" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="250" class="cell-label">T13</text><text x="150" y="257" class="cell-size">4s</text>
<rect x="200" y="240" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="230" y="250" class="cell-label">T20</text><text x="230" y="257" class="cell-size">6s</text>
<rect x="280" y="240" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="250" class="cell-label">T19</text><text x="310" y="257" class="cell-size">6s</text>
<rect x="360" y="240" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="390" y="250" class="cell-label">T18</text><text x="390" y="257" class="cell-size">6s</text>
<rect x="440" y="240" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="470" y="250" class="cell-label">T17</text><text x="470" y="257" class="cell-size">6s</text>
<rect x="520" y="240" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="550" y="250" class="cell-label">T16</text><text x="550" y="257" class="cell-size">6s</text>
<rect x="600" y="240" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="630" y="250" class="cell-label">T15</text><text x="630" y="257" class="cell-size">6s</text>
<rect x="680" y="240" width="60" height="20" fill="#e8e8e8" stroke="#555" stroke-width="1.5"/><text x="710" y="250" class="cell-label">B7</text><text x="710" y="257" class="cell-size">3s</text>
<text x="20" y="287" class="zone-label">Z=21ft</text>
<rect x="40" y="295" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="70" y="305" class="aisle-text">Aisle</text><text x="70" y="313" class="aisle-text">3ft</text>
<rect x="120" y="295" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="305" class="cell-label">T12</text><text x="150" y="313" class="cell-size">4s</text>
<rect x="200" y="295" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="230" y="305" class="aisle-text">Aisle</text><text x="230" y="313" class="aisle-text">4ft</text>
<rect x="280" y="295" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="305" class="cell-label">T11</text><text x="310" y="313" class="cell-size">4s</text>
<rect x="360" y="295" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="390" y="305" class="aisle-text">Aisle</text><text x="390" y="313" class="aisle-text">3ft</text>
<rect x="40" y="325" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="70" y="335" class="aisle-text">Aisle</text><text x="70" y="343" class="aisle-text">3ft</text>
<rect x="120" y="325" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="335" class="cell-label">T10</text><text x="150" y="343" class="cell-size">4s</text>
<rect x="200" y="325" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="230" y="335" class="aisle-text">Aisle</text><text x="230" y="343" class="aisle-text">4ft</text>
<rect x="280" y="325" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="335" class="cell-label">T9</text><text x="310" y="343" class="cell-size">4s</text>
<rect x="360" y="325" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="390" y="335" class="aisle-text">Aisle</text><text x="390" y="343" class="aisle-text">3ft</text>
<rect x="40" y="355" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="70" y="365" class="aisle-text">Aisle</text><text x="70" y="373" class="aisle-text">3ft</text>
<rect x="120" y="355" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="365" class="cell-label">T8</text><text x="150" y="373" class="cell-size">4s</text>
<rect x="200" y="355" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="230" y="365" class="aisle-text">Aisle</text><text x="230" y="373" class="aisle-text">4ft</text>
<rect x="280" y="355" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="365" class="cell-label">T7</text><text x="310" y="373" class="cell-size">4s</text>
<rect x="360" y="355" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="390" y="365" class="aisle-text">Aisle</text><text x="390" y="373" class="aisle-text">3ft</text>
<rect x="40" y="385" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="70" y="395" class="aisle-text">Aisle</text><text x="70" y="403" class="aisle-text">3ft</text>
<rect x="120" y="385" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="395" class="cell-label">T6</text><text x="150" y="403" class="cell-size">4s</text>
<rect x="200" y="385" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="230" y="395" class="aisle-text">Aisle</text><text x="230" y="403" class="aisle-text">4ft</text>
<rect x="280" y="385" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="395" class="cell-label">T5</text><text x="310" y="403" class="cell-size">4s</text>
<rect x="360" y="385" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="390" y="395" class="aisle-text">Aisle</text><text x="390" y="403" class="aisle-text">3ft</text>
<rect x="40" y="415" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="70" y="425" class="aisle-text">Aisle</text><text x="70" y="433" class="aisle-text">3ft</text>
<rect x="120" y="415" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="425" class="cell-label">T4</text><text x="150" y="433" class="cell-size">4s</text>
<rect x="200" y="415" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="230" y="425" class="aisle-text">Aisle</text><text x="230" y="433" class="aisle-text">4ft</text>
<rect x="280" y="415" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="425" class="cell-label">T3</text><text x="310" y="433" class="cell-size">4s</text>
<rect x="360" y="415" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="390" y="425" class="aisle-text">Aisle</text><text x="390" y="433" class="aisle-text">3ft</text>
<rect x="40" y="445" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="70" y="455" class="aisle-text">Aisle</text><text x="70" y="463" class="aisle-text">3ft</text>
<rect x="120" y="445" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="150" y="455" class="cell-label">T2</text><text x="150" y="463" class="cell-size">4s</text>
<rect x="200" y="445" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="230" y="455" class="aisle-text">Aisle</text><text x="230" y="463" class="aisle-text">4ft</text>
<rect x="280" y="445" width="60" height="20" fill="white" stroke="#333" stroke-width="1.5"/><text x="310" y="455" class="cell-label">T1</text><text x="310" y="463" class="cell-size">4s</text>
<rect x="360" y="445" width="60" height="20" fill="#f0f0f0" stroke="#999" stroke-width="1.5" stroke-dasharray="4,2"/><text x="390" y="455" class="aisle-text">Aisle</text><text x="390" y="463" class="aisle-text">3ft</text>
<text x="20" y="490" class="zone-label">Z=3ft</text>
<rect x="40" y="498" width="740" height="28" fill="#d5f5e3" stroke="#27ae60" stroke-width="1.5" rx="4"/>
<text x="410" y="516" class="kitchen-text">[KITCHEN ACCESS - 4ft door]</text>
<rect x="40" y="536" width="740" height="28" fill="#d6eaf8" stroke="#2980b9" stroke-width="1.5" rx="4"/>
<text x="410" y="554" class="entry-text">Z=0ft &lt;- MAIN ENTRY from Lounge side -&gt;</text>
<text x="40" y="572" class="axis">X=0ft</text>
<text x="150" y="572" class="axis">X=5ft</text>
<text x="260" y="572" class="axis">X=10ft</text>
<text x="370" y="572" class="axis">X=15ft</text>
<text x="480" y="572" class="axis">X=20ft</text>
<text x="590" y="572" class="axis">X=25ft</text>
<text x="700" y="572" class="axis">X=30ft</text>
<text x="410" y="290" class="aisle-text">&lt;- 3ft Secondary Aisle -&gt; &lt;- 4ft Main Aisle -&gt;</text>
</svg></body></html>`;

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 816, height: 576 } });
  await page.setContent(svgHtml, { waitUntil: 'networkidle' });
  await page.waitForTimeout(500);
  await page.screenshot({ path: 'C:/Users/Admin/OneDrive/Documents/New OpenCode Project/gyros_final.png', fullPage: true });
  await browser.close();
  console.log('Done: gyros_final.png');
})();
