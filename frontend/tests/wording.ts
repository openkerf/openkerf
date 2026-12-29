/**
 * How OpenKerf speaks: the word list, the lengths, and the exceptions with their reasons.
 *
 * The list itself is in `DESIGN.md` under "Words", where a writer looks first. This file is
 * the same list as data, so that `wording.test.ts` can hold both catalogues to it.
 *
 * What a text *is* — a button, a tooltip, a line of help — is read from the place where the
 * app uses it and never from the name of its key: a key called `help` that sits on a button
 * is a button. The reading is done on the syntax tree of every component, so a text that
 * moves to another place gets the limit of that place.
 */
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join, relative } from 'node:path';
import { parse } from 'svelte/compiler';
import ts from 'typescript';
import { en } from '../src/lib/i18n/en.ts';

const SRC = join(dirname(fileURLToPath(import.meta.url)), '..', 'src');

// ── The words ────────────────────────────────────────────────────────────────

/**
 * One word per concept. `goes` holds what may no longer be said for it.
 *
 * Some of the words that go have a second, honest meaning ("server" in "web server"); a text
 * that needs one stands in `KEEPS` with the reason.
 */
export const WORDS: {
	concept: string;
	en: string;
	nl: string;
	goes: { en: RegExp[]; nl: RegExp[] };
}[] = [
	{
		concept: 'the third tab',
		en: 'Burn',
		nl: 'Branden',
		goes: { en: [/\bJob tab\b/i], nl: [/\btab(blad)? (Klus|Opdracht|Job)\b/i, /\bKlus-?tab/i] }
	},
	{
		concept: 'what the machine is given',
		en: 'job',
		nl: 'opdracht',
		goes: { en: [], nl: [/\bklus\w*/i, /\bjobs?\b/i] }
	},
	{
		concept: 'values for a material',
		en: 'material setting',
		nl: 'materiaalinstelling',
		// Presetariat is the name of the shared catalogue.
		goes: { en: [/\bpresets?\b/i], nl: [/preset(?!ariat)/i] }
	},
	{
		concept: 'the board with squares',
		en: 'test grid',
		nl: 'testraster',
		goes: {
			en: [/\btest[ -]?boards?\b/i, /\bboards?\b/i, /\btest rasters?\b/i],
			nl: [/test-?bord/i, /\bbord(en|je|jes)?\b/i, /\brasters?\b/i, /\btestplaat/i]
		}
	},
	{
		concept: 'the material in the machine and its drawing',
		en: 'sheet',
		nl: 'vel',
		goes: { en: [/\bplates?\b/i], nl: [/\b(plaat|platen|plaatje|plaatjes)\b/i] }
	},
	{
		concept: 'its first name',
		en: 'Sheet 1',
		nl: 'Vel 1',
		goes: { en: [], nl: [/\bsheets?\b/i] }
	},
	{
		concept: 'looking before burning',
		en: 'check',
		nl: 'controle',
		goes: { en: [/\bpre-?flight\b/i], nl: [/\bpre-?flight\b/i] }
	},
	{
		concept: 'the key to a protected OpenKerf',
		en: 'access code',
		nl: 'toegangscode',
		goes: { en: [/\btokens?\b/i], nl: [/\btokens?\b/i] }
	},
	{
		concept: 'how often a layer burns',
		en: 'passes',
		nl: 'herhalingen',
		goes: { en: [], nl: [/\bpass(es)?\b/i, /\bgang(en)?\b/i, /\bdoorgang(en)?\b/i] }
	},
	{
		concept: 'taking away for good',
		en: 'remove',
		nl: 'verwijderen',
		goes: {
			en: [/\bthr(ow|ew)(s|n|ing)?\b[^.]{0,20}\baway\b/i, /\bdiscard/i, /\bclear(s|ed|ing)? out\b/i],
			nl: [/\bweg(gooi|gegooi|te gooien)/i, /\bgooi(t|en|de)?\b/i, /\bwis(sen|t)?\b/i]
		}
	},
	{
		concept: 'the program',
		en: 'OpenKerf, or nothing',
		nl: 'OpenKerf, or nothing',
		goes: {
			en: [/\bengines?\b/i, /\bservers?\b/i, /\bdrivers?\b/i, /\bAPI\b/],
			nl: [/\bengines?\b/i, /\bservers?\b/i, /\bdrivers?\b/i, /\bAPI\b/, /\bstuurprogramma/i]
		}
	},
	{
		concept: 'where you draw',
		en: 'bed',
		nl: 'bed',
		goes: { en: [/\bcanvas\b/i], nl: [/\bcanvas\b/i, /\bteken(vlak|veld)\b/i, /\bwerkvlak\b/i] }
	},
	{
		concept: 'the box in the machine',
		en: 'controller',
		nl: 'besturing',
		goes: { en: [], nl: [/\bcontrollers?\b/i] }
	},
	{
		concept: 'tracing the outline without burning',
		en: 'Show outline',
		nl: 'Omtrek tonen',
		goes: { en: [/\bfram(e|es|ed|ing)\b/i], nl: [/\bkaders?\b/i, /\bfram(e|es|en)\b/i] }
	},
	{
		concept: 'to 0,0 of the bed',
		en: 'Corner of the bed',
		nl: 'Hoek van het bed',
		goes: { en: [/\borigins?\b/i], nl: [/\boorsprong/i] }
	},
	{
		concept: 'to the zero point of the work',
		en: 'Zero point',
		nl: 'Nulpunt',
		goes: { en: [/\bhome point\b/i], nl: [/\bstartpunt van het werk\b/i] }
	},
	{
		concept: 'moving the head step by step',
		en: 'move',
		nl: 'verplaatsen',
		goes: { en: [/\bjog(s|ged|ging)?\b/i], nl: [/\bjog/i] }
	}
];

