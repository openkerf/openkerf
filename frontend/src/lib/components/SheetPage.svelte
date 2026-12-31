<script lang="ts">
	/**
	 * The settings of the sheet you are on: its name, its size, how it is divided when it is
	 * larger than the bed, and taking it away. Everything here works at once.
	 *
	 * It was a strip above the bed, and then the bed went from 48% to 28% to make room for it.
	 */
	import { tick } from 'svelte';
	import { sheetLabel } from '$lib/sheet-name';
	import { again, i18n, t } from '$lib/i18n/index.svelte';
	import type { LibraryStore } from '$lib/library.svelte';
	import type { Sheet, SheetStore } from '$lib/sheets.svelte';
	import Icon from './Icon.svelte';
	import NumberField from './NumberField.svelte';
	import PanelPage from './PanelPage.svelte';
	import Why from './Why.svelte';

	let {
		sheets,
		library,
		sheet,
		elements = 0,
		canEdit = true,
		onBack,
		onMaterial,
		onRemoved
	}: {
		sheets: SheetStore;
		library: LibraryStore;
		sheet: Sheet;
		/** How much is on this sheet, the one on screen. Serves as a fallback here: at the
		 *  moment of deleting, `countOnServer()` asks the server, because this value lags
		 *  briefly after a sheet switch. */
		elements?: number;
		canEdit?: boolean;
		onBack: () => void;
		/** The page of the material, the one the chip in the top bar opens (decision B1). */
		onMaterial: () => void;
		onRemoved: () => void;
	} = $props();

	/** What a field shows: what was typed, until the sheet has another value. */
	class Field {
		#read: () => string;
		saved = $derived.by(() => this.#read());
		value = $derived(this.saved);
		constructor(read: () => string) {
			this.#read = read;
		}
		back() {
			this.value = this.saved;
		}
	}
	const name = new Field(() => sheetLabel(sheet.name));
	const width = new Field(() => String(sheet.width_mm));
	const height = new Field(() => String(sheet.height_mm));
	const margin = new Field(() => String(sheet.tiling?.margin_mm ?? 10));
	const overlap = new Field(() => String(sheet.tiling?.overlap_mm ?? 25));
	const marker = new Field(() => String(sheet.tiling?.marker_size_mm ?? 8));

	let why = $derived(canEdit ? undefined : t('reason.needsToken'));

	/** Under which part a refusal stands. */
	let part = $state<'size' | 'tiling' | 'removing'>('size');

	/** A value that is refused does not stay on screen as if it were the sheet's. */
	async function save(field: Field, where: typeof part, fields: Record<string, unknown>) {
		part = where;
		const typed = field.value;
		const done = await sheets.update(sheet.id, fields);
		if (field.value === typed && (!done || field.saved !== typed)) field.back();
	}

	let material = $derived(library.materials.find((m) => m.id === sheet.material_id)?.name ?? null);

	/**
	 * Confirmation before throwing work away.
	 *
	 * Deleting a sheet took the design on it along without a single question —
	 * exactly the kind of loss you only find out about once it has happened. On an
	 * empty sheet it stays one click: there is nothing to lose then, and asking a
	 * question about nothing only teaches you to click them away.
	 */
	let asking = $state<string | null>(null);
	$effect(() => {
		// Another sheet and the question is off the table.
		void sheet.id;
		asking = null;
	});

	/** How much goes away, recorded at the moment of asking. */
	let toRemove = $state(0);
	let what = $derived(t('sheets.elements', { n: toRemove }));

	/**
	 * Counting at the source, not in the shop window.
	 *
	 * `elements` comes from the design on screen and lags a few hundred ms behind a
	 * sheet switch. That is exactly long enough to mistake a sheet *with* work for an
	 * empty one and throw it away without asking — the failure this repair has to
	 * prevent. If the server drops out, the prop is the best there is.
	 */
	async function countOnServer() {
		try {
			const response = await fetch('/api/design');
			if (!response.ok) return elements;
			const data = await response.json();
			return Array.isArray(data.elements) ? data.elements.length : elements;
		} catch {
			return elements;
		}
	}

	async function askOrGo(id: string) {
		// The count is of the sheet that is on: one on its way to another sheet would be taken
		// for that one, and go without a question if the other is empty.
		await sheets.settled();
		if (sheet.id !== id) return;
		const count = await countOnServer();
		if (sheet.id !== id || sheets.busy) return;
		if (count === 0) {
			await remove(id);
			return;
		}
		toRemove = count;
		asking = id;
		// In sight and with the focus, on the way out: on a tablet it came up under the edge,
		// and the focus went to the first field and took the page with it.
		await tick();
		question?.querySelector<HTMLElement>('button')?.focus();
		question?.scrollIntoView({ block: 'nearest' });
	}

	let question = $state<HTMLElement | null>(null);
	let drop = $state<HTMLElement | null>(null);

	async function keep() {
		asking = null;
		await tick();
		drop?.focus();
	}

	async function remove(id: string) {
		part = 'removing';
		if (await sheets.remove(id)) onRemoved();
	}
</script>

{#snippet refusal(where: typeof part)}
	{#if sheets.error && part === where}<p class="refusal wide" role="alert">{again(sheets.error)}</p>{/if}
{/snippet}

<PanelPage title={t('sheets.settings')} {onBack} focusKey={sheet.id}>
	<div class="fields">
		<label class="field-label wide">
			<span>{t('panel.name')}</span>
			<input
				type="text"
				bind:value={name.value}
				disabled={!canEdit}
				title={why}
				onchange={() => save(name, 'size', { name: name.value })}
			/>
		</label>
		<NumberField
			label={t('gen.width')}
			unit="mm"
			step={10}
			min={5}
			bind:value={width.value}
			disabled={!canEdit}
			{why}
			onchange={(v) => save(width, 'size', { width_mm: Number(v) })}
		/>
		<NumberField
			label={t('gen.height')}
			unit="mm"
			step={10}
			min={5}
			bind:value={height.value}
			disabled={!canEdit}
			{why}
			onchange={(v) => save(height, 'size', { height_mm: Number(v) })}
		/>
		{@render refusal('size')}
		<!-- Material is not filled in a second time here: two places to choose the same thing
		     only raise the question which is the real one. -->
		<div class="field-label wide">
			<span id="sheet-material">{t('library.material')}</span>
			<button class="btn material" aria-describedby="sheet-material" disabled={!canEdit} title={why} onclick={onMaterial}>
				<span
					>{material ?? t('topbar.material.choose')}{sheet.thickness_mm === null
						? ''
						: ` · ${i18n.number(sheet.thickness_mm)} mm`}</span
				>
				<Icon name="chevron-right" />
			</button>
		</div>
	</div>

	<!--
		What a plate larger than the bed costs in room.

		The engine layer has validated these three since tiling existed, and refuses
		with sentences like "Make the overlap at least 12 mm" — an instruction for
		something no screen offered. They belong here, on the page of the size they are about.
	-->
	<h3 class="label-section">{t('sheets.tiling.head')}</h3>
	<Why>{t('sheets.tiling.why')}</Why>
	<div class="fields">
		<NumberField
			label={t('sheets.tiling.margin')}
			bind:value={margin.value}
			disabled={!canEdit}
			{why}
			step={1}
			min={0}
			max={100}
			onchange={(v) => save(margin, 'tiling', { tiling: { margin_mm: Number(v) } })}
		/>
		<NumberField
			label={t('sheets.tiling.overlap')}
			bind:value={overlap.value}
			disabled={!canEdit}
			{why}
			step={1}
			min={0}
			onchange={(v) => save(overlap, 'tiling', { tiling: { overlap_mm: Number(v) } })}
		/>
		<NumberField
			label={t('sheets.tiling.marker')}
			bind:value={marker.value}
			disabled={!canEdit}
			{why}
			step={1}
			min={1}
			onchange={(v) => save(marker, 'tiling', { tiling: { marker_size_mm: Number(v) } })}
		/>
		{@render refusal('tiling')}
	</div>

	{#if asking === sheet.id}
		<!-- The question stands where the button stood, with the count in it: "7
		     elements" is the difference between a formality and a warning. -->
		<div
			class="confirm"
			role="alertdialog"
			tabindex="-1"
			aria-label={t('sheets.removeSheet')}
			bind:this={question}
			onkeydown={(e) => {
				if (e.key !== 'Escape' || e.isComposing) return;
				// The question goes, and the page stays.
				e.stopPropagation();
				void keep();
			}}
		>
			<p>{t('sheets.removeAsk', { sheet: sheetLabel(sheet.name), what })}</p>
			<div class="ask-actions">
				<button class="btn mini" onclick={keep}>{t('common.cancel')}</button>
				<button
					class="btn mini danger"
					disabled={sheets.busy}
					title={sheets.busy ? t('reason.busy') : undefined}
					onclick={() => remove(sheet.id)}
				>
					{sheets.busy ? t('common.busy') : t('sheets.removeConfirm', { what })}
				</button>
			</div>
		</div>
	{:else}
		<button
			class="btn mini danger drop"
			bind:this={drop}
			disabled={!canEdit || sheets.sheets.length < 2}
			title={why ?? (sheets.sheets.length < 2 ? t('sheets.needsOne') : undefined)}
			onclick={() => askOrGo(sheet.id)}>{t('sheets.removeSheet')}</button
		>
	{/if}
	{@render refusal('removing')}
</PanelPage>

<style>
	.fields {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: var(--space-3) var(--space-2);
	}
	.wide {
		grid-column: 1 / -1;
	}
	.material {
		justify-content: space-between;
		font-size: var(--text-sm);
		color: var(--text-1);
	}
	.material > span {
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.refusal { margin: 0; }
	h3 {
		margin: var(--space-6) 0 var(--space-1);
	}
	h3 ~ .fields {
		margin-top: var(--space-2);
	}
	.drop,
	.confirm {
		margin-top: var(--space-6);
	}
	/* Tinted as the danger it asks about, not striped. */
	.confirm {
		padding: var(--space-3);
		border: 1px solid var(--danger-edge);
		border-radius: var(--radius-field);
		background: var(--danger-tint);
	}
	.confirm p {
		margin: 0 0 var(--space-3);
		font-size: var(--text-xs);
	}
</style>
