/**
 * One word per concept and short texts, in both languages.
 *
 * Run: `node --test frontend/tests/wording.test.ts`
 *
 * The owner chose fixed words and short texts on 28 December 2026. What was measured that
 * day: 258 of 2,368 Dutch texts held a word that had to go, one thing had up to four names,
 * and 227 texts were longer than 20 words. A list in a document does not keep that so; the
 * next feature brings its own words along. So the list is data (`wording.ts`), and this test
 * holds every message of both catalogues to it.
 *
 * An exception is possible and needs its reason, in `KEEPS` (an old word stays) or `LONGER`
 * (safety or loss of work needs more words). An exception nobody needs any more fails too:
 * a list that only grows stops being read.
 * The refusals of the API (`api.*`) are held to the same rules as everything else.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { en } from '../src/lib/i18n/en.ts';
import { nl } from '../src/lib/i18n/nl.ts';
import { FIRST_PERSON, KEEPS, LIMIT, LONGER, WORDS, forms, kindOf, usedAt, words } from './wording.ts';

const CATALOGUES = { en, nl } as Record<'en' | 'nl', Record<string, unknown>>;
type Language = keyof typeof CATALOGUES;
const LANGUAGES: Language[] = ['en', 'nl'];

/** What the app fills in is not our wording: `{engine}` in a message is a name, not a word. */
const written = (text: string) => text.replace(/\{[^{}]*\}/g, '…');

function oldWords(key: string, language: Language): string[] {
	return forms(CATALOGUES[language][key]).flatMap((text) => {
		const said = WORDS.filter((word) => word.goes[language].some((rule) => rule.test(written(text)))).map(
			(word) => `${language} ${key}: “${text}” — ${word.concept} is “${word[language]}”`
		);
		if (FIRST_PERSON[language].test(written(text)))
			said.push(`${language} ${key}: “${text}” — the app does not say “I” or “we”`);
		return said;
	});
}

function tooLong(key: string, language: Language): string[] {
	const kind = kindOf(key);
	return forms(CATALOGUES[language][key])
		.filter((text) => words(text) > LIMIT[kind])
		.map(
			(text) =>
				`${language} ${key}: ${words(text)} words, a ${kind} has at most ${LIMIT[kind]} — “${text}” (${usedAt(key)[0] ?? 'refusal'})`
		);
}

const both = (keys: string[], rule: (key: string, language: Language) => string[]) =>
	keys.flatMap((key) => LANGUAGES.flatMap((language) => rule(key, language)));

const every = Object.keys(en);

const none = (found: string[]) =>
	assert.equal(found.length, 0, `${found.length} text(s):\n${found.join('\n')}`);

test('no text holds a word that goes', () => {
	none(both(every.filter((key) => !(key in KEEPS)), oldWords));
});

test('no text is longer than its place allows', () => {
	none(both(every.filter((key) => !(key in LONGER)), tooLong));
});

test('one thought per sentence: no dash glues two together', () => {
	none(
		both(every, (key, language) =>
			forms(CATALOGUES[language][key])
				.filter((text) => / [—–] /.test(text))
				.map((text) => `${language} ${key}: “${text}”`)
		)
	);
});

test('every exception still exists, is still needed and has a reason', () => {
	const wrong: string[] = [];
	for (const [name, list, rule] of [
		['KEEPS', KEEPS, oldWords],
		['LONGER', LONGER, tooLong]
	] as const)
		for (const [key, reason] of Object.entries(list)) {
			if (!(key in en)) wrong.push(`${name}: ${key} is not a message any more`);
			else if (!both([key], rule).length) wrong.push(`${name}: ${key} does not need an exception any more`);
			if (reason.trim().split(/\s+/).length < 3) wrong.push(`${name}: ${key} has no reason`);
		}
	none(wrong);
});

test('the word list in DESIGN.md is this word list', async () => {
	const { readFileSync } = await import('node:fs');
	const design = readFileSync(new URL('../../DESIGN.md', import.meta.url), 'utf8');
	const missing = WORDS.filter((word) => !design.includes(`| ${word.concept} | ${word.en} | ${word.nl} |`));
	none(missing.map((word) => `| ${word.concept} | ${word.en} | ${word.nl} | is not in DESIGN.md`));
});
