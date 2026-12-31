<script lang="ts">
	/**
	 * The action bar above the canvas.
	 *
	 * Why it exists. Aligning, grouping and mirroring lived in the right-hand
	 * panel, on the Edit tab. That cost three things that all cost time: you needed
	 * a selection *and* the right tab (on the Job tab they were unfindable), the
	 * buttons sat halfway down a column that scrolled, and they ate panel height
	 * that belongs to properties. They are verbs, not properties — see the
	 * placement rule in DESIGN-SYSTEM.md.
	 *
	 * Why here and not in the top bar: the top bar is about the document and the
	 * machine (open, save, start, stop). This bar is about what is selected on the
	 * bed, and so it sits against the bed. That is also where a LightBurn user
	 * looks for it.
	 *
	 * Why icons without words, when the tool rail does the same and that is a
	 * complaint there: here they are not arbitrary but drawn in one grammar (thick
	 * line = axis, open rectangle = shape that moves), and separated per group so
	 * the row itself tells you what you are reading — history first, then aligning
	 * horizontally, then vertically, then arranging. Every button carries its name
	 * in `aria-label` and its name plus shortcut in the tooltip.
	 */
	import ArrangeIcon from './ArrangeIcon.svelte';
	import Icon from './Icon.svelte';
	import Menu from './Menu.svelte';
	import { t } from '$lib/i18n/index.svelte';
	import type { Action } from '$lib/actions';

	let {
		history,
		align,
		arrange,
		count,
		note = null,
		compact = false,
		onMore
	}: {
		history: Action[];
		/** Eight: four horizontal, four vertical. */
		align: Action[];
		/** Group, ungroup, mirror h, mirror v. */
		arrange: Action[];
		/** How many shapes are selected — decides the text on the right. */
		count: number;
		/** Something more specific to say on that same line, for as long as it holds. */
		note?: string | null;
		/** Tablet: the eight ways to align behind one button. At 44 px each they took the bar
		 *  to a second row, and the bed that much lower. */
		compact?: boolean;
		/** Opens the full menu, for everything that does not fit here. */
		onMore: (event: MouseEvent) => void;
	} = $props();

	let aligning = $state<{ x: number; y: number } | null>(null);
	/** Nothing to align: the first reason stands for all eight. */
	let alignOff = $derived(align.every((action) => action.off) ? align[0]?.off : undefined);
	$effect(() => {
		if (!compact || alignOff) aligning = null;
	});

	function tip(action: Action) {
		if (action.off) return `${action.label} — ${action.off}`;
		const tail = [action.explain, action.key].filter(Boolean).join(' · ');
		return tail ? `${action.label} — ${tail}` : action.label;
	}
</script>

