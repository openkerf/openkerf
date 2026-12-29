<script lang="ts">
	/**
	 * What this sheet is burned into.
	 *
	 * Decision B1: material and thickness hang off the sheet, not off a filter in a dialog
	 * you close again. Everything downstream reads it here: the library filters on it, the
	 * test grid starts with it, and the pre-flight can test a setting against it.
	 *
	 * Staying empty is allowed. Anybody putting an offcut of unknown origin in the machine
	 * should not have to invent a name and a number first in order to work.
	 */
	import { sheetLabel } from '$lib/sheet-name';
	import { again, i18n, t } from '$lib/i18n/index.svelte';
	import { typed } from '$lib/i18n/core';
	import { tick } from 'svelte';
	import NumberField from './NumberField.svelte';
	import type { LibraryStore } from '$lib/library.svelte';
	import type { Sheet, SheetStore } from '$lib/sheets.svelte';

	let {
		sheets,
		library,
		sheet
	}: {
		sheets: SheetStore;
		library: LibraryStore;
		sheet: Sheet;
	} = $props();

	let fresh = $state('');
	let adding = $state(false);
	let nameField = $state<HTMLInputElement | null>(null);
	let list = $state<HTMLSelectElement | null>(null);

	/** To the name, and afterwards back to the list, where the new one is chosen. */
	async function add(on: boolean) {
		adding = on;
		if (!on) fresh = '';
		await tick();
		(on ? nameField : list)?.focus();
	}

	// The thicknesses that lie on every saw table. One tap instead of typing a number —
	// on a tablet beside the machine that saves a keyboard.
	const GANGBAAR = [1, 2, 3, 4, 5, 6, 8, 10];

	let thickness = $derived(sheet.thickness_mm);
	/** The thickness in the field: only one that has no button of its own. */
	let shownOther = $derived(
		thickness !== null && !GANGBAAR.includes(thickness) ? String(thickness) : ''
	);
	let other = $derived(shownOther);

	let settings = $derived(
		sheet.material_id === null
			? []
			: library.presets.filter(
					(p) =>
						p.material_id === sheet.material_id &&
						(thickness === null ||
							p.thickness_mm === null ||
							Math.abs(p.thickness_mm - thickness) < 0.51)
				)
	);

	function pickMaterial(value: string) {
		sheets.update(sheet.id, { material_id: value ? Number(value) : null });
	}

	function pickThickness(mm: number | null) {
		sheets.update(sheet.id, { thickness_mm: mm });
	}

	async function makeMaterial() {
		if (!fresh.trim()) return;
		const created = await library.addMaterial(fresh.trim());
		if (created) {
			await sheets.update(sheet.id, { material_id: created.id });
			await add(false);
		}
	}
</script>

<div class="wrap">
	<p class="help">
		{t('sheetMat.applies', {
			sheet: sheetLabel(sheet.name),
			size: `${i18n.number(sheet.width_mm)} × ${i18n.number(sheet.height_mm)} mm`
		})}
	</p>

	<label class="field-label">
		<span>{t('library.material')}</span>
		<select
			bind:this={list}
			value={sheet.material_id === null ? '' : String(sheet.material_id)}
			disabled={sheets.busy} title={sheets.busy ? t('reason.busy') : undefined}
			onchange={(e) => pickMaterial(e.currentTarget.value)}
		>
			<option value="">{t('sheetMat.notFilled')}</option>
			{#each library.materials as material (material.id)}
				<option value={String(material.id)}>{material.name}</option>
			{/each}
		</select>
	</label>

	{#if adding}
		<div class="fresh">
			<input
				type="text"
				bind:this={nameField}
				bind:value={fresh}
				placeholder={t('library.material.placeholder')}
				aria-label={t('sheetMat.notListed')}
				onkeydown={(e) => {
					if (e.isComposing) return;
					if (e.key === 'Enter') makeMaterial();
					// Out of the field and not out of the page.
					if (e.key === 'Escape') {
						e.stopPropagation();
						add(false);
					}
				}}
			/>
			<button class="btn" onclick={() => add(false)}>{t('common.cancel')}</button>
			<button
				class="btn"
				disabled={!fresh.trim() || library.busy}
				title={library.busy ? t('reason.busy') : t('reason.needsName')}
				onclick={makeMaterial}
			>
				{t('sheetMat.add')}
			</button>
		</div>
	{:else}
		<button class="link" onclick={() => add(true)}>{t('sheetMat.notListed')}</button>
	{/if}

	<div class="field-label">
		<!-- The unit in the label, not behind the input: otherwise there is a row of
		     bare numbers whose measure only becomes clear on the right. -->
		<span>{t('sheetMat.thickness')}</span>
		<div class="thicknesses">
			{#each GANGBAAR as mm (mm)}
				<button
					class="chip"
					aria-pressed={thickness === mm}
					disabled={sheets.busy} title={sheets.busy ? t('reason.busy') : undefined}
					onclick={() => pickThickness(thickness === mm ? null : mm)}
				>{mm}</button>
			{/each}
		</div>
	</div>
	<NumberField
		label={t('sheetMat.otherAria')}
		step={0.1}
		min={0.1}
		max={500}
		disabled={sheets.busy}
		why={t('reason.busy')}
		bind:value={other}
		onchange={(text) => {
			const mm = text.trim() ? typed(text) : null;
			// No thickness: the one of the sheet comes back in the field.
			if (text.trim() && (mm === null || mm <= 0)) other = shownOther;
			else pickThickness(mm);
		}}
	/>

	{#if sheets.error}
		<p class="refusal" role="alert">{again(sheets.error)}</p>
	{/if}

	<!-- What this yields, visible at once: the library filters on it later, so the
	     count says whether it is any use to you. -->
	<p class="help">
		{#if sheet.material_id === null}
			{t('sheetMat.noMaterial')}
		{:else if settings.length === 0}
			{t('sheetMat.noPresets')}
		{:else}
			{thickness === null
				? t('sheetMat.presets', { n: settings.length })
				: t('sheetMat.presetsAround', {
						n: settings.length,
						thickness: i18n.number(thickness)
					})}
		{/if}
	</p>
</div>

<style>
	.wrap {
		display: grid;
		gap: var(--space-3);
	}
	.fresh {
		display: flex;
		flex-wrap: wrap;
		justify-content: flex-end;
		gap: var(--space-2);
	}
	/* A row of its own: beside the two buttons it pushed them out of the panel. */
	.fresh input { flex: 1 1 100%; min-width: 0; }
	.wrap > .link {
		justify-self: start;
		font-size: var(--text-xs);
	}
	.thicknesses {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: var(--space-1h);
	}
	/* The shared chip; the thickness is a value, so its figures are mono. Pressed is
	   tint *and* edge *and* aria-pressed (tokens.css), never colour alone. */
	.thicknesses .chip {
		min-width: 40px;
		justify-content: center;
		font-family: var(--font-mono);
		font-variant-numeric: tabular-nums;
	}
	.thicknesses .chip[aria-pressed='true'] {
		font-weight: 600;
	}
	.refusal { margin: 0; }
</style>
