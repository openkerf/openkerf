<script lang="ts">
	/**
	 * The colour strip under the canvas — decision B2.
	 *
	 * Two things on one row of swatches, exactly as LightBurn does it: with a
	 * selection a click moves it to the layer of that colour (creating it if
	 * needed), without a selection it sets the colour for new work. That is one
	 * action where it took three through the layers panel.
	 *
	 * On the right is what that colour remembers. A memory you cannot see is not a
	 * memory — and it has to be there because it is *not* the same as a preset: the
	 * palette knows what you last did, a preset knows what has been burned. Hence
	 * it says "remembered", never "verified".
	 */
	import {
		inkOn,
		LAYER_COLORS,
		layerNamed,
		layerNumber,
		readable,
		stripColours,
		type DesignStore
	} from '$lib/design.svelte';
	import { i18n, t } from '$lib/i18n/index.svelte';
	import { layerLabel } from '$lib/layers';
	import type { EditController } from '$lib/edits.svelte';

	let {
		design,
		edits,
		canEdit = false,
		onChanged
	}: {
		design: DesignStore;
		edits: EditController;
		canEdit?: boolean;
		onChanged?: () => void;
	} = $props();

	/** Where the pointer or the keyboard is now; otherwise the active colour. */
	let pointed = $state<string | null>(null);

	// The palette, plus every layer colour it does not know: see `stripColours`. A
	// layer whose colour comes from an imported file had no swatch here, while the
	// swatches beside it were carrying layer numbers and speeds.
	let colours = $derived(
		stripColours(design.palette?.colors.map((c) => c.color) ?? LAYER_COLORS, design.operations)
	);
	let active = $derived((design.palette?.default_color ?? '').toLowerCase());
	let shown = $derived(pointed ?? active ?? null);
	let selection = $derived(design.selectedIds.length);

	/** The layer that carries this colour now, plus its place in the burn order. */
	function layerOf(colour: string) {
		const op = design.layerWithColor(colour);
		if (!op) return null;
		return { op, number: layerNumber(design, op.id) };
	}

	function values(colour: string): string | null {
		const found = layerOf(colour);
		if (found?.op.speed != null) {
			const power = found.op.power == null ? null : Math.round(found.op.power / 10);
			return `${i18n.number(found.op.speed)} mm/s${power == null ? '' : ` · ${power}%`}`;
		}
		const remembered = design.startsWith(colour);
		if (!remembered?.speed_mm_s) return null;
		return `${i18n.number(remembered.speed_mm_s)} mm/s${
			remembered.power_percent == null ? '' : ` · ${Math.round(remembered.power_percent)}%`
		}`;
	}

	const MOVE = {
		starting: 'palette.move.starting',
		material: 'palette.move.material',
		remembered: 'palette.move.remembered'
	} as const;
	const NEW = {
		starting: 'palette.new.starting',
		material: 'palette.new.material',
		remembered: 'palette.new.remembered'
	} as const;

	/** Where the numbers of a new layer come from: the material on the sheet, or the last time. */
	function origin(colour: string): 'starting' | 'material' | 'remembered' {
		const first = design.startsWith(colour);
		if (!first?.from_material) return 'remembered';
		return first.worth === 'starting' ? 'starting' : 'material';
	}

	/** One sentence saying what happens if you click here. */
	function describe(colour: string): string {
		const found = layerOf(colour);
		const figures = values(colour);
		if (found) {
			const name = layerNamed(found.number ?? 0, layerLabel(found.op));
			const layer = figures ? `${name} (${figures})` : name;
			return selection
				? t('palette.move.layer', { n: selection, layer })
				: t('palette.new.layer', { layer });
		}
		if (figures)
			return selection
				? t(MOVE[origin(colour)], { n: selection, values: figures })
				: t(NEW[origin(colour)], { values: figures });
		return selection ? t('palette.move.blank', { n: selection }) : t('palette.new.blank');
	}

	// The height of the bottom edge (this strip plus a possible warning) is
	// measured in Canvas.svelte and set there as `--palette-height` — the camera
	// pill reckons with it. One measure for the whole block, because there can be
	// more than one strip under the bed.

	async function pick(colour: string) {
		if (!canEdit || edits.busy) return;
		const ok = await edits.paletteColor(colour, design.selectedIds);
		if (!ok) return;
		await design.load();
		onChanged?.();
	}
