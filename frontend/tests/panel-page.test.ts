/**
 * Which picture a page of the panel may show, and when it goes.
 *
 * Run: `node --test frontend/tests/panel-page.test.ts`. What a browser is needed for is in
 * `panel-page-live.test.ts`.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';

(globalThis as Record<string, unknown>).$state = Object.assign(<T>(value: T) => value, {
	raw: <T>(value: T) => value
});
const { PanelPages, REST_MS } = await import('../src/lib/panel-page.svelte.ts');
type Preview = import('../src/lib/panel-page.svelte.ts').Preview;

const rest = (ms = REST_MS + 30) => new Promise((done) => setTimeout(done, ms));
const picture = (path: string): Preview => ({ shapes: [{ id: 'a', path, x_mm: 0, y_mm: 0 }] });

/** Questions that stay open until the test answers them, in the order it likes. */
function questions() {
	const asked: { answer: (p: Preview | null) => void; refuse: (why: string) => void; signal: AbortSignal }[] = [];
	const run = (signal: AbortSignal) =>
		new Promise<Preview | null>((answer, fail) =>
			asked.push({ answer, refuse: (why) => fail(new Error(why)), signal })
		);
	return { asked, run };
}

test('twenty changes in a row are one question', async () => {
	const pages = new PanelPages();
	const { asked, run } = questions();
	pages.show('corners');
	for (let i = 0; i < 20; i++) pages.ask(run);
	assert.equal(asked.length, 0, 'it asks before the value has been still');
	await rest();
	assert.equal(asked.length, 1);
	assert.equal(pages.working, true);
	asked[0].answer(picture('one'));
	await rest(5);
	assert.equal(pages.preview?.shapes[0].path, 'one');
	assert.equal(pages.working, false);
});

test('a late answer never replaces a newer one, and neither does a late refusal', async () => {
	const pages = new PanelPages();
	const { asked, run } = questions();
	pages.show('stencil');
	for (let i = 0; i < 3; i++) {
		pages.ask(run);
		await rest();
	}
	assert.equal(asked[0].signal.aborted, true, 'the server goes on with a question nobody has');
	asked[2].answer(picture('newest'));
	await rest(5);
	asked[0].answer(picture('old'));
	asked[1].refuse('Old refusal');
	await rest(5);
	assert.equal(pages.preview?.shapes[0].path, 'newest');
	assert.equal(pages.refusal, null);
});

test('the picture stays while a newer one is on its way, and a refusal takes it away', async () => {
	const pages = new PanelPages();
	const { asked, run } = questions();
	pages.show('offset');
	pages.ask(run);
	await rest();
	asked[0].answer(picture('one'));
	await rest(5);
	pages.ask(run);
	assert.equal(pages.preview?.shapes[0].path, 'one', 'the bed blinks with every step');
	await rest();
	asked[1].refuse('This distance leaves nothing.');
	await rest(5);
	assert.equal(pages.preview, null);
	assert.equal(pages.refusal, 'This distance leaves nothing.');
	pages.ask(run);
	await rest();
	asked[2].answer(picture('good again'));
	await rest(5);
	assert.equal(pages.refusal, null);
});

for (const [name, leave] of [
	['closing the page', (p: InstanceType<typeof PanelPages>) => p.close()],
	['another page', (p: InstanceType<typeof PanelPages>) => p.show('text')],
	['another selection', (p: InstanceType<typeof PanelPages>) => p.drop()]
] as const)
	test(`${name} takes the picture away, and an answer on its way does not bring it back`, async () => {
		const pages = new PanelPages();
		const { asked, run } = questions();
		pages.show('corners');
		pages.ask(run);
		await rest();
		asked[0].answer(picture('one'));
		await rest(5);
		pages.ask(run);
		await rest();
		leave(pages);
		assert.equal(pages.preview, null);
		assert.equal(pages.working, false);
		asked[1].answer(picture('too late'));
		await rest(5);
		assert.equal(pages.preview, null);
		assert.equal(asked[1].signal.aborted, true);
	});

test('a question that was only waiting is never asked once the page is closed', async () => {
	const pages = new PanelPages();
	const { asked, run } = questions();
	pages.show('corners');
	pages.ask(run);
	pages.close();
	await rest();
	assert.equal(asked.length, 0);
	assert.equal(pages.open, null);
});

test('what was filled in is there again when the page opens again', () => {
	const pages = new PanelPages();
	pages.show('corners');
	pages.corners.size = '7';
	pages.newText.text = 'Hallo';
	pages.close();
	pages.show('corners');
	assert.equal(pages.corners.size, '7');
	assert.equal(pages.newText.text, 'Hallo');
});

test('while the edit itself runs nothing more is asked, and the picture stays', async () => {
	const pages = new PanelPages();
	const { asked, run } = questions();
	pages.show('offset');
	pages.follow('a', run);
	await rest();
	asked[0].answer(picture('two'));
	await rest(5);
	// Apply is pressed while the picture of a newer value is still being worked out.
	pages.follow('a', run);
	await rest();
	pages.hold();
	assert.equal(asked[1].signal.aborted, true, 'the server goes on with a picture nobody will see');
	pages.follow('a', run);
	pages.follow('a,b', run);
	await rest();
	assert.equal(asked.length, 2, 'the design that changes under the page asked for a picture');
	assert.equal(pages.preview?.shapes[0].path, 'two');
	assert.equal(pages.working, true);
	// Refused, or gone wrong without a word: the page works again.
	pages.release();
	pages.follow('a', run);
	await rest();
	assert.equal(asked.length, 3);
	pages.hold();
	pages.refuse('Too big');
	pages.follow('a', run);
	await rest();
	assert.equal(asked.length, 4);
});
