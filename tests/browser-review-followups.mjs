async (page) => {
  // Run against a disposable loopback PyStep instance and a fresh browser profile.
  if (await page.locator("#learn").isVisible()) await page.locator("#resume").click();
  const code = page.getByRole('textbox', { name: '在此编写 Python 代码' });
  const stdin = page.getByRole('textbox', { name: '模拟输入' });
  const lessons = page.getByRole('combobox', { name: '选择练习关卡' });
  const trace = page.getByRole('button', { name: '单步追踪', exact: true });
  const check = (ok, message) => { if (!ok) throw new Error(message); };

  await lessons.selectOption('L01_vars');
  // Change both fields and switch synchronously, before the debounce can fire.
  await page.evaluate(() => {
    for (const [id, value] of [['codeEditor', 'print("draft")'], ['stdinBox', 'draft input']]) {
      const element = document.getElementById(id);
      element.value = value;
      element.dispatchEvent(new Event('input', { bubbles: true }));
    }
    const select = document.getElementById('lessonSelect');
    select.selectedIndex = 1;
    select.dispatchEvent(new Event('change', { bubbles: true }));
  });
  check(await code.inputValue() !== 'print("draft")', 'next lesson inherited previous draft');
  await lessons.selectOption('L01_vars');
  check(await code.inputValue() === 'print("draft")', 'code draft lost on immediate switch');
  check(await stdin.inputValue() === 'draft input', 'stdin draft lost on immediate switch');

  let release;
  let notify;
  const gate = new Promise(resolve => { release = resolve; });
  const reached = new Promise(resolve => { notify = resolve; });
  await page.route('**/api/trace', async route => {
    notify();
    await gate;
    await route.continue();
  }, { times: 1 });
  try {
    await trace.click();
    await Promise.race([reached, new Promise((_, reject) => {
      setTimeout(() => reject(new Error('trace request did not start')), 6000);
    })]);
    await lessons.selectOption({ index: 1 });
    const oldResponse = page.waitForResponse(r => r.url().endsWith('/api/trace'), { timeout: 15000 });
    release();
    await oldResponse;
    // Let the resolved fetch and render microtasks finish.
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    check((await page.locator('#traceCount').textContent()) === '0', 'previous lesson trace appeared');
    check(await trace.isEnabled(), 'trace button remained disabled after switching');
  } finally {
    release();
  }

  await code.fill('print("<example>")');
  await trace.click();
  await page.locator('#traceLastBtn').waitFor();
  await page.locator('#traceLastBtn').click();
  check((await page.locator('#traceLineLabel').textContent()).startsWith('L'), 'trace line label missing');
  check((await page.locator('#traceBody pre').textContent()).includes('<example>'), 'trace output not rendered as text');

  const bootstrap = await page.request.get(new URL('/api/bootstrap', page.url()).href);
  const first = (await bootstrap.json()).lessons[0];
  await lessons.selectOption(first.id);
  await code.fill('    ' + first.reference_code);
  await page.getByRole('button', { name: '对照参考写法（Diff）' }).click();
  await page.locator('#coachBody .diff-ln.add').first().waitFor();
  check(!(await page.locator('#coachBody').textContent()).includes('完全一致'), 'indented code reported identical');
  return 'PASS: immediate draft save, stale trace isolation, Docker trace text, indentation diff';
}
