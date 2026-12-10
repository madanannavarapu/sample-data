const { chromium } = require('playwright');
const fs = require('fs');

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  
  const html = fs.readFileSync('C:/Users/Admin/OneDrive/Documents/New OpenCode Project/floor_plan.html', 'utf8');
  await page.setContent(html, { waitUntil: 'networkidle' });
  
  await page.pdf({
    path: 'C:/Users/Admin/OneDrive/Documents/New OpenCode Project/floor_plan.pdf',
    format: 'a4',
    landscape: true,
    printBackground: true,
    margin: { top: '0', right: '0', bottom: '0', left: '0' }
  });
  
  await browser.close();
  console.log('PDF generated successfully');
}

main().catch(console.error);
