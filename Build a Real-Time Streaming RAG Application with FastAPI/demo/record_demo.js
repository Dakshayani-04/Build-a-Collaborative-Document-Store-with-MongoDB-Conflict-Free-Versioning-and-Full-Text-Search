const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const outDir = path.join(__dirname, 'videos');
  if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });

  // Launch non-headless for a nicer visible capture; set slowMo to make interactions clear
  const browser = await chromium.launch({ headless: false, slowMo: 40 });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
    recordVideo: { dir: outDir, size: { width: 1280, height: 720 } }
  });

  const page = await context.newPage();
  console.log('Opening app at http://localhost:3000 — ensure frontend is running');
  await page.goto('http://localhost:3000', { waitUntil: 'networkidle' });
  // Wait a bit for animations/UI to settle
  await page.waitForTimeout(1500);

  // Try to upload a sample doc if the page has a file input
  try {
    const uploadSelector = 'input[type=file]';
    if (await page.$(uploadSelector)) {
      const samplePath = path.join(__dirname, 'sample_doc.txt');
      if (fs.existsSync(samplePath)) {
        console.log('Uploading sample_doc.txt');
        await page.setInputFiles(uploadSelector, samplePath);
        const uploadBtn = await page.$('button:has-text("Upload")') || await page.$('button[type=submit]');
        if (uploadBtn) {
          await uploadBtn.click();
          // wait longer so ingestion + worker can process (adjust as needed)
          await page.waitForTimeout(7000);
        }
      } else {
        console.log('No sample_doc.txt found — skipping upload');
      }
    } else {
      console.log('No file input on page — skipping upload');
    }
  } catch (e) {
    console.error('Upload flow error', e);
  }

  // Attempt to run a query
  try {
    const querySelector = 'textarea[name="query"], input[name="query"], input[placeholder*=\"Ask\"], textarea[placeholder*=\"Ask\"]';
    const qEl = await page.$(querySelector);
    if (qEl) {
      console.log('Filling query input');
      // Type slowly for a nicer recording
      await qEl.click();
      await qEl.fill('');
      const text = 'Summarize the uploaded document in two sentences.';
      for (const ch of text) {
        await qEl.type(ch);
      }
      const submitBtn = await page.$('button:has-text("Send")') || await page.$('button:has-text("Query")') || await page.$('button[type=submit]');
      if (submitBtn) {
        await submitBtn.click();
      } else {
        await qEl.press('Enter');
      }
      // Wait for streaming output to appear (adjust selectors if your app differs)
      await page.waitForTimeout(500);
      await page.waitForSelector('.streamed-token, .response, .rag-result, .output', { timeout: 15000 }).catch(()=>{});
      // Let the streaming finish a bit
      await page.waitForTimeout(8000);
    } else {
      console.log('No obvious query input found — attempting to click any sample query');
      await page.click('text=Example').catch(()=>{});
    }
  } catch (e) {
    console.error('Query flow error', e);
  }

  // Wait for streaming content to appear
  console.log('Waiting for response to stream (15s)');
  await page.waitForTimeout(15000);

  // Give a little extra time for video to flush and to let final UI animations complete
  await page.waitForTimeout(3000);

  await context.close();
  await browser.close();

  // Find newest video file and copy to known name
  const files = fs.readdirSync(outDir)
    .map(f => ({ f, m: fs.statSync(path.join(outDir, f)).mtime }))
    .sort((a, b) => b.m - a.m);

  if (files.length) {
    const src = path.join(outDir, files[0].f);
    const dest = path.join(outDir, 'video.webm');
    fs.copyFileSync(src, dest);
    console.log('Saved video to', dest);
  } else {
    console.log('No video files produced in', outDir);
  }
})();