<div class="actionbar" role="toolbar" aria-label={t('bar.aria')}>
	<div class="group" role="group" aria-label={t('bar.history')}>
		{#each history as action (action.id)}
			<button
				class="btn ghost icon"
				disabled={Boolean(action.off)}
				title={tip(action)}
				aria-label={action.label}
				onclick={action.run}
			>
				<ArrangeIcon name={action.icon ?? 'undo'} size={18} />
			</button>
		{/each}
	</div>

	<span class="divider" aria-hidden="true"></span>

	<!-- Two groups of four: the first row of the old grid was about the horizontal
	     axis, the second about the vertical. On one line that split disappears, so
	     there is a divider between them — otherwise it is eight icons in a row and
	     you have to read them all. -->
	{#if compact}
	<button
		class="btn mini ghost more"
		disabled={Boolean(alignOff)}
		title={alignOff ? `${t('action.align')} — ${alignOff}` : t('action.align')}
		aria-haspopup="menu"
		aria-expanded={aligning !== null}
		onclick={(event) => {
			const box = event.currentTarget.getBoundingClientRect();
			aligning = aligning ? null : { x: box.left, y: box.bottom + 4 };
		}}
	>
		<ArrangeIcon name="align-left" size={19} />
		{t('bar.align')}
		<Icon name="chevron-down" />
	</button>
	{:else}
	<div class="group" role="group" aria-label={t('bar.alignH')}>
		{#each align.slice(0, 4) as action (action.id)}
			<button
				class="btn ghost icon"
				disabled={Boolean(action.off)}
				title={tip(action)}
				aria-label={action.label}
				onclick={action.run}
			>
				<ArrangeIcon name={action.icon ?? ''} size={19} />
			</button>
		{/each}
	</div>
	<div class="group" role="group" aria-label={t('bar.alignV')}>
		{#each align.slice(4) as action (action.id)}
			<button
				class="btn ghost icon"
				disabled={Boolean(action.off)}
				title={tip(action)}
				aria-label={action.label}
				onclick={action.run}
			>
				<ArrangeIcon name={action.icon ?? ''} size={19} />
			</button>
		{/each}
	</div>

	{/if}

	<span class="divider arranging" aria-hidden="true"></span>

	<div class="group arranging" role="group" aria-label={t('bar.arrange')}>
		{#each arrange as action (action.id)}
			<button
				class="btn ghost icon"
				disabled={Boolean(action.off)}
				title={tip(action)}
				aria-label={action.label}
				onclick={action.run}
			>
				<ArrangeIcon name={action.icon ?? ''} size={19} />
			</button>
		{/each}
	</div>

	<span class="divider" aria-hidden="true"></span>

	<!-- The way to the rest. A bar cannot carry everything, but it must say that
	     there is more — otherwise the context menu is a secret. -->
	<button class="btn mini ghost more" aria-label={t('bar.more.aria')} title={t('bar.more.title')} onclick={onMore}>
		{t('bar.more')}
		<Icon name="chevron-down" />
	</button>

	<span class="stretch"></span>

	<!-- What is selected, in words. The panel says it too, but that can be on
	     another tab; this bar should say what it works on. Without this line a row
	     of grey buttons is unexplained. -->
	<!-- A note takes this line over for as long as it lasts: "shape 2 of 3 under the
	     pointer" is about the selection you have just made, so it belongs where the
	     selection is reported and not in a strip of its own — a strip below the bed
	     shortens the canvas and moves the drawing under your pointer. -->
	<p class="state" aria-live="polite">
		{note ?? (count === 0 ? t('bar.selection.none') : t('bar.selection.count', { n: count }))}
	</p>
</div>

{#if aligning}
	<Menu
		menu={[{ items: align.slice(0, 4) }, { items: align.slice(4) }]}
		label={t('action.align')}
		x={aligning.x}
		y={aligning.y}
		icons
		onClose={() => (aligning = null)}
	/>
{/if}

<style>
	.actionbar {
		flex: none;
		display: flex;
		align-items: center;
		gap: var(--space-2);
		padding: 0 var(--space-3);
		min-height: var(--actionbar-height);
		/* No rule under it: with the sheets below it is one block, and that one has the rule. */
		background: var(--surface-1);
	}
	.group {
		display: flex;
		align-items: center;
		gap: 1px;
	}
	/* The buttons are the shared ghost icon button (`.btn.ghost.icon`): 32px on a
	   desk, 44 beside the machine. Disabled is drained, not faded: the icon is mixed
	   toward the bar, as on the tool rail, because with nothing selected all fifteen
	   are off and --text-2 alone left them looking ready to press. The reason is in
	   the tooltip. */
	.icon:disabled {
		color: color-mix(in srgb, var(--text-2) 50%, var(--surface-1));
	}
	.divider {
		width: 1px;
		height: 20px;
		background: var(--line);
	}
	/* The same button as the layer list's *List*, which it is the twin of: both are a
	   small text button with a chevron that opens a menu. It stands in a row of ghost
	   icon buttons, so it is a ghost too. */
	.more {
		gap: var(--space-1h);
	}
	.stretch {
		flex: 1;
	}
	.state {
		margin: 0;
		font-size: var(--text-xs);
		color: var(--text-2);
		white-space: nowrap;
	}
	/* Below 1200px the buttons are 44 px for a glove, and what does not fit goes behind a
	   button: aligning behind its own, and beside an open panel on the smallest tablet
	   grouping and mirroring behind More, where they are as well. One row, so the bed keeps
	   its height; it was two, of 96 px. */
	@media (max-width: 1199px) {
		.actionbar {
			container-type: inline-size;
			padding-block: var(--space-1);
		}
		.state {
			display: none;
		}
	}
	@container (max-width: 500px) {
		.arranging {
			display: none;
		}
	}
</style>
