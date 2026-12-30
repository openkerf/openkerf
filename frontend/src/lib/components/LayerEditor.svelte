<script lang="ts">
	import { tick } from 'svelte';
	import { LAYER_COLORS, inkOn, layerNamed, readable, type DesignOperation } from '$lib/design.svelte';
	import { i18n, t } from '$lib/i18n/index.svelte';
	import {
		LAYER_NUMBERS,
		kindRefusal,
		layerKind,
		layerLabel,
		settingDpi,
		type KnownSetting,
		type LayerField,
		type LayerKind,
		type LayerNumber
	} from '$lib/layers';
	import Icon from './Icon.svelte';
	import NumberField from './NumberField.svelte';
	import Segmented from './Segmented.svelte';

	/**
	 * The edit area under the list: the settings of the chosen layer, in one place.
	 *
	 * It is not rebuilt when another layer is chosen, so a number being typed has to know
	 * for which layer it was typed. That is what `typed` is for: the panel keeps it with
	 * the layer it belongs to, and this only shows it and says when it is finished. Every
	 * field here goes that way; one that kept its own text showed the DPI of the layer
	 * before, and the next press on + counted on from it.
	 */
	let {
		op,
		number,
		colour,
		canAirAssist,
		canStepZ,
		selection,
		inside,
		known,
		shapes,
		typed,
		moreOpen = $bindable(false),
		onType,
		onCommit,
		onRevert,
		onKind,
		onPatch,
		onPutSelection,
		onUse,
		onMenu
	}: {
		op: DesignOperation;
		number: number;
		colour: string;
		canAirAssist: boolean;
		canStepZ: boolean;
		/** How many shapes are selected, and whether all of them are in this layer. */
		selection: number;
		inside: boolean;
		known: KnownSetting | null;
		/** The types of the shapes in this layer: not every kind can hold them all. */
		shapes: string[];
		/** What is being typed for this layer, or is on its way to the server. */
		typed: Partial<Record<LayerField, string>>;
		moreOpen?: boolean;
		onType: (field: LayerField, text: string) => void;
		onCommit: () => void;
		onRevert: () => void;
		onKind: (kind: LayerKind) => void;
		onPatch: (fields: Record<string, unknown>) => void;
		onPutSelection: () => void;
		onUse: () => void;
		onMenu: (button: HTMLElement) => void;
	} = $props();

	let coloursOpen = $state(false);
	let chip: HTMLButtonElement | undefined = $state();
	let swatches: HTMLElement | undefined = $state();

	let label = $derived(layerLabel(op));
	let kind = $derived(layerKind(op.type));
	let KINDS = $derived(
		(
			[
				{ value: 'cut', label: t('panel.kind.cut') },
				{ value: 'engrave', label: t('panel.kind.engraveShort'), title: t('panel.kind.engrave') },
				{ value: 'raster', label: t('panel.kind.rasterShort'), title: t('panel.kind.raster') },
				{ value: 'dots', label: t('panel.kind.dots') }
			] as { value: LayerKind; label: string; title?: string }[]
		).map((one) => {
			const why = one.value === kind ? undefined : kindRefusal(one.value, shapes);
			return { ...one, off: why && t(why) };
		})
	);

	let passes = $derived(op.passes || 1);
	let fields = $derived([
		{
			field: 'speed' as const,
			name: t('panel.value.speed'),
			said: t('panel.layer.speedAria', { label }),
			unit: 'mm/s'
		},
		{
			field: 'power' as const,
			name: t('panel.value.power'),
			said: t('panel.layer.powerAria', { label }),
			unit: '%'
		},
		{
			field: 'passes' as const,
			name: t('panel.value.passes'),
			said: t('panel.layer.passesAria', { label }),
			unit: '×'
		}
	]);
	/** What the field shows: what is being typed, and otherwise what this layer has. */
	function shown(field: LayerNumber): string {
		const value = LAYER_NUMBERS[field].now(op);
		return typed[field] ?? (value === null ? '' : i18n.plain(value));
	}

	function onKey(event: KeyboardEvent) {
		const input = event.target;
		if (!(input instanceof HTMLInputElement)) return;
		if (event.key === 'Enter') {
			event.preventDefault();
			onCommit();
		} else if (event.key === 'Escape' && Object.keys(typed).length) {
			// The number goes back; the selection on the bed is not what this Escape is for.
			event.preventDefault();
			event.stopPropagation();
			onRevert();
			tick().then(() => input.select());
		}
	}

	/** The colours open on the one this layer has, not on the first of the ten. */
	async function openColours() {
		coloursOpen = !coloursOpen;
		if (!coloursOpen) return;
		await tick();
		const now = swatches?.querySelector<HTMLElement>('[aria-pressed="true"]');
		(now ?? swatches?.querySelector<HTMLElement>('.swatch'))?.focus();
	}

	async function pick(swatch: string) {
		coloursOpen = false;
		onPatch({ color: swatch });
		await tick();
		chip?.focus();
	}

	let knownText = $derived.by(() => {
		if (!known) return '';
		const { speed_mm_s, power_percent, passes: times } = known.preset;
		const said = { speed: i18n.plain(speed_mm_s), power: i18n.plain(power_percent) };
		const numbers =
			// One pass goes without saying, until the layer makes more: then *Use* changes that.
			times > 1 || (op.passes || 1) > 1
				? t('panel.known.valuesPasses', { ...said, passes: String(times || 1) })
				: t('panel.known.values', said);
		// The line spacing it was burned with, in the unit of the field that it changes.
		const dpi = settingDpi(op.type, known.preset);
		const text = dpi === null ? numbers : t('panel.known.valuesDpi', { values: numbers, n: i18n.plain(dpi) });
		// When the line has to break it breaks before the numbers, never between them.
		const values = text.replaceAll(' ', '\u00a0');
		if (known.kind === 'tested') return t('panel.known.tested', { values });
		if (known.kind === 'own') return t('panel.known.own', { values });
		return t('panel.known.starting', { values });
	});

	// Opening *More settings* by hand brings what it holds into view: on a tablet the area
	// is full before the fold, and an arrow that turns over nothing looks broken.
	let pressed = false;
	async function unfolded(fold: HTMLDetailsElement) {
		if (!pressed) return;
		pressed = false;
		await tick();
		if (fold.open) fold.scrollIntoView({ block: 'nearest' });
	}

	let area = $derived(kind === 'raster');
	let hasMore = $derived(area || canAirAssist || canStepZ);
	let shownDpi = $derived(i18n.plain(LAYER_NUMBERS.dpi.now(op) ?? 0));
	/** What the closed fold has in it, in as few words as it takes. */
	let summary = $derived(
		[
			area && LAYER_NUMBERS.dpi.now(op) !== null ? t('panel.more.dpi', { n: shownDpi }) : '',
			canAirAssist && op.air_assist ? t('panel.tag.air') : '',
			canStepZ && op.z_step_mm ? t('panel.more.zStep', { step: i18n.plain(op.z_step_mm) }) : ''
		]
			.filter(Boolean)
			.join(' · ')
	);