/** The app is OpenKerf and the reader is "you": nobody in between says "I" or "we". */
export const FIRST_PERSON = {
	en: /\b(I|I'm|I'll|we|we're|we'll|us|our|ours|my|me|mine)\b/i,
	nl: /\b(ik|we|wij|ons|onze|mijn|mij)\b/i
};

// ── The lengths ──────────────────────────────────────────────────────────────

export type Kind = 'button' | 'tooltip' | 'help' | 'refusal' | 'fold' | 'label';

/** In words. A button is a verb and at most three more. */
export const LIMIT: Record<Kind, number> = {
	button: 4,
	tooltip: 12,
	help: 20,
	refusal: 25,
	fold: 40,
	/** A heading, the name of a field, a word that reports a state: a name and no sentence. */
	label: 12
};

/**
 * How many words a reader reads.
 *
 * What the app fills in counts as one word; a number, a unit or a sign on its own does not.
 */
export function words(text: string): number {
	return text
		.replace(/\{[^{}]*\}/g, ' x ')
		.replace(/\((x|×|mm|%|\/|s|\W)+\)/g, ' ')
		.split(/\s+/)
		.filter((word) => /\p{L}/u.test(word) && !/^\W*(mm|cm|mm\/s|dpi|ms)\W*$/.test(word)).length;
}

/** Every wording of a message: one, or the singular and the plural. */
export function forms(message: unknown): string[] {
	return typeof message === 'string' ? [message] : Object.values(message as Record<string, string>);
}

// ── What a text is, from where it is used ─────────────────────────────────────

type Node = { type: string; name?: string; start?: number; [field: string]: unknown };

/** Attributes, properties and variables whose name says what the text in them is for. */
const PLACE: [RegExp, Kind][] = [
	[/^(explain|off|tooltip|why|hint|tip|title_?why|reason)$/, 'tooltip'],
	[/^(help|text|body|sentence|advice|means|blurb|uitleg|anchor)$/, 'help'],
	[/^(error|fout|refusal|melding|message)$/, 'refusal'],
	[/^(label|title|head|name|short|long|word|woord|aria-label|aria-description|placeholder|alt|legend|suffix|unit|kop|caption|said)$/, 'label']
];

const place = (name: string): Kind | null => PLACE.find(([rule]) => rule.test(name))?.[1] ?? null;

/** The strictest use decides, so that a text fits the smallest of the places it stands in. */
const RANK: Kind[] = ['button', 'tooltip', 'help', 'refusal', 'fold', 'label'];
const strictest = (kinds: Kind[]): Kind =>
	kinds.reduce((a, b) => (RANK.indexOf(a) <= RANK.indexOf(b) ? a : b));

const isElement = (node: Node) =>
	/^(RegularElement|Component|SvelteElement|SvelteComponent|TitleElement)$/.test(node.type);

