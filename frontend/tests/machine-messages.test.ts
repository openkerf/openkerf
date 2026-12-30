/** A message of the machine is there in full, so somebody can read it and pass it on. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const base = process.env.OK_BASE ?? 'http://127.0.0.1:8092';
const up = await fetch(`${base}/api/gauntlet`).then((r) => r.ok, () => false);

test('a long fault is not cut off after one line', { skip: !up && !process.env.OK_REQUIRE_SERVER }, async () => {
	const browser = await chromium.launch();
	try {
		const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
		const long = `OSError: ${'a rather long path/'.repeat(12)}\nthe second line, the one that matters`;
		await page.routeWebSocket('**/api/ws', (ws) => {
			const server = ws.connectToServer();
			server.onMessage((m) => ws.send(m));
			setTimeout(
				() => ws.send(JSON.stringify({ type: 'signal', code: 'internal', origin: 'openkerf', args: [long], time: 1 })),
				600
			);
		});
		await page.goto(`${base}/?tab=job`);
		await page.locator('details.fold', { has: page.locator('.count') }).last().locator('summary').click();
		const said = page.locator('.events .args').first();
		await said.waitFor();
		assert.equal(await said.textContent(), long);
		const room = await said.evaluate((e) => [e.scrollWidth - e.clientWidth, e.scrollHeight - e.clientHeight]);
		assert.deepEqual(room, [0, 0]);
		if (process.env.OK_SHOT) await page.screenshot({ path: process.env.OK_SHOT });
	} finally {
		await browser.close();
	}
});
