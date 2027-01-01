/**
 * What is in the laser: the materials to choose from, and what they look like.
 */
import { t, type MessageKey } from './i18n/core.ts';
import type { LibraryStore, Material, Preset } from './library.svelte';
import type { Sheet, SheetStore } from './sheets.svelte';

/** A material there are starting values for; see `Starter.materials` on the server. */
export type CommonMaterial = {
	name: string;
	synonyms: string[];
	/** The material of the library it is, if it is in there. */
	material_id: number | null;
	thicknesses: number[];
	/** What is not in the library yet for this machine. */
	ids: string[];
	/** The laser those values are for. */
	power_watt: number | null;
};

/** The catalogue's materials: their names there are Dutch, whoever reads them. */
const COMMON: Record<string, MessageKey> = {
	'Acrylaat (gegoten)': 'material.castAcrylic',
	'Acrylaat (geëxtrudeerd)': 'material.extrudedAcrylic',
	'Berkentriplex': 'material.birch',
	'Geanodiseerd aluminium': 'material.aluminium',
	'Glas': 'material.glass',
	'Karton': 'material.card',
	'Kurk': 'material.cork',
	'Leer (plantaardig gelooid)': 'material.leather',
	'MDF': 'material.mdf',
	'Massief eiken': 'material.oak',
	'Papier': 'material.paper',
	'Populieren triplex': 'material.poplar',
	'Rubber (lasergraveerbaar)': 'material.rubber',
	'Steen (leisteen)': 'material.slate',
	'Vilt (wol)': 'material.felt',
};
/** A common material in the language of the reader. What is in the library stays as it is. */
export function commonName(name: string): string {
	return Object.hasOwn(COMMON, name) ? t(COMMON[name]) : name;
}

export type MaterialChoice = {
	name: string;
	/** `null`: not in the library yet. */
	id: number | null;
	/** The thicknesses there are settings for on this machine. */
	thicknesses: number[];
	/**
	 * The name in the catalogue whose starting values come along, or `null`. Only for a
	 * material without settings on this machine: nothing gets mixed into somebody's own.
	 */
	fetch: string | null;
};

/**
 * What can be chosen: first what the library holds, the last used one in front, then the
 * common materials it does not hold, those with most values first.
 */
export function materialChoices(
	materials: Pick<Material, 'id' | 'name'>[],
	presets: Pick<Preset, 'material_id' | 'machine_id' | 'thickness_mm' | 'last_used_at'>[],
	machine: number | null,
	common: CommonMaterial[]
): MaterialChoice[] {
	const mine = materials.map((material) => {
		const own = presets.filter((p) => p.material_id === material.id && p.machine_id === machine);
		const known = common.find((c) => c.material_id === material.id);
		const fetch = !own.length && known?.ids.length ? known.name : null;
		return {
			name: material.name,
			id: material.id,
			thicknesses: fetch ? known!.thicknesses : numbers(own.map((p) => p.thickness_mm)),
			fetch,
			used: own.map((p) => p.last_used_at ?? '').sort().at(-1) ?? ''
		};
	});
	mine.sort((a, b) => b.used.localeCompare(a.used) || a.name.localeCompare(b.name));
	const rest = common
		.filter((c) => c.material_id === null && c.ids.length)
		.sort((a, b) => b.ids.length - a.ids.length || a.name.localeCompare(b.name));
	return [
		...mine.map(({ name, id, thicknesses, fetch }) => ({ name, id, thicknesses, fetch })),
		...rest.map((c) => ({ name: commonName(c.name), id: null, thicknesses: c.thicknesses, fetch: c.name }))
	];
}

function numbers(values: (number | null)[]): number[] {
	return [...new Set(values.filter((v): v is number => v !== null))].sort((a, b) => a - b);
}

/** This material on the sheet, with its starting values in the library if it has none. */
export async function chooseMaterial(
	choice: MaterialChoice,
	sheet: Sheet,
	sheets: SheetStore,
	library: LibraryStore
): Promise<boolean> {
	let id = choice.id;
	library.taken = null;
	if (choice.fetch) {
		const taken = await library.takeStarters(choice.fetch, choice.name);
		if (!taken) return false;
		id = taken.material_id;
		library.taken = {
			sheet: sheet.id,
			before: sheet.material_id,
			added: taken.added,
			batch: taken.import_batch
		};
	}
	await sheets.update(sheet.id, { material_id: id });
	return !sheets.error;
}

export type MaterialLook =
	| 'ply' | 'wood' | 'mdf' | 'acrylic' | 'leather' | 'card' | 'paper' | 'cork' | 'felt'
	| 'metal' | 'glass' | 'stone' | 'rubber' | 'unknown';

/** Where a CO2 laser leaves a light mark and not a dark one. */
export const marksLight = (look: MaterialLook) => ['stone', 'glass', 'metal', 'acrylic'].includes(look);

/**
 * What a material looks like, by its name.
 *
 * Guessing on the name is crude, but the alternative is a field nobody fills in. An unknown
 * material gets a neutral picture: that is more honest than suggesting wood.
 */
export function materialLook(name: string | null): MaterialLook {
	const n = (name ?? '').toLowerCase();
	const table: [RegExp, MaterialLook][] = [
		[/mdf|hdf|vezelplaat|fibreboard/, 'mdf'],
		[/triplex|multiplex|plywood/, 'ply'],
		[/hout|wood|berk|birch|populier|poplar|eiken|\boak|beuk|beech|bamboe|bamboo|walnoot|walnut/, 'wood'],
		[/acryl|plexi|pmma|perspex/, 'acrylic'],
		[/leer(?!l)|leather/, 'leather'],
		[/karton|cardboard|grijsbord/, 'card'],
		[/papier|paper/, 'paper'],
		[/kurk|cork/, 'cork'],
		[/vilt|felt/, 'felt'],
		[/rubber/, 'rubber'],
		[/glas/, 'glass'],
		[/steen|slate|stone|marmer|marble|tegel|\btile/, 'stone'],
		[/staal|metaal|alu|steel|metal|messing|rvs|inox|chroom|koper|brass|copper|titaan/, 'metal']
	];
	return table.find(([word]) => word.test(n))?.[1] ?? 'unknown';
}

/** Acrylic is sold by its colour, and the colour stands in the name. */
const ACRYLIC: [RegExp, string][] = [
	[/zwart|black/, 'black'],
	[/rood|rode\b|\bred\b/, 'red'],
	[/oranje|orange/, 'orange'],
	[/geel|gele\b|yellow/, 'yellow'],
	[/groen|green/, 'green'],
	[/blauw|blue/, 'blue']
];

/** The colour of a material: the name of its token in `tokens.css`, after `--mat-`. */
export function materialPaint(name: string | null): string {
	const look = materialLook(name);
	if (look === 'acrylic') {
		const colour = ACRYLIC.find(([word]) => word.test((name ?? '').toLowerCase()))?.[1];
		return colour ? `acrylic-${colour}` : look;
	}
	return look === 'ply' ? 'wood' : look === 'card' ? 'cardboard' : look;
}

/**
 * How values from another laser land on this one, or `null` when that says nothing.
 *
 * Within a tenth two tubes are alike. A stronger one gets through where this one does not.
 */
export function powerGap(theirs: number | null | undefined, mine: number | null | undefined) {
	if (!theirs || !mine) return null;
	const ratio = theirs / mine;
	return ratio > 1.1 ? 'stronger' : ratio < 0.9 ? 'weaker' : null;
}