</script>

<!-- A number with − and + that keeps no text of its own: it shows `typed`, like the three
     fields above, and a step is typing and finishing in one press. -->
{#snippet stepper(field: LayerNumber, name: string, unit: string | null, step: number, min: number, max: number)}
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div data-field={field} onkeydown={onKey} onfocusout={onCommit}>
		<NumberField
			label={name}
			{unit}
			{step}
			{min}
			{max}
			bind:value={() => shown(field), (text) => onType(field, text)}
			onchange={onCommit}
			stepsDisabled={(field === 'dpi' && LAYER_NUMBERS.dpi.now(op) === null && !typed.dpi) || undefined}
			why={t('panel.dpi.mixed')}
		/>
	</div>
{/snippet}

<div class="editor" role="group" aria-label={layerNamed(number, label)}>
	<div class="head">
		<button
			class="chipbutton"
			bind:this={chip}
			aria-expanded={coloursOpen}
			aria-label={t('panel.layer.chipAria', { label })}
			title={t('panel.layer.chipAria', { label })}
			onclick={openColours}
		><span class="layer-chip mono" style:background={colour} style:color={inkOn(colour)}>{number}</span></button>
		<!-- The name reads as a title and is a field: press it to rename the layer. -->
		<input
			class="label"
			type="text"
			data-field="label"
			aria-label={t('panel.name')}
			title={label}
			value={typed.label ?? label}
			oninput={(e) => onType('label', e.currentTarget.value)}
			onkeydown={onKey}
			onchange={onCommit}
			onblur={onCommit}
		/>
		<span class="count">{t('panel.layer.count', { n: op.element_ids.length })}</span>
		<button
			class="btn ghost icon more"
			aria-haspopup="menu"
			title={t('panel.layer.moreAria', { label })}
			aria-label={t('panel.layer.moreAria', { label })}
			onclick={(e) => onMenu(e.currentTarget)}><Icon name="more" /></button
		>
	</div>

	{#if coloursOpen}
		<!-- Ten fixed colours: a free picker makes tints nobody can tell apart on the bed. -->
		<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
		<div
			class="swatches"
			role="group"
			bind:this={swatches}
			aria-label={t('panel.colourAria', { label })}
			onkeydown={(e) => {
				if (e.key !== 'Escape') return;
				e.stopPropagation();
				coloursOpen = false;
				chip?.focus();
			}}
		>
			<!-- Shown the way the layer will look: the chip and the bed keep a pale colour
			     readable, and a swatch that shows it raw is not the colour you get. -->
			{#each LAYER_COLORS as swatch, index (swatch)}
				<button
					class="swatch"
					style:background={readable(swatch)}
					title={t('panel.swatch', { colour: index + 1 })}
					aria-label={t('panel.swatch', { colour: index + 1 })}
					aria-pressed={colour.toLowerCase() === readable(swatch).toLowerCase()}
					onclick={() => pick(swatch)}
				></button>
			{/each}
		</div>
	{/if}

	{#if selection}
		<button class="btn mini put" onclick={onPutSelection}>
			<Icon name={inside ? 'minus' : 'plus'} />
			{t(inside ? 'layerMenu.takeOut' : 'layerMenu.putIn')}
		</button>
	{/if}

	<div class="kinds">
		<Segmented
			label={t('panel.kindOf', { label })}
			options={KINDS}
			bind:value={() => kind, (value) => value !== kind && onKind(value)}
		/>
	</div>

	<div class="values">
		{#each fields as one (one.field)}
			<label class="field-label val">
				<span>{one.name}</span>
				<span class="well">
					<input
						type="text"
						inputmode={one.field === 'passes' ? 'numeric' : 'decimal'}
						data-field={one.field}
						aria-label={one.said}
						value={shown(one.field)}
						oninput={(e) => onType(one.field, e.currentTarget.value)}
						onkeydown={onKey}
						onchange={onCommit}
						onblur={onCommit}
					/><span class="suffix" aria-hidden="true">{one.unit}</span>
				</span>
			</label>
		{/each}
	</div>

	{#if known}
		<div class="known" data-kind={known.kind}>
			<span>{knownText}</span>
			{#if known.inUse}
				<span class="used" title={t('panel.known.inUse')}
					><Icon name="check" label={t('panel.known.inUse')} /></span
				>
			{:else}
				<button class="link" onclick={onUse}>{t('panel.known.use')}</button>
			{/if}
		</div>
	{/if}

	{#if hasMore}
		<details class="fold" bind:open={moreOpen} ontoggle={(e) => unfolded(e.currentTarget)}>
			<summary onclick={() => (pressed = true)}>{t('panel.more')}{#if summary}<span class="sum">{summary}</span>{/if}</summary>
			<div class="extra">
				{#if area}
					{@render stepper('dpi', 'DPI', null, 10, 10, 2000)}
					{#if LAYER_NUMBERS.dpi.now(op) === null}
						<p class="help wide">{t('panel.dpi.mixed')}</p>
					{/if}
					{@render stepper('overscan', t('panel.overscan'), 'mm', 0.5, 0, 50)}
					<label class="check wide">
						<input
							type="checkbox"
							checked={op.bidirectional}
							onchange={(e) => onPatch({ bidirectional: e.currentTarget.checked })}
						/>
						<span>{t('panel.bidirectional')}</span>
					</label>
				{/if}
				{#if canAirAssist}
					<!-- Only where the driver has a command that really switches the blower
					     (B11); a Ruida has none, and then this is not there. -->
					<label class="check wide">
						<input
							type="checkbox"
							checked={op.air_assist}
							onchange={(e) => onPatch({ air_assist: e.currentTarget.checked })}
						/>
						<span>{t('panel.airDuring')}</span>
					</label>
				{/if}
				{#if canStepZ}
					<!-- Only where the driver has a Z axis that it moves. -->
					<div class="zstep wide">
						{@render stepper('zstep', t('panel.zStep'), 'mm', 0.1, -20, 20)}
						<p class="help">
							{#if !op.z_step_mm}
								{t('panel.zStep.off')}
							{:else if passes < 2}
								{t('panel.zStep.onePass')}
							{:else}
								{t('panel.zStep.explain', {
									passes: op.passes,
									step: i18n.number(Math.abs(op.z_step_mm)),
									direction: t(op.z_step_mm > 0 ? 'panel.zStep.lower' : 'panel.zStep.higher')
								})}
							{/if}
						</p>
					</div>
				{/if}
			</div>
		</details>
	{/if}
</div>

<style>
	.editor {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		gap: var(--space-3);
	}
	.head {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		min-width: 0;
	}
	.chipbutton {
		flex: none;
		display: grid;
		place-items: center;
		width: max(26px, var(--target-min));
		height: max(26px, var(--target-min));
		border-radius: var(--radius-field);
		/* The number stands on the line of the numbers in the list, also when a finger's
		   44 px hangs around it. Only to the outside: on the other side is the name, and
		   that lay over nine of them. */
		margin-inline-start: calc((26px - max(26px, var(--target-min))) / 2);
	}
	.chipbutton:hover :global(.layer-chip) {
		box-shadow: 0 0 0 2px var(--surface-1), 0 0 0 3px var(--text-2);
	}
	/* A title until you point at it: the well is the app's own, put away at rest. */
	.head input {
		flex: 1;
		font-weight: 600;
		margin-inline-start: calc(var(--space-2) * -1);
		text-overflow: ellipsis;
	}
	.head input:not(:hover, :focus) {
		background: transparent;
		border-color: transparent;
	}
	.count {
		flex: none;
		font-size: var(--text-xs);
		color: var(--text-2);
		white-space: nowrap;
	}
	/* The dots stand on the panel's edge line; the button around them hangs over it. */
	.more {
		color: var(--text-2);
		margin-inline: calc(var(--space-1) * -1) calc(var(--space-2) * -1);
	}
	.swatches {
		display: grid;
		grid-template-columns: repeat(10, minmax(0, 1fr));
		gap: var(--space-1h);
	}
	.swatch {
		height: 24px;
		border: 1px solid var(--edge-on-color);
		border-radius: var(--radius-field);
	}
	.swatch[aria-pressed='true'] {
		box-shadow: 0 0 0 2px var(--surface-1), 0 0 0 4px var(--accent);
	}
	.put {
		justify-self: stretch;
		color: var(--accent);
	}
	.kinds :global(.segmented) {
		display: flex;
	}
	.kinds :global(.segmented button) {
		padding-inline: var(--space-1);
		/* Four equal parts, whatever the words weigh. */
		flex: 1 1 0;
	}
	.values {
		display: grid;
		/* The speed has the longest unit and the longest number: 1234,56 mm/s. */
		grid-template-columns: minmax(0, 1.5fr) repeat(2, minmax(0, 1fr));
		gap: var(--space-2);
	}
	.well {
		position: relative;
		display: block;
	}
	.val input {
		width: 100%;
		font-size: var(--text-sm);
		padding-inline-end: 1.5em;
	}
	.val:first-child input {
		padding-inline-end: 2.8em;
	}
	.suffix {
		position: absolute;
		inset-inline-end: var(--space-2);
		top: 50%;
		transform: translateY(-50%);
		pointer-events: none;
	}
	.known {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-2);
		min-height: max(24px, var(--target-min));
		font-size: var(--text-xs);
		line-height: 1.4;
		color: var(--text-2);
	}
	.known .link {
		flex: none;
		/* A finger's worth wide on a tablet, and still in line with the fields above. */
		justify-content: flex-end;
		font-weight: 500;
	}
	.used {
		flex: none;
		color: var(--ok);
	}
	.sum {
		margin-inline-start: auto;
		font-weight: 400;
		color: var(--text-2);
	}
	.extra {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: var(--space-3) var(--space-2);
	}
	.wide {
		grid-column: 1 / -1;
	}
	.check {
		display: grid;
		grid-template-columns: auto 1fr;
		align-items: center;
		gap: var(--space-2);
		font-size: var(--text-xs);
	}
	.zstep {
		display: grid;
		gap: var(--space-1);
	}
	@media (max-width: 1199px), (pointer: coarse) {
		.editor {
			gap: var(--space-2);
		}
		.swatches {
			grid-template-columns: repeat(5, minmax(0, 1fr));
		}
		/* Two fingers' worth of buttons leave 44 px for the number when they share a line. */
		.extra {
			grid-template-columns: minmax(0, 1fr);
		}
		.swatch {
			height: var(--target-min);
		}
	}
</style>
