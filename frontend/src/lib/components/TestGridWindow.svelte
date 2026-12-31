<script lang="ts" module>
	/** A button at the foot of the window, described by the view it belongs to. */
	export type FootButton = {
		label: string;
		/** Why it cannot be pressed now. */
		off?: string;
		run: () => void;
	};
	export type Foot = { side?: FootButton; main?: FootButton };
</script>

<script lang="ts">
	/**
	 * The test grid: make one, or read one that is burned.
	 *
	 * Two things you do on two different moments, so two views and not one long form with
	 * the second half under the fold. Each says itself what its buttons are (`foot()`), and
	 * they stand at the foot of the window: at most one main button, always in sight.
	 */
	import { t } from '$lib/i18n/index.svelte';
	import type { Box } from '$lib/free-spot';
	import type { LibraryStore } from '$lib/library.svelte';
	import Dialog from './Dialog.svelte';
	import Segmented from './Segmented.svelte';
	import Steps from './Steps.svelte';
	import TestGrid from './TestGrid.svelte';
	import TestGridResult from './TestGridResult.svelte';

	let {
		open = $bindable(),
		view = $bindable('make'),
		library,
		canEdit = false,
		materialId = null,
		thicknessMm = null,
		focusGrid = null,
		others = [],
		room = null,
		boxOf,
		onGenerated,
		onCheck
	}: {
		open: boolean;
		view: 'make' | 'read';
		library: LibraryStore;
		canEdit?: boolean;
		materialId?: number | null;
		thicknessMm?: number | null;
		/** The grid to open in the reading view. */
		focusGrid?: number | null;
		/** See `TestGrid`. */
		others?: Box[];
		room?: { width: number; height: number } | null;
		boxOf?: (id: number) => Box | null;
		onGenerated?: (id: number) => void;
		/** Burning goes over the check on the Burn tab; the page leads there. */
		onCheck?: (id: number, name: string) => void;
	} = $props();

	let make = $state<ReturnType<typeof TestGrid> | null>(null);
	let read = $state<ReturnType<typeof TestGridResult> | null>(null);
	let foot = $derived<Foot>((view === 'make' ? make?.foot() : read?.foot()) ?? {});
	let step = $derived(view === 'make' ? (make?.step() ?? 1) : (read?.step() ?? 3));

	let steps = $derived([
		{ name: t('grid.step.setUp') },
		{ name: t('grid.step.burn') },
		{ name: t('grid.step.photograph') },
		{ name: t('grid.step.bestCell') }
	]);
</script>

<Dialog title={t('testgrid.title')} bind:open size="l" steady>
	<div class="top">
		<Segmented
			label={t('testgrid.views')}
			bind:value={view}
			options={[
				{ value: 'make', label: t('library.makeGrid') },
				{ value: 'read', label: t('testgrid.read') }
			]}
		/>
		<!-- Where you are in the whole of it: step 2 happens beside the machine. -->
		<Steps label={t('grid.steps')} now={step} {steps} />
	</div>
	<!-- Both stay alive: a look at the other view may not cost what you filled in. -->
	<div hidden={view !== 'make'}>
		<TestGrid
			bind:this={make}
			{library}
			{canEdit}
			{materialId}
			{thicknessMm}
			{others}
			{room}
			{boxOf}
			{onGenerated}
			{onCheck}
		/>
	</div>
	<div hidden={view !== 'read'}>
		<TestGridResult bind:this={read} {library} {canEdit} {focusGrid} />
	</div>

	{#snippet footer()}
		{#if foot.side}
			<button class="btn ghost" disabled={Boolean(foot.side.off)} title={foot.side.off} onclick={foot.side.run}
				>{foot.side.label}</button
			>
			<span class="stretch"></span>
		{/if}
		{#if foot.main}
			<button class="btn primary" disabled={Boolean(foot.main.off)} title={foot.main.off} onclick={foot.main.run}
				>{foot.main.label}</button
			>
		{/if}
	{/snippet}
</Dialog>

<style>
	.top {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-3);
		margin-bottom: var(--space-4);
	}
	/* As wide as its own words: two equal halves cut the longer of the two off. */
	.top :global(.segmented button) { flex: 1 0 auto; }
	.stretch { flex: 1; }
</style>
