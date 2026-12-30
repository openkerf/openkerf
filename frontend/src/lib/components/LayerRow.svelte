<script lang="ts">
	import type { DesignOperation } from '$lib/design.svelte';
	import { i18n, t } from '$lib/i18n/index.svelte';
	import { kindKey, layerLabel, rowStatus, shortKindKey, unnamed } from '$lib/layers';
	import Icon from './Icon.svelte';

	/**
	 * One layer as one row of the table.
	 *
	 * Every row has the same cells in the same columns, whatever its state: a layer that
	 * is off, empty or hidden says so in its second line and moves nothing. Pressing the
	 * row chooses the layer; pressing a value chooses it and puts the cursor in that field
	 * of the edit area, so adjusting beside a running machine still costs one press.
	 */
	let {
		op,
		number,
		colour,
		ink,
		chosen,
		hidden,
		holds,
		canEdit,
		narrow,
		drag = 'none',
		onChoose,
		onValue,
		onToggle,
		onMenu,
		onStep,
		onChipDown,
		onChipMove,
		onChipUp,
		onChipCancel,
		onChipKey
	}: {
		op: DesignOperation;
		number: number;
		colour: string;
		ink: string;
		chosen: boolean;
		hidden: boolean;
		/** How much of the selection is in this layer. */
		holds: 'all' | 'some' | 'none';
		canEdit: boolean;
		/** No column for the passes: above one they stand in the second line. */
		narrow: boolean;
		drag?: 'none' | 'held' | 'above' | 'below';
		onChoose: () => void;
		onValue: (field: 'speed' | 'power' | 'passes') => void;
		onToggle: () => void;
		onMenu: (event: MouseEvent) => void;
		/** Arrow up or down on the name: the row before or after this one. */
		onStep: (direction: -1 | 1) => void;
		onChipDown: (event: PointerEvent) => void;
		onChipMove: (event: PointerEvent) => void;
		onChipUp: () => void;
		onChipCancel: () => void;
		onChipKey: (event: KeyboardEvent) => void;
	} = $props();

	let status = $derived(rowStatus(op, hidden));
	let passes = $derived(op.passes || 1);

	let label = $derived(layerLabel(op));

	/**
	 * The kind, and what is special about this layer behind it. The short name as soon as
	 * something follows. A layer nobody named already has its kind as its name, so there
	 * the number of shapes stands in that place.
	 */
	let second = $derived.by(() => {
		const plain = unnamed(op);
		const kind = !plain
			? t(shortKindKey(op.type))
			: op.element_ids.length
				? t('panel.layer.count', { n: op.element_ids.length })
				: t('panel.row.empty');
		// "off" and not "does not burn": beside its kind that is cut off on a tablet.
		if (status === 'off') return t('panel.row.off', { kind });
		if (status === 'empty') return plain ? kind : t('panel.row.emptyKind', { kind });
		const many = narrow && passes > 1;
		if (status === 'hidden')
			return many ? t('panel.row.passesHidden', { kind, n: passes }) : t('panel.row.hidden', { kind });
		if (many) return t('panel.row.passes', { kind, n: passes });
		return plain ? kind : t(kindKey(op.type));
	});
	/** Only the kind stands there: a long name may take that line. "Off" and "hidden" stay. */
	let roomForName = $derived(!unnamed(op) && second === t(kindKey(op.type)));

	let speed = $derived(op.speed === null ? '—' : i18n.plain(op.speed));
	// 0–1000 in the engine, per cent on the screen.
	let power = $derived(op.power === null ? '—' : i18n.plain(op.power / 10));
	let values = $derived([
		{ field: 'speed' as const, text: speed, said: t('panel.row.speed', { label, value: speed }) },
		{ field: 'power' as const, text: power, said: t('panel.row.power', { label, value: power }) },
		...(narrow
			? []
			: [
					{
						field: 'passes' as const,
						text: String(passes),
						said: t('panel.row.passesOf', { label, value: String(passes) })
					}
				])
	]);
</script>

<li
	class="row"
	class:off={!op.output}
	class:held={drag === 'held'}
	class:above={drag === 'above'}
	class:below={drag === 'below'}
	data-layer={op.id}
	aria-current={chosen ? 'true' : undefined}
	oncontextmenu={onMenu}
