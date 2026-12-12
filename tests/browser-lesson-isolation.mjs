import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtemp, rm } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createInterface } from 'node:readline';

const { chromium } = createRequire(import.meta.url)('playwright');

// Run the real backend and Docker grader with disposable practice and progress files.
const directory = await mkdtemp(join(tmpdir(), 'pystep-browser-'));
const server = spawn(process.env.PYTHON || 'python', ['-u', '-c', `
import sys
from pathlib import Path

import ai_coach
import app
import progress

root = Path(sys.argv[1])
app.PRACTICE_ROOT = root / 'practice'
ai_coach.CONFIG_FILE = root / 'config.json'
ai_coach.ENV_FILE = root / '.env'
progress.PROGRESS_FILE = root / 'progress.json'
with app.ThreadingHTTPServer(('127.0.0.1', 0), app.PyCoachHandler) as server:
    print(f'http://127.0.0.1:{server.server_port}')
    server.serve_forever()
`, directory], {
  env: {
    ...process.env,
    PYCOACH_ALLOW_LOCAL: '0', GEMINI_API_KEY: '', DEEPSEEK_API_KEY: '', OPENAI_API_KEY: '',
  },
  stdio: ['ignore', 'pipe', 'inherit'],
});
const serverExit = once(server, 'close');
const lines = createInterface({ input: server.stdout });

async function holdResponse(page, path) {
  const release = Promise.withResolvers();
  const pattern = `**${path}`;
  const hold = async route => {
    await release.promise;
    await route.continue();
  };
  await page.route(pattern, hold);
  return {
    requested: page.waitForRequest(request => new URL(request.url()).pathname === path)
      .then(request => request.postDataJSON()),
    async deliver() {
      const received = page.waitForResponse(response => new URL(response.url()).pathname === path);
      release.resolve();
      const response = await received;
      assert.ok(response.ok(), `${path} returned ${response.status()}`);
      await response.finished();
      await page.unroute(pattern, hold);
      // Let the page process the resolved fetch before checking that no stale UI appeared.
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    },
  };
}

let browser;
try {
  const [origin] = await once(lines, 'line', { signal: AbortSignal.timeout(10_000) });
  browser = await chromium.launch();
  const page = await browser.newPage();
  page.setDefaultTimeout(12_000);
  await page.goto(origin);
  await page.locator("#resume").click();
  const lessons = page.locator('#lessonSelect');
  const quiz = page.locator('#quizBtn');
  const grade = page.locator('#gradeQuizCodeBtn');
  const run = page.locator('#runBtn');
  const terminal = page.locator('#terminalOut');

  await lessons.selectOption('L01_vars');
  const oldQuiz = await holdResponse(page, '/api/quiz');
  await quiz.click();
  assert.equal((await oldQuiz.requested).lesson_id, 'L01_vars');
  await lessons.selectOption('L02_input');
  await oldQuiz.deliver();
  assert.equal(await grade.count(), 0, 'Delayed quiz appeared on another lesson');
  assert.ok(await quiz.isEnabled());

  await lessons.selectOption('L01_vars');
  await quiz.click();
  await grade.waitFor();
  await lessons.selectOption('L02_input');
  assert.equal(await grade.count(), 0, 'Previous quiz still accepts submissions after switching');

  await lessons.selectOption('L01_vars');
  await quiz.click();
  await page.locator('#quizCodeInput').fill('tool = "Python"\nprint(f"我在学 {tool}")');
  const oldGrade = await holdResponse(page, '/api/quiz/grade_code');
  await grade.click();
  assert.equal((await oldGrade.requested).lesson_id, 'L01_vars');
  await lessons.selectOption('L02_input');
  await quiz.click();
  await grade.waitFor();
  await oldGrade.deliver();
  assert.equal(await page.locator('#quizCodeResult').textContent(), '');
  const bootstrap = await page.request.get(`${origin}/api/bootstrap`);
  const { progress } = await bootstrap.json();
  assert.equal(progress.lessons.L01_vars.quiz_passed, true);
  assert.notEqual(progress.lessons.L02_input?.quiz_passed, true);

  await lessons.selectOption('free_lab');
  await page.locator('#codeEditor').fill('print("old lesson output")');
  const oldRun = await holdResponse(page, '/api/run');
  await run.click();
  assert.equal((await oldRun.requested).lesson_id, 'free_lab');
  await lessons.selectOption('L01_vars');
  const currentRun = await holdResponse(page, '/api/run');
  await page.locator('#codeEditor').fill('print("current lesson output")');
  await run.click();
  assert.equal((await currentRun.requested).lesson_id, 'L01_vars');
  await oldRun.deliver();
  assert.ok(await run.isDisabled(), 'Old run unlocked the active run button');
  assert.doesNotMatch(await terminal.textContent(), /old lesson output/);
  assert.equal(await page.locator('#stepCount').textContent(), '0');
  await currentRun.deliver();
  assert.match(await terminal.textContent(), /current lesson output/);
  assert.equal(await page.locator('#stepCount').textContent(), '1');
  assert.ok(await run.isEnabled());

  console.log('PASS: stale quiz, original-lesson grade in Docker, and overlapping run isolation');
} finally {
  try {
    if (browser) await browser.close();
  } finally {
    lines.close();
    server.kill();
    await serverExit;
    await rm(directory, { recursive: true, force: true });
  }
}
