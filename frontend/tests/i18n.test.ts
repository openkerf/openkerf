/**
 * The translations: complete, consistent, and no fragments.
 *
 * Run: `node --test frontend/tests/i18n.test.ts`
 *
 * The types already refuse a missing key inside this repository. What they cannot
 * see is the rest: a `{n}` that got lost in translation (a sentence that promises
 * a number and gives none), a plural that became a plain string, a message that
 * is empty, or English that leaked into the Dutch file. Those are exactly the
 * mistakes a translator makes at three in the morning, so a test makes them
 * loud instead of shipping them.
 *
 * It also guards the rule that keeps translation possible at all: no message may
 * be half a sentence. A key whose value is a bare fragment ("of", " mm") means
 * someone glued a sentence together in the markup, and word order is not a
 * constant across languages.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, mkdirSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const work = join(here, '.i18n-tmp');
const SRC = join(here, '..', 'src');

async function load(name: string) {
	const ts = (await import('typescript')).default;
	mkdirSync(work, { recursive: true });
	const source = readFileSync(join(SRC, 'lib', 'i18n', `${name}.ts`), 'utf8');
	// The catalogues only import a type from the runtime; that can go, so they can
	// be read without Svelte runes.
	const withoutTypes = source.replace(/^import type[^\n]*\n/gm, '').replace(/: Catalogue\b/, '');
	const { outputText } = ts.transpileModule(withoutTypes, {
		compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 }
	});
	const path = join(work, `${name}.mjs`);
	writeFileSync(path, outputText);
	return (await import(path))[name] as Record<string, unknown>;
}

const en = await load('en');
const nl = await load('nl');
rmSync(work, { recursive: true, force: true });

/** The other languages, by name. Grows as soon as one is added. */
const TRANSLATIONS: Record<string, Record<string, unknown>> = { nl };

/**
 * A catalogue file in `i18n/`, by shape: `en.ts`, `nl.ts`, `de.ts`, `pt-BR.ts`.
 *
 * By shape and not by a list of names, because a list is a guard that goes quiet the
 * moment somebody does something good. A `de.ts` that a hand-written list does not know
 * would be read as ordinary source below, and then *every* key in the app counts as
 * used — `every key is used somewhere` would pass for ever without looking at anything,
 * and `no message is resolved once and kept` would report the catalogue itself. Measured
 * by adding a `de.ts` and a key nobody calls: with a list, the guard stayed green.
 */
const CATALOGUE_FILE = /^[a-z]{2}(-[A-Z]{2})?\.ts$/;

/**
 * Every file the app is built from, so a key can be looked for in all of them.
 *
 * The catalogues are left out and nothing else in `i18n/`: a key is written down in
 * `en.ts` and `nl.ts`, so reading those would let every key count as its own user. The
 * machinery beside them is ordinary app code — `core.ts` picks one of four sentences for
 * an upload that broke off halfway, and those four are as used as anything a component
 * calls. Leaving the whole folder out made them look like keys nobody wanted.
 */
function sources(dir: string, found: string[] = [], match = /\.(svelte|ts)$/): string[] {
	for (const entry of readdirSync(dir)) {
		const path = join(dir, entry);
		if (statSync(path).isDirectory()) sources(path, found, match);
		else if (match.test(entry) && !(path.includes(`${'i18n'}/`) && CATALOGUE_FILE.test(entry)))
			found.push(path);
	}
	return found;
}

test('every catalogue on disk is one this file checks', () => {
	// The other half of the shape rule. `TRANSLATIONS` above is written by hand, so a
	// language added to the folder and not to that list would be translated by nobody and
	// checked by nothing — no test here would ever open it. Rather than two hand-written
	// lists that have to agree, the folder decides and this says so out loud.
	const onDisk = readdirSync(join(SRC, 'lib', 'i18n'))
		.filter((entry) => CATALOGUE_FILE.test(entry))
		.map((entry) => entry.replace(/\.ts$/, ''))
		.sort();
	assert.deepEqual(
		onDisk,
		['en', ...Object.keys(TRANSLATIONS)].sort(),
		'a catalogue in i18n/ that this file does not load — add it to TRANSLATIONS'
	);
});

const CODE = sources(SRC)
	.map((p) => readFileSync(p, 'utf8'))
	.join('\n');