>
	<!-- The number is the burn order and the colour is the layer's, so this is what you
	     take hold of to change the order. The colour itself is changed in the edit area. -->
	{#if canEdit}
		<button
			class="chipcell"
			data-col="chip"
			aria-label={t('panel.layer.dragAria', { label })}
			title={t('panel.layer.dragTitle', { n: number })}
			onpointerdown={onChipDown}
			onpointermove={onChipMove}
			onpointerup={onChipUp}
			onpointercancel={onChipCancel}
			onkeydown={onChipKey}
			onclick={onChoose}
		><span class="layer-chip mono" style:background={colour} style:color={ink}>{number}</span></button>
	{:else}
		<span class="chipcell" data-col="chip"
			><span class="layer-chip mono" style:background={colour} style:color={ink}>{number}</span></span
		>
	{/if}

	<button
		class="name"
		class:long={roomForName}
		data-col="name"
		aria-current={chosen ? 'true' : undefined}
		title={label}
		onclick={onChoose}
		onkeydown={(e) => {
			if (e.key === 'Enter' && chosen && canEdit) {
				// Already chosen: on to its first number.
				e.preventDefault();
				if (!e.repeat) onValue('speed');
				return;
			}
			if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
			e.preventDefault();
			onStep(e.key === 'ArrowUp' ? -1 : 1);
		}}
	><span class="label">{label}</span><span class="second">{second}</span></button>

	{#each values as value (value.field)}
		{#if canEdit}
			<!-- A short cut for a pointer. By keyboard the same field is one Tab after the
			     list, so these are no extra stops on the way there. -->
			<button
				class="num mono"
				data-col={value.field}
				tabindex="-1"
				aria-label={value.said}
				onclick={() => onValue(value.field)}>{value.text}</button
			>
		{:else}
			<span class="num mono" data-col={value.field}>{value.text}</span>
		{/if}
	{/each}

	{#if canEdit}
		<button
			class="onoff"
			data-col="on"
			role="switch"
			aria-checked={op.output}
			aria-label={t('panel.layer.burnsAria', { label })}
			title={op.output ? t('panel.layer.burnsOn') : t('panel.layer.burnsOff')}
			onclick={onToggle}
		></button>
	{/if}

	<!-- A column of its own, so a tick shifts nothing and stands under nothing. -->
	{#if holds !== 'none'}
		<span
			class="mark"
			data-mark={holds}
			title={t(holds === 'all' ? 'panel.row.holdsAll' : 'panel.row.holdsSome')}
			><Icon
				name={holds === 'all' ? 'check' : 'minus'}
				label={t(holds === 'all' ? 'panel.row.holdsAll' : 'panel.row.holdsSome')}
			/></span
		>
	{/if}
</li>

<style>
	.row {
		/* The anchor of the name's own press area, which covers the whole row. */
		position: relative;
		display: grid;
		/* Both from the list this row stands in, so its headings share them. */
		grid-template-columns: var(--layer-cols, 36px minmax(0, 1fr));
		align-items: center;
		height: var(--layer-row, 44px);
		padding-inline: var(--space-4) var(--space-2);
		border-bottom: 1px solid var(--line);
		background: var(--surface-1);
	}
	.row:not([aria-current]):hover {
		background: linear-gradient(var(--hover), var(--hover)), var(--surface-1);
	}
	.row[aria-current] {
		background: linear-gradient(var(--accent-tint), var(--accent-tint)), var(--surface-1);
	}
	/* Off: the muted ink and not a faded row, so it can still be read and switched on. */
	.row.off :is(.label, .num) {
		color: var(--text-2);
	}
	.name {
		display: grid;
		min-width: 0;
		/* Two lines and no more: a long name takes the place of the small line under it, which
		   the edit area says as well. A higher row showed 3 layers on a tablet and not 5. */
		align-content: start;
		min-height: 0;
		max-height: calc(2 * 1.3em);
		overflow: hidden;
		text-align: left;
	}
	.name::after {
		content: '';
		position: absolute;
		inset: 0;
	}
	.name:focus-visible {
		outline: none;
	}
	.name:focus-visible::after {
		outline: 2px solid var(--accent);
		outline-offset: -2px;
		border-radius: var(--radius-field);
	}
	.label,
	.second {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	/* Two lines: "Outline with hanging holes" and "Outline without" were both "Outline wit…". */
	.long .label {
		display: -webkit-box;
		-webkit-box-orient: vertical;
		-webkit-line-clamp: 2;
		line-clamp: 2;
		white-space: normal;
		overflow-wrap: anywhere;
	}
	.label {
		font-weight: 500;
		line-height: 1.3;
	}
	.second {
		font-size: var(--text-xs);
		line-height: 1.3;
		color: var(--text-2);
	}
	/* Above the name's press area: these three do something of their own. */
	.chipcell,
	.num:is(button),
	.onoff {
		position: relative;
		z-index: 1;
	}
	.chipcell {
		display: grid;
		place-items: center start;
		height: 100%;
		/* A drag may not select text, and a finger on the number may not scroll the list. */
		user-select: none;
	}
	button.chipcell {
		min-width: 0;
		cursor: grab;
		touch-action: none;
	}
	/* What can be hit is the whole height of the row and reaches into the margin. */
	button.chipcell::before {
		content: '';
		position: absolute;
		inset: 0 calc(var(--space-1) * -1) 0 calc(var(--space-3) * -1);
	}
	button.chipcell:focus-visible {
		outline: none;
	}
	button.chipcell:focus-visible .layer-chip {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
	}
	.num {
		align-self: stretch;
		display: grid;
		align-content: center;
		min-width: 0;
		padding-inline-end: var(--space-1);
		text-align: right;
		white-space: nowrap;
	}
	button.num:hover {
		color: var(--accent);
		text-decoration: underline;
		text-underline-offset: 3px;
		text-decoration-thickness: 1px;
	}
	.onoff {
		justify-self: end;
	}
	.mark {
		position: relative;
		z-index: 1;
		justify-self: center;
		grid-column: -2 / -1;
		color: var(--accent);
	}
	/* What you hold stands apart from the list; where it lands is a line. The rows
	   themselves stay put, or you would be aiming at a list that slides away. */
	.row.held {
		z-index: 2;
		box-shadow: var(--shadow-float);
	}
	.row.held button.chipcell {
		cursor: grabbing;
	}
	.row.above {
		box-shadow: inset 0 3px 0 0 var(--accent);
	}
	.row.below {
		box-shadow: inset 0 -3px 0 0 var(--accent);
	}
</style>