</script>

<div class="palette" class:empty={!canEdit}>
	<!-- The heading says what a click does, not what the swatches are.
	     Before this it read "Layer colour" here, and at the far right, in small grey
	     letters, what a click would do — and *that* changes with the selection. One
	     strip with two meanings, and the difference sat in the place you look at
	     last. Now it is up front, where the label belongs. -->
	<span class="head">{selection ? t('palette.selectionToLayer') : t('palette.forNewWork')}</span>
	<div class="strip" role="group" aria-label={t('palette.aria')}>
		{#each colours as colour, index (colour)}
			{@const found = layerOf(colour)}
			<button
				class="swatch"
				class:used={!!found}
				class:now={colour === active}
				style="background: {readable(colour)}; color: {inkOn(readable(colour))}"
				disabled={!canEdit || edits.busy}
				aria-pressed={colour === active}
				aria-label={t('palette.colourAria', { n: index + 1, description: describe(colour) })}
				title={describe(colour)}
				onpointerenter={() => (pointed = colour)}
				onpointerleave={() => (pointed = null)}
				onfocus={() => (pointed = colour)}
				onblur={() => (pointed = null)}
				onclick={() => pick(colour)}
			>
				<!-- Never colour alone: the layer number sits in the swatch, as on the
				     chips in the layers panel. A colour without a layer gets a dot —
				     then the swatch is empty but not dead. -->
				{#if found?.number}
					<span class="mono">{found.number}</span>
				{:else}
					<span class="free" aria-hidden="true"></span>
				{/if}
			</button>
		{/each}
	</div>

	<!-- The memory, written out. This is the half of B2 you would otherwise never
	     get to see, and the place where the distinction from a preset falls. -->
	<div class="memory" aria-live="polite">
		{#if shown}
			{@const found = layerOf(shown)}
			{@const figures = values(shown)}
			<span class="dot" style="background: {readable(shown)}"></span>
			<span class="who">
				{#if found}
					{layerNamed(found.number ?? 0, layerLabel(found.op))}
				{:else if shown === active}
					{t('palette.newWork')}
				{:else}
					{t('palette.noLayerYet')}
				{/if}
			</span>
			{#if figures}
				<span class="figures mono">{figures}</span>
				<!-- Deliberately the neutral badge, not an accent or status colour: this is
				     habit, not evidence. Green or amber are forbidden here — on presets those
				     mean "verified" and "extrapolated", and that is something else entirely. -->
				<span
					class="badge"
					title={found
						? t('palette.layerValues')
						: { starting: t('palette.starting.why'), material: t('palette.fromMaterial.why'), remembered: t('palette.memory') }[origin(shown)]}
				>{found
						? t('palette.inUse')
						: { starting: t('preset.source.unmeasured'), material: t('palette.fromMaterial'), remembered: t('palette.remembered') }[origin(shown)]}</span>
			{:else}
				<span class="badge">{t('palette.nothingRemembered')}</span>
			{/if}
		{/if}
	</div>

	<!-- Without a selection the words before the colours say what a click does. -->
	<span class="help closing">
		{#if selection}
			{selection === 1 ? t('palette.clickHintOne') : t('palette.clickHintMany', { n: selection })}
		{/if}
	</span>
</div>

<style>
	.palette {
		display: flex;
		align-items: center;
		gap: var(--space-3);
		padding: var(--space-2) var(--space-3);
		border-top: 1px solid var(--line);
		background: var(--surface-1);
		min-height: 40px;
		flex-wrap: wrap;
		/* At 768px this strip ran 91px off screen, and with `visible` that means
		   clipped rather than scrollable. Since decision B2 the swatches are a
		   control: a swatch you cannot reach is a lost function, not lost
		   decoration. */
		min-width: 0;
	}
	.head {
		font-size: var(--text-xs);
		color: var(--text-2);
		white-space: nowrap;
		flex: 0 0 auto;
	}
	/* The swatches always stay whole — they are the only thing here you touch —
	   but on a tablet they are 44px, and ten of those is 476px. Beside the heading
	   and the state that does not fit in 768. So wrap: two rows of swatches beats
	   one row with the last three off screen. */
	.strip {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-1);
		min-width: 0;
		/* `auto` as the basis keeps the ten swatches on one row as long as they fit;
		   only when that is no longer possible does it break. With basis 0 it wrapped
		   into four rows at 1024 as well, and that is worse than the problem. */
		flex: 0 1 auto;
	}
	.swatch {
		width: 26px;
		height: 26px;
		border: 1px solid var(--edge-on-color);
		border-radius: var(--radius-field);
		display: grid;
		place-items: center;
		cursor: pointer;
		padding: 0;
		font-size: var(--text-xs);
		line-height: 1;
		/* A swatch without a layer is present more faintly: that way the strip shows
		   at a glance which colours this design uses. */
		opacity: 0.55;
		transition: opacity var(--transition), border-color var(--transition);
	}
	.swatch.used {
		opacity: 1;
	}
	/* No lift on hover: a 26px target that jumps up a pixel shifts under your
	   cursor while you are aiming. The design system forbids layout shift on hover
	   and focus; the emphasis comes from the opacity and a heavier border. */
	.swatch:hover:not(:disabled) {
		opacity: 1;
		border-color: var(--text-2);
	}
	.swatch:disabled {
		cursor: default;
	}
	/* The colour for new work: a ring in the app's text colour, not in the accent —
	   the accent means "action" here, and this is a state. */
	.swatch.now {
		box-shadow: 0 0 0 2px var(--surface-1), 0 0 0 3px var(--text-1);
	}
	/* A colour with no layer: an empty swatch, but not a dead one. */
	.free {
		width: 4px;
		height: 4px;
		border-radius: var(--radius-dot);
		background: currentColor;
		opacity: 0.5;
	}
	/* The state and the explanation are captions to the swatches; when there is too
	   little room, *they* give way. The swatches are the control and stay whole. */
	.memory {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		font-size: var(--text-xs);
		color: var(--text-2);
		min-width: 0;
		flex: 0 1 auto;
		overflow: hidden;
	}
	.dot {
		width: 8px;
		height: 8px;
		border-radius: var(--radius-dot);
		flex: none;
		border: 1px solid var(--edge-on-color);
	}
	.who {
		color: var(--text-1);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.figures {
		color: var(--text-1);
		white-space: nowrap;
	}
	/* The closing sentence gives way first — it is explanation, not control — and below
	   1200px it is not there at all. It takes the room that is left and asks for none:
	   with a width of its own it went to a second line as soon as a shape was selected,
	   and then the bed changed size between the two presses of a double-click. */
	.closing {
		flex: 1 1 0;
		min-width: 0;
		text-align: right;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	@media (max-width: 1199px) {
		.closing { display: none; }
	}
	/* On a tablet one row, so the bed gets the rest: the words on two short lines, and the
	   swatches as wide as fits. They give a little of their width and none of their height.
	   What a colour remembers was a third row, and stands in the layer once it is used. */
	@media (max-width: 1199px) {
		.palette { flex-wrap: nowrap; }
		.head {
			width: min-content;
			min-width: 9ch;
			line-height: 1.2;
			white-space: normal;
		}
		.strip { flex: 1 1 0; }
		/* Three classes: the shared rule gives every button on a tablet 44 px of width. */
		.palette .strip .swatch {
			flex: 1 0 34px;
			min-width: 34px;
			max-width: 44px;
		}
		.memory { display: none; }
	}
</style>
