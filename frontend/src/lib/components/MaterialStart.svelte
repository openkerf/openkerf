<script lang="ts">
	/**
	 * The first question on an empty bed: what is in the laser?
	 *
	 * First, because the layers get their speed and power from the answer. Drawing or adding a
	 * design works without one.
	 */
	import MaterialSwatch from './MaterialSwatch.svelte';
	import MaterialTiles from './MaterialTiles.svelte';
	import { i18n, t } from '$lib/i18n/index.svelte';
	import { chooseMaterial, materialChoices } from '$lib/materials';
	import type { LibraryStore } from '$lib/library.svelte';
	import type { Sheet, SheetStore } from '$lib/sheets.svelte';

	let {
		sheets,
		library,
		sheet,
		onOpen
	}: {
		sheets: SheetStore;
		library: LibraryStore;
		sheet: Sheet;
		/** The page with all of it. */
		onOpen: () => void;
	} = $props();

	const FEW = 4;
	let choices = $derived(
		materialChoices(
			library.materials,
			library.presets,
			library.activeMachine?.id ?? null,
			library.common.materials
		)
	);
	let material = $derived(library.materials.find((m) => m.id === sheet.material_id) ?? null);
</script>

<div class="section start">
	<h2 class="label-section section-label">{t('sheetMaterial.title')}</h2>
	{#if material}
		<div class="now">
			<MaterialSwatch name={material.name} />
			<span class="name"
				>{material.name}{#if sheet.thickness_mm !== null}, {i18n.number(sheet.thickness_mm)} mm{/if}</span
			>
			<button class="link" onclick={onOpen}>{t('panel.material.change')}</button>
		</div>
	{:else}
		<p class="help">{t('sheetMat.why')}</p>
		{#if choices.length}
			<MaterialTiles
				label={t('sheetMaterial.title')}
				choices={choices.slice(0, FEW)}
				busy={sheets.busy || library.busy}
				onPick={async (choice) => {
					if (await chooseMaterial(choice, sheet, sheets, library)) onOpen();
				}}
			/>
		{/if}
		<button class="link all" onclick={onOpen}>{t('sheetMat.more')}</button>
	{/if}
</div>

<style>
	.start { display: grid; gap: var(--space-2); }
	.start .help { margin: 0; }
	.now { display: flex; align-items: center; gap: var(--space-2); }
	.now .name { flex: 1; min-width: 0; overflow-wrap: anywhere; font-weight: 500; }
	.all { justify-self: start; }
</style>
