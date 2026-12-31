import { readFileSync } from 'node:fs';
import { Script, runInNewContext } from 'node:vm';
import { test } from 'node:test';
import assert from 'node:assert/strict';

const html = readFileSync(new URL('../IssueKing_Studio.html', import.meta.url), 'utf8');
const scripts = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
const executable = scripts.filter(([, attrs]) => !/\btype\s*=\s*["']application\/json/i.test(attrs)).map(([, , body]) => body);
test('HTML contains an accessible title and a script', () => {
  assert.match(html, /<title>[^<]+<\/title>/i);
  assert.ok(executable.length > 0);
});
test('Inline JavaScript parses without syntax errors', () => {
  for (const source of executable) new Script(source);
});
test('Generate scene plan and reject an overly long script', () => {
  const source = executable.join('\n');
  const begin = source.indexOf('function generate(first=false)');
  const end = source.indexOf('function draw(', begin);
  assert.ok(begin >= 0 && end > begin);
  const context = {
    topic: {value: 'Quality control'}, scriptBox: {value: 'First scene. Second scene.'},
    duration: {value: '20'}, ratio: 1, stylePick: 0, p: null,
    indexOfChoice: x => x, init() {}, msg: x => {context.message = x}
  };
  runInNewContext(source.slice(begin, end) + '\ngenerate(true)', context);
  assert.equal(context.p.title, 'Quality control');
  assert.deepEqual(Array.from(context.p.lines), ['Quality control', 'First scene.', 'Second scene.']);
  assert.equal(context.p.duration, 20);
  context.duration.value = '2';
  runInNewContext(source.slice(begin, end) + '\ngenerate(true)', context);
  assert.match(context.message, /대본이 길어요/);
  assert.equal(context.p.duration, 20);
});
