/**
 * A notice that is on the screen follows the language.
 *
 * It is kept as text, and used to stay in the language it was made in: "3 vormen gesplitst"
 * between English buttons, until somebody closed it.
 */
import { test, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { again, apiError, bindLanguage, keep, noAnswer, t, translateCode } from '../src/lib/i18n/core.ts';
import { en } from '../src/lib/i18n/en.ts';
import { nl } from '../src/lib/i18n/nl.ts';

afterEach(() => bindLanguage(() => 'en'));

const inDutch = <T>(run: () => T): T => {
	bindLanguage(() => 'nl');
	try {
		return run();
	} finally {
		bindLanguage(() => 'en');
	}
};

test('a notice is said again in the language of now, and back', () => {
	const kept = keep(() => t('notice.split.nothing'));
	assert.equal(again(kept), en['notice.split.nothing']);
	assert.equal(inDutch(() => again(kept)), nl['notice.split.nothing']);
	assert.equal(again(kept), en['notice.split.nothing']);
});

test('a refusal of the API too, with its values in the notation of the reader', () => {
	const answer = new Response(null, {
		headers: { 'X-OpenKerf-Error': 'draw.noOffset' }
	});
	const english = apiError(answer, 'The sentence of the API.');
	assert.equal(english, en['api.draw.noOffset']);
	assert.equal(inDutch(() => again(english)), nl['api.draw.noOffset']);
	const coded = translateCode('corners.none', 'No corner.');
	assert.equal(inDutch(() => again(coded)), nl['api.corners.none']);
});

test('what was not made here stays as it is', () => {
	inDutch(() => {
		assert.equal(again('Birch 3 mm'), 'Birch 3 mm');
		assert.equal(again(null), null);
		assert.equal(again(''), '');
		assert.equal(again(translateCode(null, 'A line of the engine.')), 'A line of the engine.');
	});
	const lost = noAnswer(new Error('Failed to fetch'));
	assert.ok(lost.includes('Failed to fetch'));
	assert.notEqual(inDutch(() => again(lost)), lost);
});

test('the newest hundreds are remembered, and not every one there ever was', () => {
	const first = keep(() => `first ${t('common.close')}`);
	for (let n = 0; n < 150; n++) keep(() => `${n} ${t('common.close')}`);
	assert.notEqual(inDutch(() => again(first)), first);
	for (let n = 150; n < 400; n++) keep(() => `${n} ${t('common.close')}`);
	assert.equal(inDutch(() => again(first)), first);
});

/**
 * The library, the test grid and the set-up pages kept their refusals as finished text, so
 * they stayed in the old language. Two halves: made with `keep`, and shown with `again`.
 */
test('every refusal on a screen is made with keep and shown with again', () => {
	const root = new URL('../src/', import.meta.url).pathname;
	const wrong: string[] = [];
	for (const name of readdirSync(root, { recursive: true }) as string[]) {
		if (!/\.(svelte|ts)$/.test(name) || name.includes('i18n/')) continue;
		const text = readFileSync(join(root, name), 'utf8');
		for (const pattern of [
			/>\{(?:\w+\.)?\w*[eE]rror\}</g,
			/\b\w*[eE]rror = t\(/g,
			/detail\s*\?\?\s*t\(/g
		])
			for (const found of text.matchAll(pattern)) wrong.push(`${name}: ${found[0]}`);
	}
	assert.deepEqual(wrong, []);
});

test('a fallback of our own in apiError follows the language too', () => {
	const kept = apiError(new Response(null), () => t('result.align.failed'));
	assert.equal(kept, en['result.align.failed']);
	assert.equal(inDutch(() => again(kept)), nl['result.align.failed']);
});
