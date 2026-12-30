/**
 * Multilingual OpenKerf: the machinery, without the reactivity.
 *
 * ## Why this file is separate from `index.svelte.ts`
 *
 * The reactive part needs `$state`, and a module with runes in it can only be
 * compiled by Svelte. That is fine for components, but `api.ts` also puts
 * messages on screen (`jobLabel`, `machineStateLabel`), and its tests run under
 * plain `node --test` — which cannot compile runes. So the lookup lives here in
 * ordinary TypeScript and the reactive shell lives next door.
 *
 * The link between them is `bindLanguage`: the reactive module hands over a
 * getter, and because `t()` calls that getter while a component renders, Svelte
 * still sees the dependency and re-renders on a language switch. Nothing
 * subscribes, nothing needs cleaning up. Without the reactive module loaded — in
 * a test, or during the static build — the getter is the default and everything
 * reads English.
 *
 * The app was written in Dutch throughout, which was the right way to start and
 * the wrong way to stay. English is the core language now — in the interface and
 * in the code — with translations layered on top; Dutch is the first of those.
 *
 * ## Why this and not a library
 *
 * The obvious candidates are Paraglide (compile-time, tree-shaken) and
 * svelte-i18n (runtime store with ICU). Both are good and both are more than this
 * app needs: one language switch at runtime, a few hundred messages, one plural
 * rule per language, and no server-side rendering to coordinate. What this app
 * *does* need is a compile error when a translation is incomplete, and that is
 * cheaper to get from a typed object than from a message-format compiler. Same
 * reasoning as the canvas: plain SVG until measurements say otherwise.
 *
 * ## The shape of a message
 *
 * A message is a string with `{name}` placeholders, or — when a count decides the
 * wording — an object with `one` and `other`. Both English and Dutch have exactly
 * two plural forms, so two is what we support; a language with more (Polish,
 * Russian, Arabic) needs `Intl.PluralRules` here, and the note in the README says
 * so rather than pretending it already works.
 *
 * ## Keys are semantic, not the English text
 *
 * `job.phase.queued.title`, not `'In the queue'`. Rewording the English then
 * costs one line in `en.ts` instead of a rename across the app — and a
 * translator sees where a message lives.
 */
import { en } from './en.ts';
import { nl } from './nl.ts';

/** A message: plain, or one that bends to a count. */
export type Message = string | { one: string; other: string };

export type MessageKey = keyof typeof en;

/**
 * Every language carries exactly the keys of `en` — that is the whole safety net.
 * A missing key is a type error, not a string that says `[job.stop]` at runtime
 * in front of a laser.
 */
export type Catalogue = Record<MessageKey, Message>;

export type Language = 'en' | 'nl';

/**
 * The languages, in the order a picker shows them, each named in its own tongue.
 * "Nederlands", not "Dutch": someone looking for their language is not reading
 * the language they cannot read.
 */
export const LANGUAGES: { code: Language; name: string; english: string }[] = [
	{ code: 'en', name: 'English', english: 'English' },
	{ code: 'nl', name: 'Nederlands', english: 'Dutch' }
];

export const CATALOGUES: Record<Language, Catalogue> = { en, nl: nl as Catalogue };

export const STORAGE_KEY = 'openkerf.language';

/**
 * Which language to open in.
 *
 * A stored choice wins, because it was made on purpose. Otherwise the browser's
 * preference list decides, in its own order of preference — `navigator.languages`
 * and not just `language`, so someone whose first choice we do not have still
 * gets their second. Anything we do not have falls back to English, which is the
 * source language and therefore always complete.
 */
export function detect(): Language {
	if (typeof window === 'undefined') return 'en';
	const stored = window.localStorage?.getItem(STORAGE_KEY);
	if (stored && stored in CATALOGUES) return stored as Language;
	const wanted = navigator.languages?.length ? navigator.languages : [navigator.language];
	for (const tag of wanted) {
		const base = (tag ?? '').toLowerCase().split('-')[0];
		if (base in CATALOGUES) return base as Language;
	}
	return 'en';
}