/** The fixed part of an attribute: the classes of an element, its role. */
function written(node: Node, attribute: string): string {
	const found = (node.attributes as Node[] | undefined)?.find((a) => a.name === attribute);
	const value = found?.value;
	const parts = Array.isArray(value) ? value : value ? [value] : [];
	return parts.map((part: Node) => String(part.data ?? '')).join(' ');
}

/** What the text of this element is, or nothing when the element around it decides. */
function elementKind(node: Node): Kind | null {
	const name = node.name!;
	const classes = written(node, 'class');
	const role = written(node, 'role');
	if (name === 'Why') return 'fold';
	if (name === 'Notice' || /\b(notice|error|fout|danger)\b/.test(classes) || role === 'alert')
		return 'refusal';
	// A chip or a badge is a value or a state, also where you can press it.
	if (/\b(badge|chip)\b/.test(classes)) return 'label';
	if (name === 'button' || /\b(btn|link)\b/.test(classes) || name === 'a') return 'button';
	if (/^(h[1-6]|label|legend|summary|option|th|dt|strong|title)$/.test(name)) return 'label';
	if (/\b(badge|label-section|field-label|title|chip|mono|figures)\b/.test(classes)) return 'label';
	if (/\bhelp\b/.test(classes) || /^(p|li|dd)$/.test(name)) return 'help';
	return null;
}

/** What the place of a node says about the text in it. `path` runs from the root to the node. */
function placeOf(path: Node[]): Kind | null {
	for (let i = path.length - 1; i >= 0; i--) {
		const node = path[i];
		if (node.type === 'NewExpression' && (node.callee as Node).name === 'Error') return 'refusal';
		if (node.type === 'Attribute') {
			const owner = path[i - 1];
			// The title of a window or an empty state is a heading; on an element it is a tooltip.
			if (node.name === 'title') return owner?.type === 'Component' ? 'label' : 'tooltip';
			const said = place(node.name!);
			if (said) return said;
			return null;
		}
		if (node.type === 'Property') {
			const key = node.key as Node;
			const said = place(String(key.name ?? key.value));
			if (said) return said;
		}
		if (node.type === 'AssignmentExpression') {
			const left = node.left as Node;
			const said = place(String((left.property as Node)?.name ?? left.name));
			if (said) return said;
		}
		if (isElement(node)) {
			const said = elementKind(node);
			// A paragraph in a "Why?" fold is that fold's text, whatever element holds it.
			if (said === 'help' && path.slice(0, i).some((one) => one.name === 'Why')) return 'fold';
			if (said) return said;
		}
		// `keep(() => t(…))` makes the sentence where the call stands.
		if (keptBy(path[i - 1], node)) continue;
		if (/Function|Program/.test(node.type)) return null;
	}
	return null;
}

/** Is this the function `keep` or `apiError` makes its sentence with? */
const keptBy = (call: Node | undefined, made: Node): boolean =>
	call?.type === 'CallExpression' &&
	/^(keep|apiError)$/.test(String((call.callee as Node).name)) &&
	/Function/.test(made.type);

/** The name of the variable or the function a node stands in, nearest first. */
function holder(path: Node[]): string | null {
	for (let i = path.length - 1; i >= 0; i--) {
		const node = path[i];
		if (node.type === 'VariableDeclarator' || node.type === 'FunctionDeclaration') {
			const name = (node.id as Node | undefined)?.name;
			if (name) return name;
		}
		if (node.type === 'AssignmentExpression' && (node.left as Node).name)
			return (node.left as Node).name!;
	}
	return null;
}

function walk(node: unknown, path: Node[], visit: (node: Node, path: Node[]) => void): void {
	if (!node || typeof node !== 'object') return;
	if (Array.isArray(node)) return node.forEach((one) => walk(one, path, visit));
	const here = node as Node;
	const typed = typeof here.type === 'string';
	if (typed) visit(here, path);
	const next = typed ? [...path, here] : path;
	for (const field in here)
		if (!/^(loc|css|metadata|leadingComments|trailingComments|name_loc)$/.test(field))
			walk(here[field], next, visit);
}

const sources = (directory: string): string[] =>
	readdirSync(directory).flatMap((name) => {
		const path = join(directory, name);
		if (statSync(path).isDirectory()) return name === 'i18n' ? [] : sources(path);
		return /\.(svelte|ts)$/.test(name) ? [path] : [];
	});

