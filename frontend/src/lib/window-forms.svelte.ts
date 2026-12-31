/**
 * What was filled in in a window that is closed again.
 *
 * It stays until it is used or the page is reloaded, as with the pages of the panel
 * (`panel-page.svelte.ts`). Closing the window threw a whole test grid away.
 */
import type { GridAxis } from './api';

export const NEW_GRID = {
	material_id: null as number | null,
	caption: '',
	thickness_mm: '3',
	operation: 'snijden',
	row_axis: 'speed' as GridAxis,
	column_axis: 'power' as GridAxis,
	speed_min: '5',
	speed_max: '25',
	speed_steps: '4',
	power_min: '40',
	power_max: '80',
	power_steps: '4',
	interval_min: '0.05',
	interval_max: '0.3',
	interval_steps: '4',
	// The values of the quantity that is not on an axis.
	speed_mm_s: '15',
	power_percent: '60',
	interval_mm: '0.1',
	cell_mm: '8',
	gap_mm: '2',
	// The same for the whole board. The case: a material that almost cuts through
	// at 5 mm/s and that you want to try at 8 mm/s in two passes.
	passes: '1',
	// 20 and not 10: the row labels are engraved to the left of the grid and at
	// three-digit speeds are a good 17 mm wide. From 10 on, the board therefore
	// started off the bed, and then the wizard opens with a warning about its own
	// default values.
	origin_x_mm: '20',
	origin_y_mm: '20',
	// Gap T9: from the corner or from the centre. You put a test board on an
	// offcut, and then you know where the *centre* of that piece is.
	anchor: 'corner' as 'corner' | 'center',
	// Gap T10: LightBurn has Enable Text and Enable Border. Text is on — the board
	// is a piece of evidence — and the border is there for anybody who wants to
	// align the photo more easily.
	text: true,
	border: false,
	// The board's own name burned on the plank, and the tile cut loose from the sheet.
	// Both off, the same way the library's columns default (`code_enabled INTEGER NOT
	// NULL DEFAULT 0`, library.py:183) — a board that has always been a rectangle of
	// squares must not start costing burn time because the form learned two new tricks.
	code: false,
	code_size_mm: '18',
	cutout: false,
	label_speed_mm_s: '80',
	label_power_percent: '30'
};

export type GridForm = typeof NEW_GRID;

/** A setting somebody types in by hand. */
export type PresetDraft = {
	material_id: number | null;
	operation: string;
	thickness_mm: string;
	speed_mm_s: string;
	power_percent: string;
	passes: string;
	/** Only for engraving an area; empty is not known. */
	interval_mm: string;
	/** What the form does not show, off the setting it started from. */
	kept: { air_assist?: boolean; focus_offset_mm?: number };
};

export class WindowForms {
	grid = $state<GridForm>({ ...NEW_GRID });
	/** The material the last settings were fetched for; `undefined` is not yet. */
	gridLoadedFor = $state<number | null | undefined>(undefined);
	/** What the sheet, or the material one came from, last filled in. */
	gridFrom: { material?: number; thickness?: number } = {};
	/** Where the grid was put by the app. Another place in the form was typed there. */
	gridPlace = $state({ x: NEW_GRID.origin_x_mm, y: NEW_GRID.origin_y_mm });
	/** It has been drawn: the next time the window opens is about another grid. */
	gridUsed = false;

	preset = $state<PresetDraft | null>(null);
	/** How the form started; as long as nothing was changed it starts afresh. */
	#start = '';

	/** When the window opens. */
	openGrid() {
		if (!this.gridUsed) return;
		this.gridUsed = false;
		this.newGrid();
	}

	newGrid() {
		this.grid = { ...NEW_GRID };
		this.gridLoadedFor = undefined;
		this.gridFrom = {};
		this.gridPlace = { x: NEW_GRID.origin_x_mm, y: NEW_GRID.origin_y_mm };
	}

	/** The form for a new setting: the one left halfway, or a fresh one. */
	openPreset(start: PresetDraft) {
		if (this.preset && JSON.stringify(this.preset) !== this.#start) return;
		this.preset = { ...start };
		this.#start = JSON.stringify(start);
	}
}

export const windowForms = new WindowForms();
