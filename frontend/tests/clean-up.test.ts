/**
 * Small things that did not say what they did: a sign that vanished from a name, two
 * versions of one minute, "Failed to fetch", a job stopped at the machine that was "done".
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { gotThrough, type Job } from '../src/lib/api.ts';
import { dateTimes, noAnswer, t } from '../src/lib/i18n/core.ts';
import { refusedSigns } from '../src/lib/projects.svelte.ts';

test('a name says which signs it left out, each once', () => {
	assert.equal(refusedSigns('Kast 2/3 a:b/c'), '/ :');
	assert.equal(refusedSigns('Kast 2-3'), '');
});

test('versions of one minute say their seconds, the others do not', () => {
	const [a, b, c] = dateTimes(['2026-12-30T10:15:07Z', '2026-12-30T10:15:41Z', '2026-12-30T10:16:00Z']);
	assert.notEqual(a, b);
	assert.match(a, /:07/);
	assert.doesNotMatch(c, /:00\b.*:00|:16:00/);
});

test('a line that is gone is told in our words', () => {
	assert.equal(noAnswer(new TypeError('Failed to fetch')), t('error.serverGone'));
	assert.match(noAnswer(new Error('odd')), /odd/);
});

const job = (over: Partial<Job>): Job =>
	({ label: 'Lid', running: true, progress: 0.2, progress_basis: 'estimate', elapsed_seconds: 20, estimate_seconds: 100, ...over }) as Job;

test('80 % of the estimate is the line between done and ended', () => {
	assert.equal(gotThrough(job({ elapsed_seconds: 79 })), false);
	assert.equal(gotThrough(job({ elapsed_seconds: 79 }), 2), true);
	assert.equal(gotThrough(job({ progress_basis: 'steps', progress: 0.94 })), false);
	assert.equal(gotThrough(job({ progress_basis: 'steps', progress: 0.96 })), true);
});
