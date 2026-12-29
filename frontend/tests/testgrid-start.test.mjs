/**
 * One way to start a job (part 4, windows).
 *
 * The test grid window used to send its own `/api/job/start`, past the lid, the
 * extraction and the warnings of the Burn tab. What its button then had to check for
 * itself (is the machine there, is this the work that is on the screen) is now checked
 * where every job starts: `Controller.start` (`start-connection.test.ts`) and
 * `JobControls` (`start-other-work.test.ts`). Pinned here is that no second start comes
 * back, and what the window still sends: the outline, with the work it is about.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';

const src = fileURLToPath(new URL('../src/', import.meta.url));
const read = (file) => readFileSync(join(src, file), 'utf8');

test('only the controller starts a job, and only the Burn tab asks it to', () => {
  const files = readdirSync(src, { recursive: true, encoding: 'utf8' }).filter((f) => /\.(ts|svelte)$/.test(f));
  const code = (f) => read(f).replace(/^\s*(\*|\/\/).*$/gm, '');
  assert.deepEqual(files.filter((f) => code(f).includes('/api/job/start')), ['lib/control.svelte.ts']);
  assert.deepEqual(files.filter((f) => /control\.start\(/.test(code(f))), ['lib/components/JobControls.svelte']);
  // From the grid it is the first press: it opens the check, and starts nothing.
  const asked = read('lib/components/JobControls.svelte').match(/if \(!gridRun\.asked[\s\S]*?\n\t}\);/)?.[0];
  assert.match(asked, /preparedWork !== shown\.work/, 'the check opens before it is about this grid');
  assert.match(asked, /arm\(\)/);
  assert.doesNotMatch(asked, /start/i);
});

test('the outline of the test grid says which work it is about', async () => {
  const handler = read('lib/components/TestGrid.svelte').match(/async function machineActie\([\s\S]*?\n\t}\n/)?.[0];
  assert.ok(handler);
  const plain = ts.transpileModule(handler, { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText;
  const sent = [];
  const fixture = new Function('fetch', 'localStorage', `
    const t = (key) => key;
    let naarMachine = null, machineError = null, boardWork = 'the board';
    const drawnBox = {x: 30, y: 40, width: 56, height: 55};
    const shown = {meant: 'nothing seen yet', refused: () => false};
    ${plain}
    return {run: machineActie, error: () => machineError};
  `)(async (path, init) => {
    if (path === '/api/machine/origin') return new Response('{"origin": {"x_mm": 5, "y_mm": 7}}');
    sent.push([path, JSON.parse(init.body)]);
    return new Response('{}');
  }, { getItem: () => null });
  await fixture.run('/api/machine/frame', 'frame', 'frame-ready');
  assert.deepEqual(sent, [
    // Its own box, not everything on the bed; the zero point is where the work burns from.
    ['/api/machine/frame', { work: 'the board', x_mm: 35, y_mm: 47, width_mm: 56, height_mm: 55 }]
  ]);
  assert.equal(fixture.error(), null);
});
