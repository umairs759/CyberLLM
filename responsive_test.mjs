import { chromium } from 'playwright';
import fs from 'fs';

const APP_URL = 'http://127.0.0.1:5000';
const VIEWPORTS = [
  { name: 'actual_display_1366x768', width: 1366, height: 768 },
  { name: 'desktop_1920x1080', width: 1920, height: 1080 },
  { name: 'desktop_1280x720', width: 1280, height: 720 },
  { name: 'tablet_768x1024', width: 768, height: 1024 },
  { name: 'mobile_390x844', width: 390, height: 844 },
];

const SCREENSHOT_DIR = '/home/kali/Desktop/cybergpt-main/docs/product/physical-verification';

(async () => {
  if (!fs.existsSync(SCREENSHOT_DIR)) fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

  const chromiumPath = '/usr/bin/chromium';
  const browser = await chromium.launch({ headless: true, executablePath: chromiumPath, args: ["--no-sandbox", "--disable-setuid-sandbox"] });
  const results = [];

  for (const vp of VIEWPORTS) {
    const context = await browser.newContext({
      viewport: { width: vp.width, height: vp.height },
    });
    const page = await context.newPage();
    const errors = [];
    page.on('console', (msg) => { if (msg.type() === 'error') errors.push(msg.text()); });
    page.on('pageerror', (err) => errors.push(err.message));

    await page.goto(APP_URL, { waitUntil: 'networkidle', timeout: 15000 });

    const title = await page.title();
    const hasChatInput = await page.locator('#chat-input, textarea').count() > 0;
    const hasSidebar = await page.locator('#sidebar, aside').count() > 0;
    const hasNavTabs = await page.locator('.nav-tab, [role="tab"]').count() > 0;
    const hasSendBtn = await page.locator('#chat-send, button[type="submit"]').count() > 0;
    const bodyText = await page.locator('body').innerText();
    const isBlank = bodyText.trim().length < 10;

    const shotPath = `${SCREENSHOT_DIR}/${vp.name}.png`;
    await page.screenshot({ path: shotPath, fullPage: true });

    results.push({
      viewport: vp.name, width: vp.width, height: vp.height, title,
      hasChatInput, hasSidebar, hasNavTabs, hasSendBtn, isBlank,
      consoleErrors: errors.length, screenshot: shotPath,
      pass: !isBlank && hasChatInput && hasSidebar && hasNavTabs && hasSendBtn && errors.length === 0,
    });
    await context.close();
  }

  await browser.close();
  console.log('='.repeat(70));
  console.log('RESPONSIVE VIEWPORT TEST RESULTS (physical-verification screenshots)');
  console.log('='.repeat(70));
  let allPass = true;
  for (const r of results) {
    console.log(`${r.pass ? 'PASS' : 'FAIL'} | ${r.viewport} (${r.width}x${r.height}) | errors=${r.consoleErrors} | blank=${r.isBlank} | chat=${r.hasChatInput} sidebar=${r.hasSidebar} nav=${r.hasNavTabs} send=${r.hasSendBtn}`);
    if (!r.pass) allPass = false;
  }
  console.log('='.repeat(70));
  console.log(`OVERALL: ${allPass ? 'ALL VIEWPORTS PASS' : 'SOME VIEWPORTS FAIL'}`);
  process.exit(allPass ? 0 : 1);
})();