const placeholders = (value: unknown): string[] => {
	const text =
		typeof value === 'string'
			? value
			: [(value as { one: string }).one, (value as { other: string }).other].join(' ');
	return [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
};

test('the source language has no empty or duplicate messages', () => {
	const seen = new Map<string, string>();
	for (const [key, value] of Object.entries(en)) {
		const text = typeof value === 'string' ? value : (value as { other: string }).other;
		assert.ok(text && text.trim().length > 0, `${key} is empty`);
		// A refusal calls a field what the form calls it, so these double on purpose.
		if (key.startsWith('api.field.')) continue;
		// The same text under two keys is not wrong, but it is a sign that there is
		// one key too many — the message says which two.
		const earlier = seen.get(text);
		if (earlier && text.length > 12)
			assert.fail(`"${text}" sits under both ${earlier} and ${key}`);
		seen.set(text, key);
	}
});

test('every key is used somewhere', () => {
	// A key nobody calls is a message that will silently go stale: it is not
	// translated when the English changes, and it is not seen when it is wrong.
	// They arise while converting — one screen gets two attempts at the same
	// sentence — and the only moment to catch them is here.
	//
	// Some families are composed at runtime — `t(\`machine.state.${state}\`)` — so
	// their keys never appear as a literal. Those are listed here by prefix, and the
	// prefix itself has to be built somewhere, otherwise a whole family could go
	// unnoticed.
	const DYNAMIC = ['machine.state.', 'machine.hint.', 'job.phase.', 'axis.', 'notify.permission.', 'count.', 'canvas.guide.'];
	for (const prefix of DYNAMIC)
		assert.ok(CODE.includes(`${prefix}$`), `nothing composes ${prefix}… any more — drop it here`);
	const unused = Object.keys(en).filter(
		(key) =>
			!CODE.includes(`'${key}'`) &&
			!DYNAMIC.some((p) => key.startsWith(p)) &&
			!key.startsWith('api.')
	);
	assert.deepEqual(unused, [], `keys in the catalogue that nothing uses: ${unused.join(', ')}`);
});

test('every api.* key answers to a refusal the API can actually send', () => {
	// These are looked up as `api.${code}` from the `X-OpenKerf-Error` header, so
	// they never appear as a literal. What keeps them honest is the other side: the
	// code has to exist in the engine layer. A renamed refusal would otherwise leave
	// a translation nobody ever reaches.
	const python = sources(join(here, '..', '..', 'api', 'openkerf_api'), [], /\.py$/)
		.map((p) => readFileSync(p, 'utf8'))
		.join('\n');
	// A code is usually a literal at the raise. A family of them can be assembled:
	// `code=f"series.notAWholeNumber.{what}"` is four refusals from one raise, and a
	// literal search calls all four orphans — which is how those four sat untranslated
	// while the rest of the window spoke Dutch. So a template counts as well, and to
	// stop it waving anything through, the segment it fills in has to be a quoted word
	// of its own somewhere in the same Python: a key with a typo in that segment still
	// has nothing to answer to.
	const templates = [...python.matchAll(/code=f"([a-zA-Z0-9.]*)\{\w+\}"/g)].map((m) => m[1]);
	const words = new Set([...python.matchAll(/"([A-Za-z_][A-Za-z0-9_]*)"/g)].map((m) => m[1]));
	const notes = notesInPython(python);
	const sends = (code: string) =>
		python.includes(`code="${code}"`) ||
		notes.has(code) ||
		// The state of a tile run names its refusal, and `burn` and `align` raise that one.
		python.includes(`"code": "${code}"`) ||
		templates.some((prefix) => {
			const tail = code.startsWith(prefix) ? code.slice(prefix.length) : '';
			return tail.length > 0 && !tail.includes('.') && words.has(tail);
		});
	const orphans = Object.keys(en)
		.filter((key) => key.startsWith('api.') && !key.startsWith('api.field.'))
		.filter((key) => !sends(key.slice(4)));
	assert.deepEqual(orphans, [], `translations for refusals the API no longer sends: ${orphans}`);
	// `api.field.*` is no refusal but the name of a field inside one. The API has the same
	// names (`refusals.FIELDS`) for whoever reads its own sentence, so the two have to agree.
	const fields = readFileSync(join(here, '..', '..', 'api', 'openkerf_api', 'refusals.py'), 'utf8');
	const block = /^FIELDS = \{\n([\s\S]*?)^\}/m.exec(fields)?.[1] ?? '';
	const theirs = [...block.matchAll(/^ {4}"(\w+)": "([^"]*)",$/gm)].map(([, name, label]) => [
		`api.field.${name.replace(/_(\w)/g, (_, next: string) => next.toUpperCase())}`,
		label
	]);
	const ours = Object.entries(en).filter(([key]) => key.startsWith('api.field.'));
	assert.ok(theirs.length > 0, 'no field name read from refusals.py');
	assert.deepEqual(Object.fromEntries(ours), Object.fromEntries(theirs));
});

/**
 * The refusals the engine layer raises, by code, with the sentence it sends.
 *
 * The message is the first argument of a `DesignError(...)`, and Python writes a long
 * one as adjacent string literals, so the leading run of them is taken and joined. A
 * call whose message is a variable has no such run and is skipped: there is nothing to
 * compare. Every `{placeholder}` — ours and an f-string's own `{why}` — is flattened to
 * `{}`, because the names differ by necessity (the header calls it `block`, the Python
 * calls it `oversized`) and this is about the words around them.
 */
function refusalsInPython(python: string): Map<string, string> {
	const found = new Map<string, string>();
	// Every `…Error(` and not `DesignError(` alone: the library, the corners and the
	// shared catalogue raise classes of their own that carry the same `code=`, and
	// anchoring on one class left 26 of them uncompared — a guard that looks at four
	// fifths of the wall.
	for (const raised of python.matchAll(/\b[A-Z][A-Za-z]*Error\(/g)) {
		let rest = python.slice(raised.index + raised[0].length);
		const parts: string[] = [];
		for (;;) {
			// `(?:\s|#[^\n]*)*` and not `\s*`: Python's adjacent string literals are how a
			// long refusal is written, and a comment about the next half sits between them.
			const piece = /^(?:\s|#[^\n]*)*f?"((?:[^"\\]|\\.)*)"/.exec(rest);
			if (!piece) break;
			parts.push(piece[1]);
			rest = rest.slice(piece[0].length);
		}
		const code = /^[^)]*?code="([a-zA-Z0-9.]+)"/.exec(rest);
		if (!parts.length || !code) continue;
		found.set(code[1], parts.join(''));
	}
	return found;
}

/**
 * What the API says in an answer without refusing, by code, with its English.
 *
 * `refusals.note("code", "text", …)`: the text names its values as `{name}`, exactly as
 * the catalogue does, so these are compared letter for letter.
 */
function notesInPython(python: string): Map<string, string[]> {
	const found = new Map<string, string[]>();
	for (const said of python.matchAll(/\bnote\(\s*"([a-zA-Z0-9.]+)",\s*/g)) {
		let rest = python.slice(said.index + said[0].length);
		const parts: string[] = [];
		for (;;) {
			const piece = /^\s*"((?:[^"\\]|\\.)*)"/.exec(rest);
			if (!piece) break;
			parts.push(piece[1]);
			rest = rest.slice(piece[0].length);
		}
		found.set(said[1], [...(found.get(said[1]) ?? []), parts.join('')]);
	}
	return found;
}

