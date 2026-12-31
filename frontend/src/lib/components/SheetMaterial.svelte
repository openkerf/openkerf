<script lang="ts">
	/**
	 * What is in the laser: the material and the thickness of this sheet, and what the library
	 * knows for them.
	 *
	 * Decision B1: material and thickness hang off the sheet, not off a filter in a dialog
	 * you close again. Everything downstream reads it here: a new layer starts with its
	 * settings, the library filters on it, the test grid starts with it, and the pre-flight can
	 * test a setting against it.
	 *
	 * Staying empty is allowed. Anybody putting an offcut of unknown origin in the machine
	 * should not have to invent a name and a number first in order to work.
	 */
	import { sheetLabel } from '$lib/sheet-name';
	import { again, i18n, t } from '$lib/i18n/index.svelte';
	import { typed } from '$lib/i18n/core';
	import { tick } from 'svelte';
	import NumberField from './NumberField.svelte';
	import MaterialSwatch from './MaterialSwatch.svelte';
	import MaterialTiles from './MaterialTiles.svelte';
	import { chooseMaterial, materialChoices, powerGap, type MaterialChoice } from '$lib/materials';
	import { LASER_KINDS, laserKindLabel, type LaserKind } from '$lib/machines.svelte';
	import { kindKey, knownSetting, settingFor } from '$lib/layers';
	import type { DesignOperation } from '$lib/design.svelte';
	import type { LibraryStore } from '$lib/library.svelte';
	import type { Sheet, SheetStore } from '$lib/sheets.svelte';

	let {
		sheets,
		library,
		sheet,
		layers = [],
		canEdit = false,
		onUse,
		onTestGrid
	}: {
		sheets: SheetStore;
		library: LibraryStore;
		sheet: Sheet;
		/** The layers you draw in. */
		layers?: DesignOperation[];
		canEdit?: boolean;
		/** The settings of this material on all layers. */
		onUse?: () => Promise<unknown>;
		onTestGrid?: () => void;
	} = $props();

	let fresh = $state('');
	let adding = $state(false);
	let nameField = $state<HTMLInputElement | null>(null);
	let change = $state<HTMLButtonElement | null>(null);
	let wrap = $state<HTMLElement | null>(null);

	let busy = $derived(sheets.busy || library.busy);
	let machine = $derived(library.activeMachine?.id ?? null);
	let material = $derived(library.materials.find((m) => m.id === sheet.material_id) ?? null);
	/** The tiles are open: nothing chosen yet, or *Change* was pressed. */
	let changing = $state(false);
	let choosing = $derived(material === null || changing);

	let choices = $derived(
		materialChoices(library.materials, library.presets, machine, library.common.materials)
	);
	/** With more than fit on a screen: a field to search in. */
	const MANY = 12;
	let query = $state('');
	let found = $derived.by(() => {
		const wanted = query.trim().toLowerCase();
		if (!wanted || choices.length <= MANY) return choices;
		// On the other names as well: "birch" finds the Dutch "Berkentriplex".
		return choices.filter((choice) => {
			const one = library.common.materials.find((c) =>
				choice.id === null ? c.name === choice.fetch : c.material_id === choice.id
			);
			return [choice.name, one?.name ?? '', ...(one?.synonyms ?? [])].some((name) => name.toLowerCase().includes(wanted));
		});
	});
	let mine = $derived(found.filter((c) => c.id !== null));
	let common = $derived(found.filter((c) => c.id === null));

	/** Where the focus was goes away with the tiles; it goes to what came in their place. */
	async function closeTiles() {
		changing = false;
		query = '';
		await tick();
		change?.focus();
	}
	async function openTiles() {
		changing = true;
		await tick();
		wrap?.querySelector<HTMLElement>('.tile')?.focus();
	}
	async function pick(choice: MaterialChoice) {
		if (await chooseMaterial(choice, sheet, sheets, library)) await closeTiles();
	}
	async function takeBack() {
		const taken = library.taken;
		if (!taken) return;
		// First off the sheet: the material goes with its settings when nothing else uses it.
		await sheets.update(sheet.id, { material_id: taken.before });
		if (await library.removeImport(taken.batch)) library.taken = null;
	}

	/** What the laser is: without its kind and its power no common material can be matched. */
	let laserKind = $derived<LaserKind | ''>(
		library.activeMachine?.laser_type && library.activeMachine.laser_type !== 'unknown'
			? (library.activeMachine.laser_type as LaserKind)
			: ''
	);
	let watt = $state('');
	let laserReady = $derived(laserKind !== '' && Number(watt) > 0);
	async function describeLaser() {
		if (!library.activeMachine || !laserReady) return;
		await library.updateMachineProfile(library.activeMachine.id, {
			laser_type: laserKind,
			power_watt: Number(watt)
		});
		await tick();
		(wrap?.querySelector<HTMLElement>('.tile') ?? wrap?.querySelector<HTMLElement>('.add'))?.focus();
	}

	/** Not once another sheet lies on it as well: that one would lose its material in silence. */
	let takenBack = $derived(
		material !== null &&
			library.taken?.sheet === sheet.id &&
			!sheets.sheets.some((one) => one.id !== sheet.id && one.material_id === material.id)
	);

	/** To the name, and afterwards back to the button. */
	async function add(on: boolean) {
		adding = on;
		if (!on) fresh = '';
		await tick();
		(on ? nameField : wrap?.querySelector<HTMLElement>('.add'))?.focus();
	}
	async function makeMaterial() {
		if (!fresh.trim()) return;
		const created = await library.addMaterial(fresh.trim());
		if (created) {
			await sheets.update(sheet.id, { material_id: created.id });
			adding = false;
			fresh = '';
			await closeTiles();
		}
	}

	// The thicknesses that lie on every saw table. One tap instead of typing a number —
	// on a tablet beside the machine that saves a keyboard.
	const GANGBAAR = [1, 2, 3, 4, 5, 6, 8, 10];
	let thickness = $derived(sheet.thickness_mm);
	/** The thicknesses of this material that have settings. */
	let withSettings = $derived(
		material ? (choices.find((c) => c.id === material.id)?.thicknesses ?? []) : []
	);
	let chips = $derived([...new Set([...GANGBAAR, ...withSettings])].sort((a, b) => a - b));
	/** The thickness in the field: only one that has no button of its own. */
	let shownOther = $derived(
		thickness !== null && !chips.includes(thickness) ? String(thickness) : ''
	);
	let other = $derived(shownOther);
	function pickThickness(mm: number | null) {
		sheets.update(sheet.id, { thickness_mm: mm });
	}

	/** Per kind of layer what the library has for this sheet. */
	let known = $derived(
		(['op cut', 'op engrave', 'op raster'] as const).map((type) => ({
			type,
			setting: settingFor(type, sheet, machine, library.presets)
		}))
	);
	let any = $derived(known.some((row) => row.setting));
	let starting = $derived(known.filter((row) => row.setting?.kind === 'starting'));
	/** The laser the starting values are for, when it is another one than this. */
	let theirs = $derived(
		starting.map((row) => row.setting?.preset.origin_power_watt).find((watt) => watt) ?? null
	);
	let ours = $derived(library.activeMachine?.power_watt ?? null);
	let gap = $derived(powerGap(theirs, ours));

	let states = $derived(layers.map((layer) => knownSetting(layer, sheet, machine, library.presets)));
	let toChange = $derived(states.filter((state) => state && !state.inUse).length);
	let inUse = $derived(toChange === 0 && states.some((state) => state?.inUse));
