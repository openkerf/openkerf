<script lang="ts">
	import { sheetLabel } from '$lib/sheet-name';
	import Icon from './Icon.svelte';
	import { again, i18n, t } from '$lib/i18n/index.svelte';
	import type { SheetStore } from '$lib/sheets.svelte';
	import type { LibraryStore } from '$lib/library.svelte';

	let {
		sheets,
		library,
		canEdit = false,
		settingsOpen = false,
		onSwitched,
		onSettings
	}: {
		sheets: SheetStore;
		library: LibraryStore;
		canEdit?: boolean;
		/** The page with the settings of the sheet is open in the panel. */
		settingsOpen?: boolean;
		onSwitched?: () => void;
		/** The sheet you are already on was pressed: open its settings, or close them. */
		onSettings?: () => void;
	} = $props();

	/**
	 * Adding a sheet leaves you on the current sheet — today.
	 *
	 * That is why there was no `onSwitched` here. But that is an assumption about the
	 * API, not something this component sees: if `/api/sheets` ever does activate the
	 * new sheet, the canvas shows the contents of the *previous* sheet while the tab
	 * points at the new one — a screen that agrees with itself and not with the
	 * engine. So we simply check whether the active sheet has changed.
	 */
	async function voegToe() {
		const was = sheets.active?.id ?? null;
		if (await sheets.add()) {
			if ((sheets.active?.id ?? null) !== was) onSwitched?.();
		}
	}

	/** Never off while something is being saved: leaving a field saves it, and then the press
	 *  that left it was lost. The second press of a double-click does not count. */
	async function go(id: string) {
		if (sheets.active?.id === id) {
			if (canEdit) onSettings?.();
			return;
		}
		if (await sheets.activate(id)) onSwitched?.();
	}

	function materialName(id: number | null) {
		return library.materials.find((m) => m.id === id)?.name ?? null;
	}
</script>

<div class="sheets">
	<!-- One row of sheets, like a slicer's plates. Every sheet is a document of its
	     own: what you see is exactly what gets burned. -->
	{#each sheets.sheets as sheet (sheet.id)}
		<button
			class="chip sheet"
			aria-pressed={sheet.active}
			aria-expanded={sheet.active && canEdit ? settingsOpen : undefined}
			title="{sheetLabel(sheet.name)}, {i18n.number(sheet.width_mm)} × {i18n.number(sheet.height_mm)} mm{materialName(
				sheet.material_id
			)
				? ` · ${materialName(sheet.material_id)}`
				: ''}{sheet.active && canEdit ? `\n${t('sheets.settings.open')}` : ''}"
			onclick={(e) => e.detail < 2 && go(sheet.id)}
		>
			<span class="name">{sheetLabel(sheet.name)}</span>
			<span class="size mono">{i18n.number(sheet.width_mm)}×{i18n.number(sheet.height_mm)}</span>
		</button>
	{/each}

	{#if canEdit}
		<button
			class="chip sheet add"
			disabled={sheets.busy}
			title={t('sheets.addSheet')}
			aria-label={t('sheets.addSheet')}
			onclick={voegToe}
		><Icon name="plus" /></button>
	{/if}

	<!-- With the settings open it stands there, beside the field it is about. -->
	{#if sheets.error && !settingsOpen}
		<span class="refusal">{again(sheets.error)}</span>
	{/if}
</div>

<style>
	.sheets {
		flex: none;
		display: flex;
		align-items: center;
		gap: var(--space-1);
		padding: var(--space-1) var(--space-3);
		background: var(--surface-1);
		box-shadow: inset 0 -1px 0 var(--line);
		overflow-x: auto;
	}
	/* A sheet is the shared chip: pressed is the current sheet, in the accent tint and
	   its edge, never the accent as text (accent on its tint only reaches 4.24:1 and
	   these are small letters). The weight is the third sign beside tint and
	   aria-pressed. */
	.sheet {
		flex: none;
		gap: var(--space-2);
	}
	.sheet[aria-pressed='true'] {
		font-weight: 600;
	}
	/* No opacity on text: that lowers the contrast unpredictably. The size is
	   secondary, but it has to stay readable. */
	/* Its own weight: Plex Mono has no 600, so the browser made one, half a pixel higher
	   and smeared, and the size hung below the name. */
	.sheet .size { color: var(--text-2); font-weight: 400; }
	/* On a desk only the sheet you are on has an edge; the others are quiet words, like the
	   tabs of the panel beside them, and show their edge of grey under the pointer. A tablet
	   has no pointer to show it, so there they keep the hairline of a chip. */
	@media (min-width: 1200px) and (pointer: fine) {
		.sheet:not([aria-pressed='true']) { border-color: transparent; }
		.sheet:not([aria-pressed='true'], :hover) .name { color: var(--text-2); }
	}
	/* Reachable with a finger, gloved as well. */
	.sheet.add { min-width: max(32px, var(--target-min)); justify-content: center; }
	.refusal { margin: 0; }
</style>