/**
 * The sentences of a message that say nothing about how many — the part that does not bend
 * to a count, and that the API therefore says in the same words.
 *
 * By sentence and not by "the words the two halves end with in common": measured, the
 * common tail only catches a change to the *last* words of the singular. Rewriting "needs"
 * as "wants" halfway through shortens the tail and the rest still matches, so that check
 * would have passed the very mutation it exists to catch.
 */
function sentencesWithoutACount(message: string): string[] {
	return message
		.split(/(?<=\.)\s+/)
		.map((sentence) => sentence.trim())
		.filter((sentence) => sentence && !/\d|\{/.test(sentence));
}

/**
 * One shape to compare in: no line breaks, one kind of apostrophe, bare placeholders, and
 * the escapes Python writes a quotation mark with resolved — `\u201c` in a `.py` and “ in
 * a `.ts` are the same character, and a test that says otherwise reports a difference
 * nobody can see.
 */
const asOneSentence = (text: string) =>
	text
		.replace(/\\u([0-9a-fA-F]{4})/g, (_, hex) => String.fromCharCode(parseInt(hex, 16)))
		.replace(/\\([\\"'])/g, '$1')
		.replace(/\{[^}]*\}/g, '{}')
		.replace(/’/g, "'")
		.split(/\s+/)
		.join(' ')
		.trim();

test('the English of a refusal is the sentence the API sends', () => {
	// Both halves reach the same reader. `apiError` says the catalogue's sentence when it
	// knows the code and the API's own when it does not, so where the two differ, one of
	// them is a version of the message nobody meant to keep — and which one shows depends
	// on nothing the reader can see. Measured when this was written: of the 146 `api.*`
	// keys, 139 could be read out of the API and 131 of those were word for word.
	//
	// The seven that cannot be read here at all, each for a reason: four
	// `series.notAWholeNumber.*` come out of one raise that builds its code with an
	// f-string, `upload.stalled` and `upload.interrupted` out of one raise that is handed
	// its code in a variable, and `rotary.homeWhileActive` is handed its whole sentence in
	// one. Nothing static can pair those with a key.
	//
	// There was a list here of refusals whose two halves differed: eight, then five, because
	// a sentence of the API named something the header did not carry. It is empty now, and it
	// stays that way: the value travels, or neither half names it.
	const python = sources(join(here, '..', '..', 'api', 'openkerf_api'), [], /\.py$/)
		.map((p) => readFileSync(p, 'utf8'))
		.join('\n');
	const fresh: string[] = [];
	for (const [code, sentence] of refusalsInPython(python)) {
		// A plural is compared on its `other`, which is the branch the Python writes: a
		// refusal that bends to a count is exactly the kind with the most words in it, and
		// skipping every one of them would have made this guard blind where it is needed
		// most. `stencil.singleStroke` is one, and it does match.
		const message = en[`api.${code}`];
		const ours = typeof message === 'string' ? message : (message as { other?: string })?.other;
		if (typeof ours !== 'string') continue;
		// And the `one` half is not left unread. It can never *be* the API's sentence — that
		// one counts, and this one says "1 of these contours **is** an open line" — but its
		// sentences that say nothing about how many are the API's own, word for word.
		//
		// What that does not cover, and cannot without knowing English grammar: the
		// counting sentence itself, where singular and plural differ on purpose. A drift
		// inside *that* sentence of the singular is invisible here, and this is the whole
		// of what is claimed.
		if (typeof message !== 'string')
			for (const said of sentencesWithoutACount(String((message as { one?: string }).one ?? '')))
				if (!asOneSentence(sentence).includes(asOneSentence(said)))
					fresh.push(
						`api.${code} (the singular)\n    API: ${asOneSentence(sentence)}\n    en : ${asOneSentence(said)}`
					);
		const same = asOneSentence(ours) === asOneSentence(sentence);
		if (!same)
			fresh.push(
				`api.${code}\n    API: ${asOneSentence(sentence)}\n    en : ${asOneSentence(ours)}`
			);
	}
	assert.deepEqual(fresh, [], `a refusal and its translation say two different things:\n  ${fresh.join('\n  ')}`);
	// And what this cannot read is named, rather than allowed for by a number. A floor —
	// "at least 130 of them" — is the same rotting kind of guard as a hand-written list of
	// catalogues: nine refusals could have slipped out of reach before it said a word, and
	// the number goes stale the moment the API grows. These eight are the whole of what the
	// reader cannot pair with a key, each for the reason given above; a new one is either a
	// mistake or a line to add here on purpose.
	const CANNOT_BE_READ = [
		'rotary.homeWhileActive',
		'series.notAWholeNumber.first',
		'series.notAWholeNumber.last',
		'series.notAWholeNumber.padding',
		'series.notAWholeNumber.step',
		'series.staleGeometry',
		'series.stalePlaces',
		'tiles.sheetGone',
		'tiles.stale',
		'upload.interrupted',
		'upload.stalled'
	];
	const unread = Object.keys(en)
		.filter((key) => key.startsWith('api.') && !key.startsWith('api.field.'))
		.map((key) => key.slice(4))
		.filter((code) => !refusalsInPython(python).has(code) && !notesInPython(python).has(code))
		.sort();
	assert.deepEqual(
		unread,
		CANNOT_BE_READ,
		'the refusals this test cannot read have changed — a new one is out of reach, or one of these can be read now'
	);
	// Five of those are said in a state first — of the series, the tile run, the rotary — and
	// raised from there, so no raise carries the sentence. It is still in the source, whole.
	const whole = python.replace(/"\s*\n(?:\s*#[^\n]*\n)*\s*f?"/g, '');
	for (const code of [
		'rotary.homeWhileActive',
		'series.staleGeometry',
		'series.stalePlaces',
		'tiles.sheetGone',
		'tiles.stale'
	])
		assert.ok(
			whole.includes(String(en[`api.${code}`])),
			`${code}: the state says something else than the catalogue`
		);
});

test('what the API says without refusing is in the catalogue, word for word', () => {
	const python = sources(join(here, '..', '..', 'api', 'openkerf_api'), [], /\.py$/)
		.map((p) => readFileSync(p, 'utf8'))
		.join('\n');
	const notes = notesInPython(python);
	assert.ok(notes.size > 0, 'no note(...) read from the API');
	for (const [code, texts] of notes)
		for (const text of texts) assert.equal(en[`api.${code}`], text, `api.${code}`);
});

test('a refusal that names a button names it as the button is called', () => {
	// The reader looks for these words on the screen. The button changes in one place, and
	// without this its old name stays behind in the refusal.
	const quoted = {
		'api.internal': 'queue.messages',
		'api.camera.notAllowed': 'queue.messages',
		'api.series.runGoing': 'series.burnThis',
		'api.tiles.stale': 'tiles.stop',
		'api.tiles.noMarks': 'tiles.stop'
	};
	const pressed = ['api.job.noQueue', 'api.job.stoppedBeforeStart', 'api.machine.movementStopped'];
	for (const [name, catalogue] of Object.entries({ en, ...TRANSLATIONS })) {
		for (const [refusal, button] of Object.entries(quoted))
			assert.match(
				String(catalogue[refusal]),
				new RegExp(`["“]${catalogue[button]}["”]`),
				`${name}: ${refusal} does not say “${catalogue[button]}”`
			);
		for (const refusal of pressed)
			assert.match(
				String(catalogue[refusal]),
				new RegExp(`\\b${catalogue['transport.stop']}\\b`),
				`${name}: ${refusal} does not say “${catalogue['transport.stop']}”`
			);
	}
});

test('every translation has exactly the keys of the source language', () => {
	for (const [language, catalogue] of Object.entries(TRANSLATIONS)) {
		const source = new Set(Object.keys(en));
		const target = new Set(Object.keys(catalogue));
		const missing = [...source].filter((k) => !target.has(k));
		const extra = [...target].filter((k) => !source.has(k));
		assert.deepEqual(missing, [], `${language} is missing keys`);
		assert.deepEqual(extra, [], `${language} has keys the source language does not know`);
	}
});

test('the placeholders survive the translation', () => {
	for (const [language, catalogue] of Object.entries(TRANSLATIONS)) {
		for (const key of Object.keys(en)) {
			assert.deepEqual(
				placeholders(catalogue[key]),
				placeholders(en[key]),
				`${language} › ${key}: different placeholders`
			);
		}
	}
});

test('a plural in the source language is a plural in the translation too', () => {
	for (const [language, catalogue] of Object.entries(TRANSLATIONS)) {
		for (const [key, value] of Object.entries(en)) {
			const sourceIsPlural = typeof value === 'object';
			const targetIsPlural = typeof catalogue[key] === 'object';
			assert.equal(
				targetIsPlural,
				sourceIsPlural,
				`${language} › ${key}: ${sourceIsPlural ? 'plural lost' : 'unexpected plural'}`
			);
			if (sourceIsPlural) {
				const form = catalogue[key] as { one?: string; other?: string };
				assert.ok(form.one?.trim(), `${language} › ${key}: 'one' is empty`);
				assert.ok(form.other?.trim(), `${language} › ${key}: 'other' is empty`);
			}
		}
	}
});

test('no message is half a sentence', () => {
	// A key holding a bare conjunction or a loose unit means a sentence is being
	// glued together in the markup. That works in two languages with the same word
	// order and nowhere else.
	const fragments = /^(of|and|or|en|van|in|op|to|for|met|the|de|het|een|a|mm|%|·|—)$/i;
	// A one-word *label* is not a fragment: "from" and "to" above two number fields
	// are the whole message, and a language that needs more words has room for them.
	// Listed by key so a genuinely glued sentence cannot hide behind the exception.
	const LABELS = new Set(['grid.from', 'grid.to']);
	for (const [key, value] of Object.entries(en)) {
		if (LABELS.has(key)) continue;
		const texts =
			typeof value === 'string'
				? [value]
				: [(value as { one: string }).one, (value as { other: string }).other];
		for (const text of texts) {
			assert.ok(
				!fragments.test(text.trim()),
				`${key} is a fragment ("${text}") — make it a whole sentence`
			);
			assert.ok(
				!/^\s|\s$/.test(text),
				`${key} starts or ends with whitespace ("${text}") — that is layout, not text`
			);
		}
	}
});

test('a message that is filled with another message does not say its words twice', () => {
	// `TestGrid` fills {columns} and {rows} of `grid.lead` with `grid.lead.right` and
	// `grid.lead.down`, so the direction lives in those two fragments. A frame that
	// carries the direction as well says it twice, and nothing in the types or in the
	// other tests can see that: both halves are valid sentences on their own.
	// Measured on the first screen of the test-grid window: "power increases to the
	// right increases to the right, speed downwards downwards".
	for (const [name, catalogue] of Object.entries({ en, ...TRANSLATIONS })) {
		const frame = String(catalogue['grid.lead']);
		for (const part of ['grid.lead.right', 'grid.lead.down']) {
			const words = String(catalogue[part]).replace('{axis}', '').trim();
			assert.ok(
				!frame.includes(words),
				`${name}: ${part} already says "${words}", and grid.lead says it again`
			);
		}
	}
});

test('the translation is not accidentally still the source language', () => {
	// A key that is literally the English *can* be right — "Project", "Alarm", "Esc",
	// "mm", "QR" — but a sentence that is identical has been forgotten. The line used
	// to be drawn at five words, and that let a short one stand for months: the top
	// bar read "Start job" over a panel that read "Job starten", and nothing here saw
	// it.
	//
	// So the line is drawn at two words, and the few that are rightly identical are
	// named. Measured over the whole catalogue: 58 messages of 1841 are word for word
	// the English, and 54 of those are a single word — a name, a unit, an
	// abbreviation, or a word Dutch borrowed whole. One word being the same is
	// ordinary, and a list of 54 exceptions is a list nobody reads; two words being
	// the same is rare enough to be worth one line each.
	const SAME = new Set([
		'status.openkerf.live', // a product name and a word Dutch borrowed whole
		'job.token.placeholder', // an example of a code
		'canvas.bedSize', // "bed … mm": a unit, and a noun Dutch spells the same way
		'setup.head.machines', // "OpenKerf — machines", a window title around the product name
		'rotary.head', // "Rotary — OpenKerf", the same, and a rotary is a rotary in the workshop
		'library.air', // "Air assist": what the machine and its panel call it, in Dutch too
		'series.plate.sheet', // a name, a size and mm around the one word "is"
		'sheets.tiling.overlap' // "Overlap (mm)": Dutch borrowed the word whole, and mm is mm
	]);
	for (const [language, catalogue] of Object.entries(TRANSLATIONS)) {
		for (const [key, value] of Object.entries(en)) {
			if (typeof value !== 'string' || SAME.has(key)) continue;
			// Placeholders and loose characters do not count as words: "{mm} mm
			// {direction}" is one word, not three, and is rightly the same in both.
			const words = value.replace(/\{\w+\}/g, ' ').match(/[A-Za-zÀ-ÿ]{2,}/g) ?? [];
			if (words.length < 2) continue;
			assert.notEqual(
				catalogue[key],
				value,
				`${language} › ${key} is still word for word the English`
			);
		}
	}
});

test('keys are semantic and not the English text', () => {
	for (const key of Object.keys(en)) {
		assert.match(
			key,
			/^[a-z][a-zA-Z0-9]*(\.[a-zA-Z0-9]+)+$/,
			`${key} does not follow the pattern group.name`
		);
	}
});

test('no message carries the name of a thing in the code', () => {
	// Found by the user, who read "CornersDialog…" in their own context menu. The Dutch
	// catalogue had it four times, in the menu row, the window title and both buttons: a
	// rename of the component had been done with a blunt search and replace, and "Hoeken"
	// — the Dutch for corners — was the word it replaced. Nothing noticed for a month,
	// because every check here compares a translation with its English original and
	// "CornersDialog…" is not "Corners…".
	//
	// A token with a capital inside it is never a word in either language. The real names
	// that do look like that — OpenKerf, MeerK40t, LightBurn, GitHub, LibUSB — are the
	// same in both catalogues, so the rule is: a camel-cased word may appear in a
	// translation only if the English catalogue uses it too.
	const camel = /\b[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*\b/g;
	const names = (source: string) => {
		const found = new Set<string>();
		for (const line of source.split('\n')) {
			const at = line.indexOf(':');
			if (at < 0) continue;
			for (const word of line.slice(at).match(camel) ?? []) found.add(word);
		}
		return found;
	};
	const catalogue = (language: string) =>
		readFileSync(join(SRC, 'lib', 'i18n', `${language}.ts`), 'utf8');
	const english = names(catalogue('en'));
	for (const language of Object.keys(TRANSLATIONS)) {
		const strange = [...names(catalogue(language))].filter((word) => !english.has(word));
		assert.deepEqual(
			strange,
			[],
			`${language}.ts uses ${strange.join(', ')}, which the English catalogue does not: ` +
				'that is the name of something in the code, not a word'
		);
	}
});

test('a refusal with a code is said in the reader’s language', async () => {
	// The header is the whole mechanism, so it is worth one test end to end: a
	// known code becomes a catalogue message, an unknown one falls back to the
	// sentence the API sent, and a response without a code does too.
	const { apiError, bindLanguage } = await import('../src/lib/i18n/core.ts');
	const known = new Response(null, { headers: { 'X-OpenKerf-Error': 'nest.needsTwo' } });
	const unknown = new Response(null, { headers: { 'X-OpenKerf-Error': 'not.a.code' } });
	const bare = new Response(null);

	assert.equal(apiError(known, 'Choose at least two shapes to nest.'), en['api.nest.needsTwo']);
	assert.equal(apiError(unknown, 'Something else.'), 'Something else.');
	assert.equal(apiError(bare, 'Something else.'), 'Something else.');

	bindLanguage(() => 'nl');
	assert.equal(apiError(known, 'Choose at least two shapes to nest.'), nl['api.nest.needsTwo']);
	bindLanguage(() => 'en');
});

test('the one refusal a reader has to act on is not summarised away', () => {
	// `apiError` only helps where somebody calls it. These handlers were the ones that
	// did not: they upload a photograph of a test board, and the refusal on that route is
	// the one the board code exists to make — "the code in this photograph says board
	// FR5B R74F; you picked 6Y0Y JKS2" — where the answer is inside the sentence and the
	// board is still on the bench. Measured in a browser against an engine of its own:
	// before, the panel said "Saving the photo failed."; after, it says the sentence
	// above verbatim. Nothing in the suite noticed the difference — putting the summary
	// back left all 73 tests green and svelte-check at 0 — so it is noticed here.
	//
	// Named handlers rather than a rule over every failed fetch: there are 49 such
	// branches in the components and most of them refuse nothing a reader can act on.
	// When the next one does, it belongs in this list.
	//
	// Anchored on the function and not on "the first /photo in the file": there are now
	// two uploads in TestGridResult — the one that files a picture under a board you
	// picked, and the one that lets the code name its own board — and both carry a
	// refusal a reader has to act on. Anchoring on the string made the test read whichever
	// happened to come first in the file, which is how a third one could slip in unread.
	const handlers: [string, string][] = [
		['TestGridResult.svelte', 'async function uploadPhoto'],
		['TestGridResult.svelte', 'async function readBoardFromPhoto']
	];
	for (const [file, handler] of handlers) {
		const source = readFileSync(join(SRC, 'lib', 'components', file), 'utf8');
		const at = source.indexOf(handler);
		assert.ok(at > 0, `${file} no longer has ${handler}; this test is measuring nothing`);
		assert.match(
			source.slice(at, at + 2200),
			/apiError\(\s*response/,
			`${file}: ${handler} reports its own summary of a refused photograph instead of the sentence the server sent`
		);
	}
});

test('a refusal may bring the number its sentence needs', async () => {
	// For the number that is a constant of the engine layer, not a measurement: a code
	// alone cannot carry it, so `MAX_COUNT` would have to be written down a second time
	// here to say the sentence in Dutch. Measured before this: "More than 200 bridges in
	// one contour is not a cut any more." in an otherwise fully Dutch panel.
	const { apiError, bindLanguage } = await import('../src/lib/i18n/core.ts');
	const refusal = () =>
		new Response(null, {
			headers: {
				'X-OpenKerf-Error': 'bridges.tooMany',
				'X-OpenKerf-Error-Values': '{"max":200}'
			}
		});

	assert.equal(apiError(refusal(), 'English.'), 'That is too many bridges for one outline. Use at most 200.');
	bindLanguage(() => 'nl');
	assert.equal(apiError(refusal(), 'English.'), 'Dat zijn te veel bruggen voor één omtrek. Neem er hoogstens 200.');
	bindLanguage(() => 'en');

	// Rubbish in the header must not take the message down with it, and must not leave a
	// hole in it either: `{max}` on a screen is no number. The API's own sentence has it.
	const broken = new Response(null, {
		headers: { 'X-OpenKerf-Error': 'bridges.tooMany', 'X-OpenKerf-Error-Values': 'nope' }
	});
	assert.equal(apiError(broken, 'English.'), 'English.');
});

test('a refusal never shows a hole where a value should be', async () => {
	// The header can go missing on the way — a proxy that drops what it does not know, an
	// older API. Every refusal that names something then says the API's own sentence, which
	// has the value in it.
	const { apiError, bindLanguage } = await import('../src/lib/i18n/core.ts');
	const names = Object.keys(en).filter((key) => key.startsWith('api.') && !key.startsWith('api.field.'));
	for (const language of ['en', 'nl'] as const) {
		bindLanguage(() => language);
		for (const key of names) {
			const said = apiError(
				new Response(null, { headers: { 'X-OpenKerf-Error': key.slice(4) } }),
				'The sentence of the API.'
			);
			assert.doesNotMatch(said, /\{\w+\}|undefined|null|NaN/, `${key} in ${language}`);
			if (placeholders(en[key]).length) assert.equal(said, 'The sentence of the API.', key);
		}
	}
	bindLanguage(() => 'en');
});

test('a name in a refusal stays exactly as it was typed', async () => {
	// `json.dumps` in `server.refuse` writes the header, so everything outside ASCII comes in
	// as an escape: a header is one line of Latin-1, and a project is called what it is called.
	const { apiError, bindLanguage } = await import('../src/lib/i18n/core.ts');
	const said = (header: string) =>
		apiError(
			new Response(null, {
				headers: { 'X-OpenKerf-Error': 'project.missing', 'X-OpenKerf-Error-Values': header }
			}),
			'English.'
		);
	bindLanguage(() => 'nl');
	const around = (name: string) => String(nl['api.project.missing']).replace('{name}', name);
	assert.equal(said('{"name": "\\u00c9\\u00e9n"}'), around('Één'));
	assert.equal(said('{"name": "a \\"b\\" c"}'), around('a "b" c'));
	assert.equal(said('{"name": "twee\\nregels"}'), around('twee\nregels'));
	// A name that looks like a number or like a placeholder is still a name.
	assert.equal(said('{"name": "1000"}'), around('1000'));
	assert.equal(said('{"name": "{name}"}'), around('{name}'));
	bindLanguage(() => 'en');
});

test('a field in a refusal is called what the screen calls it', async () => {
	const { apiError, bindLanguage } = await import('../src/lib/i18n/core.ts');
	const key = Object.keys(en).find(
		(name) =>
			name.startsWith('api.') && placeholders(en[name]).join() === 'field'
	);
	assert.ok(key, 'no refusal names a field any more');
	const refusal = () =>
		new Response(null, {
			headers: {
				'X-OpenKerf-Error': key.slice(4),
				'X-OpenKerf-Error-Values': '{"field": "font_size_mm"}'
			}
		});
	for (const [language, catalogue] of [
		['en', en],
		['nl', nl]
	] as const) {
		bindLanguage(() => language);
		const said = apiError(refusal(), 'English.');
		assert.ok(said.includes(String(catalogue['api.field.fontSizeMm'])), said);
		assert.doesNotMatch(said, /_mm/);
	}
	bindLanguage(() => 'en');
});

test('the refusal for a fault of our own points at the place the text is', () => {
	// "The technical text is under …" with a name nobody can find on the screen is worse than
	// not saying it. The heading belongs to the job panel, so it can change without this one.
	for (const [language, catalogue] of [
		['en', en],
		['nl', nl]
	] as const)
		assert.ok(
			String(catalogue['api.internal']).includes(`“${catalogue['queue.messages']}”`),
			`${language}: ${catalogue['api.internal']}`
		);
});

test('a list of numbers is not separated by the decimal mark', async () => {
	// Measured in Dutch with three places on a contour: "Op 10, 33,5, 70 procent van de
	// omtrek" — four numbers to read where there are three, because the list separator and
	// the decimal mark are the same character.
	const { list, number, bindLanguage } = await import('../src/lib/i18n/core.ts');
	const places = [10, 33.5, 70];

	assert.equal(list(places.map((p) => number(p))), '10, 33.5 and 70');
	bindLanguage(() => 'nl');
	assert.equal(list(places.map((p) => number(p))), '10, 33,5 en 70');
	bindLanguage(() => 'en');

	assert.equal(list(['10']), '10');
	assert.equal(list([]), '');
});

test('a number in a refusal is written the way the rest of the app writes numbers', async () => {
	// A refusal is not a place where the app may switch notation. Measured before this:
	// a Dutch reader got "Deze lijst heeft 1001 rijen en deze app draagt er hooguit 1000"
	// beside a canvas that writes 1.001 and 1.000 everywhere else — two thousands in one
	// sentence, written two ways.
	//
	// What must NOT be formatted is the plural selector: `t()` reads `n` back with
	// `Number()`, and a Dutch "1.000" parses as 1, which would put a sentence about a
	// thousand rows in the singular.
	const { apiError, bindLanguage } = await import('../src/lib/i18n/core.ts');
	const refusal = (code: string, values: Record<string, unknown>) =>
		new Response(null, {
			headers: {
				'X-OpenKerf-Error': code,
				'X-OpenKerf-Error-Values': JSON.stringify(values)
			}
		});

	bindLanguage(() => 'nl');
	const said = apiError(refusal('series.tooManyRows', { rows: 1001, max: 1000 }), 'English.');
	assert.match(said, /1\.001/, `the row count was not written in Dutch: ${said}`);
	assert.match(said, /1\.000/, `the limit was not written in Dutch: ${said}`);

	// A column name is the reader's own data, whatever it looks like.
	const named = apiError(refusal('series.unknownColumn', { column: '1000' }), 'English.');
	assert.match(named, /1000/, `a column called "1000" was rewritten: ${named}`);
	bindLanguage(() => 'en');
});

test('a label the interface reads follows a language switch', async () => {
	// Measured in the browser: with the material library open, switching to Dutch turned
	// every sentence in the window Dutch — "Materiaalbibliotheek", "Er is nog geen
	// laag…" — and left the four source badges reading "Manual" and "Verified". The
	// table they came from called `t()` in its own initialiser, so it was built once, in
	// whichever language happened to load first, and no switch could reach it. This is
	// the same trap the catalogue's confidence table fell into, and it survived the
	// deletion of that file because it lives in another one.
	const { bindLanguage } = await import('../src/lib/i18n/core.ts');
	const { sourceLabel } = await import('../src/lib/library.svelte.ts');
	bindLanguage(() => 'en');
	const english = sourceLabel({ source: 'testraster', tested: true });
	bindLanguage(() => 'nl');
	const dutch = sourceLabel({ source: 'testraster', tested: true });
	bindLanguage(() => 'en');
	assert.notEqual(dutch.text, english.text, 'the badge did not follow the language');
	assert.notEqual(dutch.means, english.means, 'the explanation did not follow the language');
});

test('a measurement on screen is written the way the reader writes numbers', async () => {
	// `formatMm` was `value.toFixed(1)` — an English full stop, whatever the language.
	// It feeds the head position and the mouse position in the status bar, so with the
	// app in Dutch the bar read "241.2, 108.4 mm" ten pixels away from a top bar
	// saying "3,5mm". A laser user reads that number off the screen and types it into a
	// machine; 3,5 against 3.5 is two different values.
	const { bindLanguage } = await import('../src/lib/i18n/core.ts');
	const { formatMm } = await import('../src/lib/api.ts');
	bindLanguage(() => 'en');
	assert.equal(formatMm(241.24), '241.2');
	bindLanguage(() => 'nl');
	assert.equal(formatMm(241.24), '241,2');
	bindLanguage(() => 'en');
	assert.equal(formatMm(null), '—');
});

test('one English word does not quietly become two Dutch ones', () => {
	// The translation may not split what the source language keeps together: two keys
	// with the same English text and two different Dutch texts means the same button
	// says something else depending on the screen. Measured before this round: sixteen
	// such groups, among them "Resume" as *Hervatten* twice and *Hervat* once,
	// and "Paused" as *Pauze* in the top bar and *Gepauzeerd* in the panel.
	//
	// Eight of the sixteen are right, because English is the ambiguous one there: "Cut"
	// is the clipboard and the operation, "Group" is a verb and a thing, "up" is a
	// direction and a place. Those are listed here by their English text with the reason,
	// so the next round does not open them again — and so a *new* divergence, which is
	// what this test is for, stands out.
	const DELIBERATE: Record<string, string> = {
		Cut: 'the clipboard (Knippen) and the operation (Snijden) — English is the ambiguous one',
		Group: 'a verb (Groeperen) and a thing (Groep)',
		Hatch: 'a verb (Arceren) and a thing (Arcering), as with Group',
		Burning: 'a phase you are in (Aan het branden) and a column heading (Branden)',
		Size: 'the format of a generated shape (Formaat) and the measure of a corner (Maat)',
		up: 'a direction to move in (naar boven) and an axis to raise (omhoog)',
		left: 'a direction to shift in (naar links) and which corner (links)'
	};
	const byText = new Map<string, string[]>();
	for (const [key, value] of Object.entries(en)) {
		if (typeof value !== 'string') continue;
		byText.set(value, [...(byText.get(value) ?? []), key]);
	}
	const split: string[] = [];
	for (const [text, keys] of byText) {
		if (keys.length < 2 || DELIBERATE[text]) continue;
		const dutch = new Set(keys.map((key) => nl[key]));
		if (dutch.size > 1) split.push(`"${text}" → ${[...dutch].join(' / ')} (${keys.join(', ')})`);
	}
	assert.deepEqual(split, [], `one English word, two Dutch ones: ${split.join(' | ')}`);
	// And the list stays honest: an entry for a text that no longer has two keys is a
	// leftover, and would hide a real divergence later.
	for (const text of Object.keys(DELIBERATE)) {
		assert.ok(
			(byText.get(text) ?? []).length > 1,
			`"${text}" is on the deliberate list but no longer sits under two keys`
		);
	}
});

test('no message is resolved once and kept', () => {
	// The general form of the bug above, so the next one is caught where it is written
	// rather than in a browser: a module-level `const` whose value calls `t()` freezes
	// the language of the first import. Anything the reader sees has to be resolved
	// while it is being drawn — a function, a getter, or a `$derived`.
	for (const path of sources(join(SRC, 'lib'), [], /\.ts$/)) {
		const text = readFileSync(path, 'utf8');
		// Walk the top-level declarations only: an indented `t(` sits inside a function
		// or a class method and is therefore called when it is read.
		const frozen: string[] = [];
		let declaring: string | null = null;
		for (const line of text.split('\n')) {
			const opens = line.match(/^export (?:const|let) (\w+)/);
			if (opens) declaring = opens[1];
			else if (/^\S/.test(line) && !/^\s/.test(line) && !line.startsWith('\t')) {
				// A new top-level statement: the previous declaration is finished, unless
				// this line is its own closing brace.
				if (!/^[)}\]];?$/.test(line.trim())) declaring = null;
			}
			if (declaring && /(?<![A-Za-z0-9_.])t\(/.test(line)) frozen.push(`${declaring} in ${path}`);
		}
		assert.deepEqual(frozen, [], `resolved at import instead of at render: ${frozen.join(', ')}`);
	}
});


test('generator and layer choices follow language changes in mounted panels', () => {
	// These panels stay mounted while language changes. Component constants capture
	// the initial translation just as module constants do.
	for (const [file, name] of [['Generators.svelte', 'TABS'], ['LayerEditor.svelte', 'KINDS']]) {
		const source = readFileSync(join(SRC, 'lib/components', file), 'utf8');
		const declaration = source.slice(source.indexOf(`let ${name}`)).split(']);')[0];
		assert.ok(declaration.includes('$derived(['), `${file}: translated choices must be reactive`);
		assert.ok(declaration.includes('label: t('), `${file}: labels resolve inside the derived value`);
	}
});