</script>

<div class="wrap" bind:this={wrap}>
	<p class="help">
		{t('sheetMat.applies', {
			sheet: sheetLabel(sheet.name),
			size: `${i18n.number(sheet.width_mm)} × ${i18n.number(sheet.height_mm)} mm`
		})}
	</p>

	{#if !choosing && material}
		<div class="now">
			<MaterialSwatch name={material.name} />
			<span class="name">{material.name}</span>
			<button class="link" data-focus bind:this={change} title={t('panel.material.changeTitle')} onclick={openTiles}
				>{t('panel.material.change')}</button
			>
		</div>
	{:else}
		{#if choices.length > MANY}
			<input
				class="find"
				type="search"
				bind:value={query}
				placeholder={t('sheetMat.find')}
				aria-label={t('sheetMat.find')}
			/>
		{/if}
		{#if mine.length}
			<section>
				<h3 class="label-section">{t('sheetMat.mine')}</h3>
				<MaterialTiles label={t('sheetMat.mine')} choices={mine} chosen={sheet.material_id} {busy} onPick={pick} />
			</section>
		{/if}
		{#if common.length}
			<section>
				<h3 class="label-section">{t('sheetMat.common')}</h3>
				<p class="help">{t('sheetMat.common.note')}</p>
				<MaterialTiles label={t('sheetMat.common')} choices={common} {busy} onPick={pick} />
			</section>
		{:else if !library.common.known && canEdit && library.activeMachine}
			<!-- Asked here: whoever chooses a material would otherwise have to find the machine
			     profile, three windows away. -->
			<section class="laser">
				<h3 class="label-section">{t('sheetMat.common')}</h3>
				<p class="help">{t('sheetMat.askLaser')}</p>
				<label class="field-label">
					<span>{t('setup.laser.kind')}</span>
					<select bind:value={laserKind}>
						<option value="">{t('laser.kind.unknown')}</option>
						{#each LASER_KINDS as one (one)}
							<option value={one}>{laserKindLabel(one)}</option>
						{/each}
					</select>
				</label>
				<NumberField label={t('setup.laser.watt')} unit="W" bind:value={watt} step={10} min={1} max={1000} />
				<button
					class="btn"
					disabled={busy || !laserReady}
					title={busy ? t('reason.busy') : laserReady ? undefined : t('sheetMat.askLaser.both')}
					onclick={describeLaser}>{t('sheetMat.askLaser.save')}</button
				>
			</section>
		{/if}
		{#if library.common.known && !library.common.materials.length}
			<p class="help">{t('sheetMat.noCommon')}</p>
		{/if}
		{#if query.trim() && !found.length}
			<p class="help">{t('sheetMat.noMatch')}</p>
		{/if}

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
			<div class="links">
				<button class="link add" onclick={() => add(true)}>{t('sheetMat.notListed')}</button>
				{#if material}
					<button
						class="link"
						disabled={busy}
						title={busy ? t('reason.busy') : undefined}
						onclick={async () => {
							await sheets.update(sheet.id, { material_id: null });
							changing = false;
						}}>{t('sheetMat.none')}</button
					>
				{/if}
			</div>
		{/if}
	{/if}

	{#if takenBack && library.taken && !choosing}
		<p class="took" role="status">
			<span>{t('sheetMat.took', { n: library.taken.added })}</span>
			<button class="link" disabled={busy} title={busy ? t('reason.busy') : undefined} onclick={takeBack}
				>{t('starter.undo')}</button
			>
		</p>
	{/if}

	<div class="field-label">
		<!-- The unit in the label, not behind the input: otherwise there is a row of
		     bare numbers whose measure only becomes clear on the right. -->
		<span>{t('sheetMat.thickness')}</span>
		<div class="thicknesses">
			{#each chips as mm (mm)}
				<button
					class="chip"
					class:known={withSettings.includes(mm)}
					aria-pressed={thickness === mm}
					disabled={busy}
					title={busy
						? t('reason.busy')
						: withSettings.includes(mm)
							? t('sheetMat.hasSettings', { thickness: i18n.number(mm) })
							: undefined}
					onclick={() => pickThickness(thickness === mm ? null : mm)}>{i18n.number(mm)}</button
				>
			{/each}
		</div>
		{#if withSettings.length}
			<span class="help key"><i aria-hidden="true"></i>{t('sheetMat.dot')}</span>
		{/if}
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

	{#if sheets.error || library.error}
		<p class="refusal" role="alert">{again(sheets.error ?? library.error)}</p>
	{/if}

	{#if material === null}
		<p class="help">{t('sheetMat.noMaterial')}</p>
	{:else if thickness === null}
		<p class="help">{t('sheetMat.pickThickness')}</p>
	{:else}
		<section class="settings">
			<h3 class="label-section">{t('sheetMat.settings')}</h3>
			{#if any}
				<dl>
					{#each known as { type, setting } (type)}
						<div data-kind={setting?.kind ?? 'none'}>
							<dt>{t(kindKey(type))}</dt>
							{#if setting}
								<dd>
									<span class="mono"
										>{t('starter.row.values', {
											speed: i18n.plain(setting.preset.speed_mm_s),
											power: i18n.plain(setting.preset.power_percent)
										})}{#if setting.preset.passes > 1}{' '}· {t('sheetMat.passes', {
												n: setting.preset.passes
											})}{/if}</span
									>
									<span class="badge" class:verified={setting.kind === 'tested'}
										>{setting.kind === 'tested'
											? t('preset.source.measured')
											: setting.kind === 'own'
												? t('sheetMat.own')
												: t('preset.source.unmeasured')}</span
									>
								</dd>
							{:else}
								<dd class="help">{t('sheetMat.kindNone')}</dd>
							{/if}
						</div>
					{/each}
				</dl>
				{#if starting.length}
					<p class="notice warn">
						{gap === 'stronger'
							? t('sheetMat.stronger', { theirs: i18n.number(theirs!), mine: i18n.number(ours!) })
							: gap === 'weaker'
								? t('sheetMat.weaker', { theirs: i18n.number(theirs!), mine: i18n.number(ours!) })
								: starting.length < known.filter((row) => row.setting).length
									? t('sheetMat.untested.some', {
											kinds: i18n.list(starting.map((row) => t(kindKey(row.type))))
										})
									: t('sheetMat.untested')}
					</p>
				{/if}
				{#if canEdit && toChange && onUse}
					<button class="btn primary use" onclick={onUse}>{t('sheetMat.use', { n: toChange })}</button>
				{:else}
					<p class="help">{inUse ? t('sheetMat.inUse') : t('sheetMat.newLayers')}</p>
				{/if}
			{:else}
				<p class="help">{t('sheetMat.noPresets')}</p>
			{/if}
			{#if canEdit && onTestGrid}
				<button class="link grid" onclick={onTestGrid}>{t('library.makeGrid')}</button>
			{/if}
		</section>
	{/if}
</div>

<style>
	.wrap, section {
		display: grid;
		gap: var(--space-3);
	}
	section { gap: var(--space-2); }
	section > .help, h3 { margin: 0; }
	.now { display: flex; align-items: center; gap: var(--space-2); }
	.now .name { flex: 1; min-width: 0; overflow-wrap: anywhere; font-weight: 500; }
	.links { display: flex; flex-wrap: wrap; gap: var(--space-2) var(--space-4); }
	.links .link { font-size: var(--text-xs); }
	.took {
		display: flex;
		flex-wrap: wrap;
		justify-content: space-between;
		gap: var(--space-2);
		margin: 0;
		font-size: var(--text-xs);
	}
	.fresh {
		display: flex;
		flex-wrap: wrap;
		justify-content: flex-end;
		gap: var(--space-2);
	}
	/* A row of its own: beside the two buttons it pushed them out of the panel. */
	.fresh input { flex: 1 1 100%; min-width: 0; }
	.find { width: 100%; }
	.thicknesses {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: var(--space-1h);
	}
	/* The shared chip; the thickness is a value, so its figures are mono. Pressed is
	   tint *and* edge *and* aria-pressed (tokens.css), never colour alone. */
	.thicknesses .chip {
		position: relative;
		min-width: 40px;
		justify-content: center;
		font-family: var(--font-mono);
		font-variant-numeric: tabular-nums;
	}
	.thicknesses .chip[aria-pressed='true'] { font-weight: 500; }
	/* A dot: there are settings for this thickness. The key stands under the row. */
	.chip.known::after, .key i {
		content: '';
		width: 5px;
		height: 5px;
		border-radius: 50%;
		background: var(--accent);
	}
	.chip.known::after { position: absolute; top: 4px; right: 4px; }
	.key { display: flex; align-items: center; gap: var(--space-1h); }
	dl { display: grid; margin: 0; }
	dl > div { display: grid; gap: 2px; padding: var(--space-2) 0; border-top: 1px solid var(--line); }
	dl > div:first-child { border-top: 0; padding-top: 0; }
	dt { font-weight: 500; }
	dd {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-1) var(--space-2);
		margin: 0;
	}
	.notice, .refusal { margin: 0; }
	.use, .grid, .laser .btn { justify-self: start; }
</style>
