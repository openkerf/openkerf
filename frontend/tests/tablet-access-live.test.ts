/**
 * A tablet let in: the switch on the computer, the link out of the QR code on the tablet, and
 * a code that is no longer the right one. In a real browser, because half of it is the router.
 *
 *   python gauntlet/scratch_server.py --ruida-emulator --frontend build
 *   OK_BASE=http://127.0.0.1:8092 node --test tests/tablet-access-live.test.ts
 */
import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';

const BASE = process.env.OK_BASE ?? 'http://127.0.0.1:8092';
const up = await fetch(`${BASE}/api/access`).then((r) => r.ok, () => false);
if (!up && process.env.OK_REQUIRE_SERVER) throw new Error(`no scratch server on ${BASE}`);

const change = (path: string, method: string, body?: object) =>
	fetch(`${BASE}/api/access${path}`, {
		method,
		headers: { 'Content-Type': 'application/json' },
		body: body && JSON.stringify(body)
	}).then((r) => r.json());

// eslint-disable-next-line @typescript-eslint/no-explicit-any
let browser: any;
before(async () => {
	if (up) browser = await (await import('playwright')).chromium.launch();
});
after(async () => {
	if (!up) return;
	await change('', 'PUT', { open: false });
	await browser?.close();
});

const page = async (width: number, height: number) => {
	const context = await browser.newContext({ viewport: { width, height }, hasTouch: width < 1200 });
	context.setDefaultTimeout(15_000);
	await context.addInitScript(() => localStorage.setItem('openkerf.language', 'en'));
	return context.newPage();
};

test('a tablet comes in by the QR code, and by the field when the code has changed', { skip: !up }, async (t) => {
	const here = await page(1440, 900);
	await here.goto(`${BASE}/?tab=design`);
	await here.getByRole('button', { name: 'Use on a tablet' }).click();
	await here.getByRole('button', { name: 'Let a tablet in' }).click();
	const dialog = here.getByRole('dialog');
	await dialog.locator('svg.qr, [role=alert]').first().waitFor();
	const now = await change('', 'GET');
	if (!now.open) return t.skip('this computer is on no network');
	assert.match(await dialog.innerText(), new RegExp(now.code));

	const tablet = await page(1024, 768);
	await tablet.goto(`${now.url}?tab=job#code=${now.code}`);
	const rectangle = tablet.locator('.rail button.tool').nth(1);
	await tablet.waitForFunction(() => !location.hash);
	await tablet.waitForFunction(() => !(document.querySelectorAll('.rail button.tool')[1] as HTMLButtonElement)?.disabled);
	assert.equal(await tablet.locator('#token').count(), 0);
	assert.equal(await tablet.getByRole('button', { name: 'Use on a tablet' }).count(), 0);

	// Before, the field came back only after a refused machine action, and never by itself.
	await dialog.getByRole('button', { name: 'New access code' }).click();
	await dialog.getByText('The old code no longer works.').waitFor();
	const field = tablet.locator('#token');
	await field.waitFor();
	assert.equal(await rectangle.isEnabled(), false);
	const save = tablet.locator('.token-row button');
	const [button, card] = [await save.boundingBox(), await tablet.locator('.card.token').boundingBox()];
	assert.ok(button.x + button.width <= card.x + card.width, 'Save sticks out of its card');

	const { code } = await change('', 'GET');
	await field.fill(code.toLowerCase().replace('-', ''));
	await save.tap();
	await field.waitFor({ state: 'detached' });
	assert.equal(await rectangle.isEnabled(), true);
});