/** `{n} shapes` with `{ n: 3 }` → `3 shapes`. Unknown names stay put, visibly. */
function fill(template: string, params?: Record<string, unknown>): string {
	if (!params) return template;
	return template.replace(/\{(\w+)\}/g, (whole, name) =>
		name in params ? String(params[name]) : whole
	);
}

/**
 * Where the current language comes from.
 *
 * A plain module cannot hold reactive state, so it does not try: it holds a
 * getter that the reactive module replaces at import time.
 */
let readLanguage: () => Language = () => 'en';

export function bindLanguage(read: () => Language): void {
	readLanguage = read;
}

export function currentLanguage(): Language {
	return readLanguage();
}

/** The BCP 47 tag for `Intl`. */
export function locale(): string {
	return currentLanguage() === 'nl' ? 'nl-NL' : 'en-GB';
}

/**
 * Look up a message.
 *
 * Falls back to English per key rather than per language: a translation that is
 * one message behind should show that one message in English, not send the whole
 * interface back. The types make a gap impossible in this repository, but a
 * translation pack from outside it has no such guarantee.
 */
export function t(key: MessageKey, params?: Record<string, unknown>): string {
	const message = CATALOGUES[currentLanguage()]?.[key] ?? en[key];
	if (message === undefined) {
		// Loud, not silent: an untranslated key is a bug and should look like one.
		if (typeof console !== 'undefined') console.warn(`[i18n] missing key: ${key}`);
		return String(key);
	}
	if (typeof message === 'string') return fill(message, params);
	const count = Number(params?.n ?? params?.count ?? 0);
	const variant = count === 1 ? message.one : message.other;
	return fill(variant, params);
}

/**
 * A number in the reader's notation.
 *
 * This is not decoration. Dutch writes 3,5 mm and English 3.5 mm, and a laser
 * user reads those numbers off the screen and types them into a machine. The app
 * used to force the Dutch comma everywhere, which is wrong the moment the
 * interface is not Dutch.
 */
export function number(value: number, decimals?: number): string {
	if (!Number.isFinite(value)) return '—';
	return new Intl.NumberFormat(locale(), {
		minimumFractionDigits: decimals,
		maximumFractionDigits: decimals ?? 3
	}).format(value);
}

/**
 * A number for a column or a field: the reader's decimal mark, and no thousands mark.
 *
 * "1.000" mm/s under "12,5" reads as one millimetre, and a field that shows it takes it
 * back as 1.
 */
export function plain(value: number): string {
	if (!Number.isFinite(value)) return '—';
	return new Intl.NumberFormat(locale(), { maximumFractionDigits: 3, useGrouping: false }).format(value);
}

/** What somebody typed as a number: a comma is a decimal mark too. `null` is no number. */
export function typed(text: string): number | null {
	const value = Number(text.trim().replace(',', '.'));
	return text.trim() && Number.isFinite(value) ? value : null;
}

/** The mark between whole and tenths that this reader writes. */
function decimalMark(): string {
	return plain(0.5).charAt(1);
}

/** A stored number ("12.5") with the reader's decimal mark, digit for digit; no number stays. */
export function withMark(text: string): string {
	return /^[+-]?\d*[.,]?\d*$/.test(text) ? text.replace(/[.,]/, decimalMark()) : text;
}

/**
 * What somebody types in a number field.
 *
 * The reader's own mark is always the decimal one, and the other one is too: "0.5" is a
 * half in Dutch as well. Only "1.250" is not clear there, because Dutch also writes
 * twelve hundred and fifty that way; the same holds for "1,250" in English. Then the field
 * decides: with a maximum of 100 it can only be one and a quarter. When both are possible,
 * nothing is chosen, and `either` holds the two for the reader to choose from.
 */
