const fs = require('fs');
const html = `<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
@page { size: landscape; margin: 0; }
body { margin: 0; font-family: Arial, sans-serif; }
.container {
  width: 339px; height: 572px;
  border: 3px solid #000;
  position: relative;
  margin: 0 auto;
  box-sizing: border-box;
  background: #faf8f5;
}
.title { text-align: center; font-size: 16px; font-weight: bold; padding: 4px 0 2px; }
.subtitle { text-align: center; font-size: 9px; color: #666; margin: 0 0 2px; }
.zone-label {
  position: absolute; font-size: 7px; font-weight: bold; color: #333;
  background: #fff; padding: 1px 4px; border: 1px solid #ccc; border-radius: 2px;
}
.cell {
  width: 52px; height: 22px; border: 1.5px solid #333;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  font-size: 8px; background: #fff; box-sizing: border-box; position: absolute;
}
.cell .label { font-size: 10px; font-weight: bold; }
.cell .size { font-size: 6px; color: #666; }
.bench { background: #e8e8e8; border-color: #555; }
.table { background: #fff; }
.aisle { background: #f0f0f0; border-color: #999; border-style: dashed; font-size: 7px; color: #666; text-align: center; line-height: 1.2; }
.counter-note { position: absolute; font-size: 7px; color: #e67e22; font-weight: bold; text-align: center; width: 100%; }
.kitchen { background: #d5f5e3; border: 1.5px solid #27ae60; border-radius: 3px; display: flex; align-items: center; justify-content: center; font-size: 8px; font-weight: bold; color: #1e8449; }
.entry-box { background: #d6eaf8; border: 1.5px solid #2980b9; border-radius: 3px; display: flex; align-items: center; justify-content: center; font-size: 8px; font-weight: bold; color: #1a5276; }
.axis-label { position: absolute; font-size: 7px; color: #333; font-weight: bold; }
.bottom-note { position: absolute; font-size: 7px; color: #666; text-align: center; width: 100%; }
</style></head>
<body>
<div class="container">
  <p class="title">GYROS DINING AREA (1,599 sq.ft)</p>
  <p class="subtitle">Scale: 1 ft = 10 px</p>
  <div class="zone-label" style="top:42px;left:10px">Z=57ft</div>
  <div class="counter-note" style="top:52px">&#8592; 3ft Counter Aisle &#8594;</div>
  <div class="counter-note" style="top:60px;top:60px">&#8592; 3ft Counter Aisle &#8594;</div>

  <!-- Z=54 row -->
  <div class="cell bench" style="top:64px;left:20px"><span class="label">B6</span><span class="size">3s</span></div>
  <div class="cell table" style="top:64px;left:82px"><span class="label">T18</span><span class="size">4s</span></div>
  <div class="cell table" style="top:64px;left:144px"><span class="label">T30</span><span class="size">6s</span></div>
  <div class="cell table" style="top:64px;left:206px"><span class="label">T29</span><span class="size">6s</span></div>
  <div class="cell bench" style="top:64px;left:268px"><span class="label">B12</span><span class="size">3s</span></div>

  <!-- Z=48 row -->
  <div class="cell bench" style="top:92px;left:20px"><span class="label">B5</span><span class="size">3s</span></div>
  <div class="cell table" style="top:92px;left:82px"><span class="label">T17</span><span class="size">4s</span></div>
  <div class="cell table" style="top:92px;left:144px"><span class="label">T28</span><span class="size">6s</span></div>
  <div class="cell table" style="top:92px;left:206px"><span class="label">T27</span><span class="size">6s</span></div>
  <div class="cell bench" style="top:92px;left:268px"><span class="label">B11</span><span class="size">3s</span></div>

  <!-- Z=42 row -->
  <div class="cell bench" style="top:120px;left:20px"><span class="label">B4</span><span class="size">3s</span></div>
  <div class="cell table" style="top:120px;left:82px"><span class="label">T16</span><span class="size">4s</span></div>
  <div class="cell table" style="top:120px;left:144px"><span class="label">T26</span><span class="size">6s</span></div>
  <div class="cell table" style="top:120px;left:206px"><span class="label">T25</span><span class="size">6s</span></div>
  <div class="cell bench" style="top:120px;left:268px"><span class="label">B10</span><span class="size">3s</span></div>

  <!-- Z=36 row -->
  <div class="cell bench" style="top:148px;left:20px"><span class="label">B3</span><span class="size">3s</span></div>
  <div class="cell table" style="top:148px;left:82px"><span class="label">T15</span><span class="size">4s</span></div>
  <div class="cell table" style="top:148px;left:144px"><span class="label">T24</span><span class="size">6s</span></div>
  <div class="cell table" style="top:148px;left:206px"><span class="label">T23</span><span class="size">6s</span></div>
  <div class="cell bench" style="top:148px;left:268px"><span class="label">B9</span><span class="size">3s</span></div>

  <!-- Z=30 row -->
  <div class="cell bench" style="top:176px;left:20px"><span class="label">B2</span><span class="size">3s</span></div>
  <div class="cell table" style="top:176px;left:82px"><span class="label">T14</span><span class="size">4s</span></div>
  <div class="cell table" style="top:176px;left:144px"><span class="label">T22</span><span class="size">6s</span></div>
  <div class="cell table" style="top:176px;left:206px"><span class="label">T21</span><span class="size">6s</span></div>
  <div class="cell bench" style="top:176px;left:268px"><span class="label">B8</span><span class="size">3s</span></div>

  <!-- Z=24 row -->
  <div class="cell bench" style="top:204px;left:20px"><span class="label">B1</span><span class="size">3s</span></div>
  <div class="cell table" style="top:204px;left:82px"><span class="label">T13</span><span class="size">4s</span></div>
  <div class="cell table" style="top:204px;left:144px"><span class="label">T20</span><span class="size">6s</span></div>
  <div class="cell table" style="top:204px;left:206px"><span class="label">T19</span><span class="size">6s</span></div>
  <div class="cell bench" style="top:204px;left:268px"><span class="label">B7</span><span class="size">3s</span></div>

  <!-- Z=21 row -->
  <div class="zone-label" style="top:232px;left:10px">Z=21ft</div>
  <div class="aisle" style="top:250px;left:20px;width:52px;height:22px">Aisle<br>3ft</div>
  <div class="cell table" style="top:250px;left:82px"><span class="label">T12</span><span class="size">4s</span></div>
  <div class="aisle" style="top:250px;left:144px;width:52px;height:22px">Aisle<br>4ft</div>
  <div class="cell table" style="top:250px;left:206px"><span class="label">T11</span><span class="size">4s</span></div>
  <div class="aisle" style="top:250px;left:268px;width:52px;height:22px">Aisle<br>3ft</div>

  <!-- Z=18 row -->
  <div class="aisle" style="top:278px;left:20px;width:52px;height:22px">Aisle<br>3ft</div>
  <div class="cell table" style="top:278px;left:82px"><span class="label">T10</span><span class="size">4s</span></div>
  <div class="aisle" style="top:278px;left:144px;width:52px;height:22px">Aisle<br>4ft</div>
  <div class="cell table" style="top:278px;left:206px"><span class="label">T9</span><span class="size">4s</span></div>
  <div class="aisle" style="top:278px;left:268px;width:52px;height:22px">Aisle<br>3ft</div>

  <!-- Z=15 row -->
  <div class="aisle" style="top:306px;left:20px;width:52px;height:22px">Aisle<br>3ft</div>
  <div class="cell table" style="top:306px;left:82px"><span class="label">T8</span><span class="size">4s</span></div>
  <div class="aisle" style="top:306px;left:144px;width:52px;height:22px">Aisle<br>4ft</div>
  <div class="cell table" style="top:306px;left:206px"><span class="label">T7</span><span class="size">4s</span></div>
  <div class="aisle" style="top:306px;left:268px;width:52px;height:22px">Aisle<br>3ft</div>

  <!-- Z=12 row -->
  <div class="aisle" style="top:334px;left:20px;width:52px;height:22px">Aisle<br>3ft</div>
  <div class="cell table" style="top:334px;left:82px"><span class="label">T6</span><span class="size">4s</span></div>
  <div class="aisle" style="top:334px;left:144px;width:52px;height:22px">Aisle<br>4ft</div>
  <div class="cell table" style="top:334px;left:206px"><span class="label">T5</span><span class="size">4s</span></div>
  <div class="aisle" style="top:334px;left:268px;width:52px;height:22px">Aisle<br>3ft</div>

  <!-- Z=9 row -->
  <div class="aisle" style="top:362px;left:20px;width:52px;height:22px">Aisle<br>3ft</div>
  <div class="cell table" style="top:362px;left:82px"><span class="label">T4</span><span class="size">4s</span></div>
  <div class="aisle" style="top:362px;left:144px;width:52px;height:22px">Aisle<br>4ft</div>
  <div class="cell table" style="top:362px;left:206px"><span class="label">T3</span><span class="size">4s</span></div>
  <div class="aisle" style="top:362px;left:268px;width:52px;height:22px">Aisle<br>3ft</div>

  <!-- Z=6 row -->
  <div class="aisle" style="top:390px;left:20px;width:52px;height:22px">Aisle<br>3ft</div>
  <div class="cell table" style="top:390px;left:82px"><span class="label">T2</span><span class="size">4s</span></div>
  <div class="aisle" style="top:390px;left:144px;width:52px;height:22px">Aisle<br>4ft</div>
  <div class="cell table" style="top:390px;left:206px"><span class="label">T1</span><span class="size">4s</span></div>
  <div class="aisle" style="top:390px;left:268px;width:52px;height:22px">Aisle<br>3ft</div>

  <!-- Z=3 Kitchen -->
  <div class="zone-label" style="top:418px;left:10px">Z=3ft</div>
  <div class="kitchen" style="top:436px;left:20px;width:300px;height:28px">[KITCHEN ACCESS - 4ft door]</div>

  <!-- Z=0 Entry -->
  <div class="entry-box" style="top:470px;left:20px;width:300px;height:28px">Z=0ft &nbsp;&#8592; MAIN ENTRY from Lounge side &#8594;</div>

  <!-- Axis labels -->
  <div class="axis-label" style="bottom:8px;left:20px">X=0ft</div>
  <div class="axis-label" style="bottom:8px;left:95px">X=5ft</div>
  <div class="axis-label" style="bottom:8px;left:170px">X=10ft</div>
  <div class="axis-label" style="bottom:8px;left:245px">X=15ft</div>
  <div class="axis-label" style="bottom:8px;left:320px">X=20ft</div>
  <div class="axis-label" style="bottom:22px;left:320px">X=25ft</div>

  <!-- Bottom notes -->
  <div class="bottom-note" style="bottom:45px">&#8592; 3ft Secondary Aisle &nbsp; &#8594; &nbsp; &#8592; 4ft Main Aisle &#8594;</div>
</div>
</body></html>`;
fs.writeFileSync('C:/Users/Admin/OneDrive/Documents/New OpenCode Project/floor_plan.html', html);
await page.goto('file:///C:/Users/Admin/OneDrive/Documents/New OpenCode Project/floor_plan.html');
await page.pdf({
  path: 'C:/Users/Admin/OneDrive/Documents/New OpenCode Project/floor_plan.pdf',
  format: 'a4',
  landscape: true,
  printBackground: true,
  margin: { top: '0', right: '0', bottom: '0', left: '0' }
});
return 'PDF generated successfully';
