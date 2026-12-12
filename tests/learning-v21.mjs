// Run with node --test tests/learning-v21.mjs. No Docker or browser required.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const html = readFileSync(new URL('../web/index.html', import.meta.url), 'utf8');
function section(from, to) {
  const start = html.indexOf(from);
  const end = html.indexOf(to, start);
  assert.ok(start >= 0 && end > start, 'missing script section ' + from);
  return html.slice(start, end);
}

const lessons = ['A', 'B', 'free_lab'].map(id => ({ id, starter_code: id + ' starter', tips: '' }));
const plan = vm.runInNewContext(section('function recommend(', 'function renderCourses(') + '\nrecommend');
const weak = {
  weak_spots: [{ last_lesson_id: 'B', code: 'condition', label: 'if', count: 3 }],
  mistakes: { recent: [{ lesson_id: 'B', code: 'condition', date: '2026-01-02' }] }
};

test('unresolved mistakes have priority over the normal sequence', () => {
  assert.equal(plan(lessons, {}).lesson.id, 'A');
  assert.equal(plan(lessons, weak).lesson.id, 'B');
  const stats = { B: { run_passed: true, last_passed_at: '2026-01-01' } };
  assert.equal(plan(lessons, { ...weak, lessons: stats }).lesson.id, 'B');
  stats.B.last_passed_at = '2026-01-03';
  assert.equal(plan(lessons, { ...weak, lessons: stats }).lesson.id, 'A');
});

test('after core tasks, review missing quizzes, then suggest the lab', () => {
  const stats = { A: { run_passed: true }, B: {} };
  assert.equal(plan(lessons, { lessons: stats }).lesson.id, 'B');
  stats.B.run_passed = true;
  assert.equal(plan(lessons, { lessons: stats }).lesson.id, 'A');
  stats.A.quiz_passed = stats.B.quiz_passed = true;
  assert.equal(plan(lessons, { lessons: stats }).lesson.id, 'free_lab');
});

function workspace() {
  const fields = {}, storage = new Map(), pending = [];
  const $ = id => fields[id] ??= { value: '' };
  const noop = () => {};
  const state = { lessons, lessonEpoch: 0, fileRequest: 0, draftTimer: null };
  const ctx = {
    state, $, LAST_LESSON: 'last', clearInterval, clearTimeout, setTimeout,
    localStorage: { getItem: key => storage.get(key) ?? null, setItem: (k, v) => storage.set(k, v) },
    runStaticCheckNow: noop, renderLessonMap: noop, renderSteps: noop, renderLiveCheck: noop,
    esc: String, api: () => new Promise(resolve => pending.push(resolve))
  };
  vm.runInNewContext([
    section('function saveDraftNow()', 'function clearDraftForLesson('),
    section('function selectLesson(', 'function updateApiUi('),
    section('function stopWatching()', 'async function bootstrap()')
  ].join('\n'), ctx);
  ctx.selectLesson('A');
  $('localFileSelect').value = 'A.py';
  $('watchFileToggle').checked = true;
  state.syncedCode = $('codeEditor').value;
  return { ctx, $, state, pending, storage };
}

test('late file response cannot replace another lesson or block its watcher', async () => {
  const { ctx, $, state, pending } = workspace();
  const delayed = ctx.loadSelectedLocalFile(true);
  ctx.selectLesson('B');
  assert.equal($('watchFileToggle').checked, false);
  assert.equal($('localFileSelect').value, '');
  assert.equal(state.reading, null);
  $('localFileSelect').value = 'B.py';
  state.syncedCode = $('codeEditor').value;
  const next = ctx.loadSelectedLocalFile(true);
  pending[0]({ mtime: 2, code: 'from A' });
  await delayed;
  assert.equal($('codeEditor').value, 'B starter');
  assert.equal(state.reading, state.fileRequest);
  pending[1]({ mtime: 3, code: 'from B' });
  await next;
  assert.equal($('codeEditor').value, 'from B');
  ctx.flushDraft();
});

test('editing during a file read pauses sync and keeps the draft', async () => {
  const { ctx, $, pending } = workspace();
  const request = ctx.loadSelectedLocalFile(true);
  $('codeEditor').value = 'my draft';
  pending[0]({ mtime: 4, code: 'disk change' });
  await request;
  assert.equal($('codeEditor').value, 'my draft');
  assert.equal($('watchFileToggle').checked, false);
  assert.match($('syncStatus').textContent, /已暂停/);
});

test('quick lesson switches flush and restore independent code and input', () => {
  const { ctx, $, storage } = workspace();
  $('codeEditor').value = 'print(input())';
  $('stdinBox').value = '42';
  ctx.scheduleDraftSave();
  ctx.selectLesson('B');
  assert.equal($('codeEditor').value, 'B starter');
  assert.equal($('stdinBox').value, '');
  ctx.selectLesson('A');
  assert.equal(storage.get('last'), 'A');
  assert.equal($('codeEditor').value, 'print(input())');
  assert.equal($('stdinBox').value, '42');
});