export function readNumber(
	raw: string,
	min: number | null = null,
	max: number | null = null
): { value: number | null; either?: [number, number] } {
	const text = raw.trim();
	const marks = text.match(/[.,]/g) ?? [];
	const last = marks[marks.length - 1];
	const groups = marks.slice(0, -1);
	const single = marks.length < 2;
	if (!single) {
		// 1.250,5 or 1,250.5 or 1.250.000: only as a thousands mark does the first one fit.
		const fraction = groups.includes(last) ? '' : `(?:\\${last}\\d*)`;
		const whole = new RegExp(`^[+-]?[1-9]\\d{0,2}(?:\\${groups[0]}\\d{3})+${fraction}$`);
		if (!whole.test(text)) return { value: null };
		return { value: Number(text.replaceAll(groups[0], '').replace(',', '.')) };
	}
	const value = Number(text.replace(',', '.'));
	if (!text || !Number.isFinite(value)) return { value: null };
	if (!last || last === decimalMark() || !/^[+-]?[1-9]\d{0,2}[.,]\d{3}$/.test(text)) return { value };
	const thousands = Number(text.replace(last, ''));
	const fits = [thousands, value].filter((n) => (min === null || n >= min) && (max === null || n <= max));
	if (fits.length === 2) return { value: null, either: [thousands, value] };
	return { value: fits[0] ?? value };
}

/**
 * A list of numbers (or of words) in the reader's own notation.
 *
 * Not `join(', ')`. In Dutch the decimal mark *is* a comma, so three positions came out
 * as "Op 10, 33,5, 70 procent" — four numbers to read, not three. `Intl.ListFormat`
 * writes "10, 33,5 en 70" in Dutch and "10, 33.5 and 70" in English, and the separator
 * can then never be the decimal mark. Style "unit" ("10, 33,5, 70") would keep the
 * ambiguity, so this is the long form on purpose.
 */
export function list(parts: string[]): string {
	if (parts.length <= 1) return parts[0] ?? '';
	return new Intl.ListFormat(locale(), { style: 'long', type: 'conjunction' }).format(parts);
}

/** A length, with its unit. Keeps the space that stops "10mm". */
export function mm(value: number | null | undefined, decimals = 1): string {
	if (value === null || value === undefined || !Number.isFinite(value)) return '—';
	return `${number(value, decimals)} mm`;
}

/**
 * How long ago, in words.
 *
 * `Intl.RelativeTimeFormat` rather than our own table of Dutch phrases: every
 * language it knows comes for free, including the ones we have not translated
 * yet.
 */
export function ago(when: string | number | Date | null | undefined): string {
	if (!when) return '—';
	const then = toDate(when);
	if (!then) return String(when);
	const seconds = (then.getTime() - Date.now()) / 1000;
	const format = new Intl.RelativeTimeFormat(locale(), { numeric: 'auto' });
	const steps: [Intl.RelativeTimeFormatUnit, number][] = [
		['second', 60],
		['minute', 60],
		['hour', 24],
		['day', 7],
		['week', 4.348],
		['month', 12],
		['year', Infinity]
	];
	let value = seconds;
	for (const [unit, size] of steps) {
		if (Math.abs(value) < size) return format.format(Math.round(value), unit);
		value /= size;
	}
	return format.format(Math.round(value), 'year');
}

/** A date and time, short. */
export function dateTime(when: string | number | Date | null | undefined): string {
	if (!when) return '—';
	const then = toDate(when);
	if (!then) return String(when);
	return new Intl.DateTimeFormat(locale(), { dateStyle: 'short', timeStyle: 'short' }).format(then);
}

/** The same moments with seconds, for the ones that would otherwise read alike. */
export function dateTimes(moments: string[]): string[] {
	const short = moments.map((one) => dateTime(one));
	return moments.map((one, i) => {
		const then = toDate(one);
		if (!then || short.indexOf(short[i]) === short.lastIndexOf(short[i])) return short[i];
		return new Intl.DateTimeFormat(locale(), { dateStyle: 'short', timeStyle: 'medium' }).format(then);
	});
}

export function toDate(when: string | number | Date): Date | null {
	const then = when instanceof Date ? when : new Date(typeof when === 'string' ? sqlToIso(when) : when);
	return Number.isNaN(then.getTime()) ? null : then;
}

