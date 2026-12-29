import { test } from 'node:test';
import assert from 'node:assert/strict';

const old = globalThis.$state;
globalThis.$state = Object.assign((value) => value, { raw: (value) => value });
const { EditController } = await import('../src/lib/edits.svelte.ts');
const { PanelPages, REST_MS } = await import('../src/lib/panel-page.svelte.ts');
const rest = (ms = REST_MS + 30) => new Promise((done) => setTimeout(done, ms));

test.after(() => {
  globalThis.$state = old;
});

/** A server that answers when the test says so. */
function server() {
  const before = globalThis.fetch;
  const asked = [];
  globalThis.fetch = (path, init) =>
    new Promise((resolve) =>
      asked.push({
        path,
        body: JSON.parse(init.body),
        refuse: (detail) => resolve(new Response(JSON.stringify({ detail }), { status: 409 })),
        answer: (body) => resolve(new Response(JSON.stringify(body), { status: 200 }))
      })
    );
  return { asked, stop: () => (globalThis.fetch = before) };
}

test('stencil preview reports locally while ordinary execution keeps global failures', async () => {
  const { asked, stop } = server();
  try {
    const edits = new EditController(() => '');
    const pages = new PanelPages();
    edits.error = 'An unrelated error';
    pages.show('stencil');
    pages.ask((signal) =>
      edits.look('/api/design/stencil', { ids: ['shape'], bridge_mm: 3, per_island: 2 }, signal)
    );
    await rest();
    assert.equal(asked[0].path, '/api/design/stencil');
    assert.deepEqual(asked[0].body, { ids: ['shape'], bridge_mm: 3, per_island: 2, preview: true });
    asked[0].refuse('No islands.');
    await rest(10);
    assert.equal(pages.refusal, 'No islands.');
    assert.equal(pages.preview, null);
    assert.equal(edits.error, 'An unrelated error');
    const made = edits.stencil(['shape'], 3, 2);
    await rest(5);
    assert.ok(!asked[1].body.preview, 'applying only looks');
    asked[1].refuse('No islands.');
    await made;
    assert.equal(edits.error, 'No islands.');
  } finally {
    stop();
  }
});

test('only the latest stencil preview may change the local result', async () => {
  const { asked, stop } = server();
  try {
    const edits = new EditController(() => '');
    const pages = new PanelPages();
    const look = async (bridge_mm) => {
      pages.ask((signal) => edits.look('/api/design/stencil', { ids: ['shape'], bridge_mm }, signal));
      await rest();
    };
    const state = () => ({ bridges: pages.preview?.bridges ?? null, refusal: pages.refusal });
    pages.show('stencil');
    await look(3);
    await look(4);
    asked[0].refuse('Old refusal');
    await rest(10);
    asked[1].answer({ bridges: 2, shapes: [] });
    await rest(10);
    assert.deepEqual(state(), { bridges: 2, refusal: null });
    await look(5);
    await look(6);
    asked[3].refuse('Current refusal');
    await rest(10);
    asked[2].answer({ bridges: 99, shapes: [] });
    await rest(10);
    assert.deepEqual(state(), { bridges: null, refusal: 'Current refusal' });
    await look(7);
    pages.close();
    asked[4].answer({ bridges: 99, shapes: [] });
    await rest(10);
    assert.deepEqual(state(), { bridges: null, refusal: null });
  } finally {
    stop();
  }
});
