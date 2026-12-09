// node presentation/print_pdf.mjs  -> presentation/SpaceX_Capstone_Presentation.pdf
import { chromium } from '/home/admindev/.npm/_npx/e41f203b7505f1fb/node_modules/playwright/index.mjs';
import { fileURLToPath } from 'url'; import path from 'path';
const dir = path.dirname(fileURLToPath(import.meta.url));
const b = await chromium.launch({ executablePath: process.env.HOME + '/.cache/ms-playwright/chromium-1243/chrome-linux64/chrome' });
const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
await p.goto('file://' + dir + '/slides.html', { waitUntil: 'networkidle' });
await p.evaluate(() => document.fonts.ready);
// report any slide whose content overflows its 720px frame
const over = await p.evaluate(() => [...document.querySelectorAll('.slide')].map((s, i) => {
  const b = s.querySelector('.body'); return b.scrollHeight > b.clientHeight + 2 ? i + 1 : null; }).filter(Boolean));
console.log('overflowing slides:', over.length ? over.join(', ') : 'none');
await p.pdf({ path: dir + '/SpaceX_Capstone_Presentation.pdf', width: '1280px', height: '720px', printBackground: true });
if (process.argv[2]) for (const n of process.argv[2].split(',')) {
  await p.locator('.slide').nth(Number(n) - 1).screenshot({ path: process.env.SHOTS + '/slide-' + n + '.png' });
}
await b.close();