/**
 * SQLite hands back `2026-08-20 19:22:48` in UTC without saying so, and
 * `new Date()` reads that as local time — an hour or two of silent drift in the
 * "used 3 minutes ago" line.
 */
function sqlToIso(value: string): string {
	return /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(value) ? `${value.replace(' ', 'T')}Z` : value;
}

/**
 * Sentences that stay on the screen after they are made: a notice, a refusal, an alarm.
 *
 * They are kept as text, so somebody who switched the language kept reading them in the old
 * one. `keep` remembers how the text was made, and `again` makes it once more in the language
 * of now. What was not made here, such as a name or a sentence of the engine, stays as it is.
 */
const KEPT = new Map<string, () => string>();
/** Far more than one screen shows; the oldest goes first. */
const KEEPS = 200;

export function keep(make: () => string): string {
	const text = make();
	KEPT.delete(text);
	KEPT.set(text, make);
	if (KEPT.size > KEEPS) KEPT.delete(KEPT.keys().next().value!);
	return text;
}

export function again<T extends string | null | undefined>(text: T): T {
	return ((text && KEPT.get(text)?.()) ?? text) as T;
}

/** The request did not arrive, or its answer did not. */
export function noAnswer(cause: unknown): string {
	// What a browser throws when there is no line: "Failed to fetch" tells nobody anything.
	if (cause instanceof TypeError)
		return keep(() =>
			t(globalThis.navigator?.onLine === false ? 'error.noNetwork' : 'error.serverGone')
		);
	const message = cause instanceof Error ? cause.message : String(cause);
	return keep(() => t('error.network', { message }));
}

/** The code of a refusal, for the few places that act on one instead of only saying it. */
export function apiErrorCode(response: Response): string | null {
	return response.headers.get('X-OpenKerf-Error');
}

/**
 * A refusal that came in an answer instead of in a header: its code, or the API's sentence.
 *
 * `values` is what the sentence needs, exactly as the API sent it.
 */
export function translateCode(
	code: string | null,
	sentence: string | null,
	values?: Record<string, unknown> | null
): string {
	return keep(
		() => (code ? said(code, values ?? undefined) : null) ?? sentence ?? t('notice.failed')
	);
}

/**
 * Something the API says in an answer without refusing: a warning, or what was left out.
 *
 * `text` is the English of it, and that is what is shown for a code we do not know.
 */
export type Note = { code: string; text: string; values?: Record<string, unknown> };

/** That, in the reader's language. */
export function noteText(note: Note): string {
	return translateCode(note.code, note.text, note.values);
}

/**
 * The sentence for a refusal from our own API.
 *
 * The API sends its sentence in `detail` and names the refusal in `X-OpenKerf-Error`. A
 * code we know wins, because it can be said in the reader's language, with the values of
 * `X-OpenKerf-Error-Values` in the reader's notation. Anything else falls back to
 * `detail`, which is English — the source language of that layer. So does a refusal whose
 * values went missing on the way: an English sentence with its number says more than one in
 * the reader's language with a hole where the number was.
 *
 * A fallback of our own comes as a function, `() => t('…')`: as text it would stay in the
 * language it was made in.
 */
export function apiError(
	response: Response,
	detail: string | (() => string) | null | undefined
): string {
	const code = apiErrorCode(response);
	const values = apiErrorValues(response);
	return keep(() => (code ? said(code, values) : null) ?? (typeof detail === 'function' ? detail() : detail) ?? t('notice.failed'));
}

/** The text of a refusal, or null when we have none or lack something it names. */
function said(code: string, carried: Record<string, unknown> | undefined): string | null {
	const key = `api.${code}` as MessageKey;
	if (!(key in en)) return null;
	const values = written(carried);
	// These two say in a second sentence what is left on the machine, and that sentence is
	// chosen from the values. Without them there is nothing to choose it from.
	if (BROKE_OFF.has(code) && typeof carried?.announced === 'boolean') {
		values.what = whatIsLeft(carried);
	}
	return named(key).every((name) => values[name] !== undefined && values[name] !== null)
		? t(key, values)
		: null;
}