/**

/** Per key: every place it is used in, as a kind. */
const uses: Map<string, { kind: Kind; at: string }[]> = (() => {
	const found = new Map<string, { kind: Kind; at: string }[]>();
	const add = (key: string, kind: Kind, at: string) =>
		found.set(key, [...(found.get(key) ?? []), { kind, at }]);
	for (const file of sources(SRC)) {
		const source = readFileSync(file, 'utf8');
		const at = relative(SRC, file);
		if (file.endsWith('.svelte')) {
			const names: { name: string; path: Node[] }[] = [];
			const texts: { key: string; path: Node[]; start: number }[] = [];
			walk(parse(source, { modern: true }), [], (node, path) => {
				if (node.type === 'Identifier') names.push({ name: node.name!, path });
				if (node.type === 'Literal' && String(node.value) in en)
					texts.push({ key: String(node.value), path, start: node.start ?? 0 });
				if (node.type === 'TemplateLiteral') {
					const parts = (node.quasis as Node[]).map((q) => (q.value as { cooked: string }).cooked);
					if (parts.length < 2 || !/^[a-zA-Z]+\./.test(parts[0])) return;
					for (const key of Object.keys(en))
						if (key.startsWith(parts[0]) && key.endsWith(parts.at(-1)!))
							texts.push({ key, path, start: node.start ?? 0 });
				}
			});
			const through = (path: Node[], seen: string[]): Kind[] => {
				const here = placeOf(path);
				if (here) return [here];
				const name = holder(path);
				if (!name || seen.includes(name) || seen.length > 3) return [];
				return names
					// What a press runs is not what the button says.
					.filter((one) => !one.path.some((node) => node.type === 'Attribute' && /^on/.test(node.name!)))
					.filter((one) => one.name === name && holder(one.path) !== name)
					.flatMap((one) => through(one.path, [...seen, name]));
			};
			for (const { key, path, start } of texts) {
				const kinds = through(path, []);
				add(key, kinds.length ? strictest(kinds) : 'help', `${at}:${source.slice(0, start).split('\n').length}`);
			}
		} else {
			const tree = ts.createSourceFile(file, source, ts.ScriptTarget.ES2022, true);
			const visit = (node: ts.Node, inside: string[]): void => {
				const keys = ts.isStringLiteralLike(node) && node.text in en ? [node.text] : [];
				for (const key of keys) {
					const said = inside.map(place).find(Boolean) ?? null;
					add(key, moduleKind(at, inside, said, ts.isArrayLiteralExpression(node.parent)), `${at}:${tree.getLineAndCharacterOfPosition(node.getStart()).line + 1}`);
				}
				let name = '';
				if (ts.isPropertyAssignment(node) || ts.isVariableDeclaration(node) || ts.isFunctionDeclaration(node) || ts.isMethodDeclaration(node))
					name = node.name?.getText() ?? '';
				if (ts.isBinaryExpression(node) && node.operatorToken.kind === ts.SyntaxKind.EqualsToken)
					name = node.left.getText().split('.').at(-1) ?? '';
				ts.forEachChild(node, (child) => visit(child, name ? [name, ...inside] : inside));
			};
			visit(tree, []);
		}
	}
	return found;
})();

/**
 * In a plain module there is no element around a text, so the module says what it is. The
 * handlings in `actions.ts` are menu rows: a name (a button), and a reason or an explanation
 * that shows on hover.
 */
function moduleKind(file: string, inside: string[], said: Kind | null, listed: boolean): Kind {
	if (file === 'lib/actions.ts') {
		if (said) return said === 'label' ? 'button' : said;
		return listed ? 'button' : 'tooltip';
	}
	return said ?? 'help';
}

/** Where a text stands, for a message that has to say it. */
export const usedAt = (key: string): string[] => (uses.get(key) ?? []).map((use) => `${use.at} (${use.kind})`);

export function kindOf(key: string): Kind {
	const found = uses.get(key);
	return found ? strictest(found.map((use) => use.kind)) : key.startsWith('api.') ? 'refusal' : 'help';
}

// ── The exceptions ───────────────────────────────────────────────────────────

/** A text that keeps a word that goes, and why. */
export const KEEPS: Record<string, string> = {};

/** A text that is longer than its limit: only safety or loss of work is a reason. */
export const LONGER: Record<string, string> = {
	'api.machine.jobBrokeOff':
		'Safety: it says what the machine may still burn and which stop works. It is the evidence in a fold; the stop itself is said above it in the alarm.'
};