/** The values a message names: `{sent}`, `{chunks}`. */
function named(key: MessageKey): string[] {
	const message: unknown = en[key];
	const text = typeof message === 'string' ? message : Object.values(message as object).join(' ');
	return [...text.matchAll(/\{(\w+)\}/g)].map((found) => found[1]);
}

/**
 * The refusals that break off in the middle of sending a file.
 *
 * By code and not by "does the message hold a `{what}`": the next message that wants a
 * placeholder of that name would otherwise be given upload advice, or fall back to
 * English for want of an `announced` it was never going to carry. `ruida_upload.py`
 * raises exactly these two.
 */
const BROKE_OFF = new Set(['upload.stalled', 'upload.interrupted']);

/**
 * What an upload that broke off has left on the machine — one of four sentences.
 *
 * The same four the API layer picks between in `ruida_upload._interrupted`, and the
 * same order, because the difference between the first two is the thing this whole
 * refusal exists to say. `sent` counts blocks and `sent === 0` is true at two moments:
 * before the name went out, and after it. From the second one onwards the receiver has
 * opened a file on the panel under that name (`ruida/emulator.py:757`), so a reader who
 * is told there is nothing to clean up leaves an empty file of their own name behind.
 *
 * Which is why this reads `announced` and not the counter. The engine layer got this
 * wrong twice before it split the flag off from the count; branching on the numbers
 * here would make the same mistake once more, in the reader's own language.
 */
function whatIsLeft(carried: Record<string, unknown>): string {
	const sent = Number(carried.sent ?? 0);
	const chunks = Number(carried.chunks ?? 0);
	if (sent === 0 && carried.announced !== true) return t('upload.left.none');
	if (sent === 0) return t('upload.left.named');
	if (sent < chunks) return t('upload.left.partial');
	return t('upload.left.whole');
}

/**
 * The values a coded refusal brings along, exactly as they were sent.
 *
 * Split from `written` below because two of them are not for reading: `announced`
 * decides which sentence is said, and `sent` and `chunks` are compared with each other
 * to do it. Once through `Intl` a block count is the string "1.200", and comparing that
 * with another string is not the comparison the API made.
 */
export function apiErrorValues(response: Response): Record<string, unknown> | undefined {
	const raw = response.headers.get('X-OpenKerf-Error-Values');
	if (!raw) return undefined;
	try {
		const parsed = JSON.parse(raw);
		if (!parsed || typeof parsed !== 'object') return undefined;
		return parsed as Record<string, unknown>;
	} catch {
		return undefined;
	}
}

/**
 * The values of a refusal as they go into its sentence.
 *
 * Numbers go through `Intl`, here as everywhere else. A refusal is not a place where the
 * app may write in another notation than the panel behind it: measured with a Dutch
 * reader, "Deze lijst heeft 1001 rijen en deze app draagt er hooguit 1000" beside a canvas
 * that writes 1.001 everywhere. A `field` is the name the API has for a field, and the
 * screen has its own word for it. Everything else — the name of a layer, a column, a file —
 * is the reader's own and is left exactly as it came.
 */
function written(carried: Record<string, unknown> | undefined): Record<string, unknown> {
	const texts: Record<string, unknown> = {};
	for (const [name, value] of Object.entries(carried ?? {})) {
		// `n` and `count` are left as they came: `t()` picks the singular or the plural from
		// them, and it reads them with `Number()`. A Dutch "1.000" would parse back as 1 and
		// put a refusal about a thousand rows in the singular.
		const selects = name === 'n' || name === 'count';
		if (typeof value === 'number' && !selects) texts[name] = number(value);
		else if (Array.isArray(value)) texts[name] = list(value.map((one) => (typeof one === 'number' ? number(one) : String(one))));
		else if (name === 'field') texts[name] = fieldName(String(value));
		else texts[name] = value;
	}
	return texts;
}

/** `length_mm` as the reader knows it: "Length", "Lengte". */
function fieldName(name: string): string {
	const key = `api.field.${name.replace(/_(\w)/g, (_, next: string) => next.toUpperCase())}`;
	return key in en ? t(key as MessageKey) : name;
}
