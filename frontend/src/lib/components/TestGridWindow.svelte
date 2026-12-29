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
		t('grid.step.setUp'),
		t('grid.step.burn'),
		t('grid.step.photograph'),
		t('grid.step.bestCell')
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
		<ol class="steps" aria-label={t('grid.steps')}>
			{#each steps as name, i (i)}
				<li class:now={step === i + 1} aria-current={step === i + 1 ? 'step' : undefined}>
					<span class="nr">{i + 1}</span>{name}
				</li>
			{/each}
		</ol>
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
	.steps {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-2);
		margin: 0;
		padding: 0;
		list-style: none;
	}
	.steps li {
		display: flex;
		align-items: center;
		gap: var(--space-1h);
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	.steps li + li::before {
		content: '';
		width: 12px;
		height: 1px;
		background: var(--line);
		margin-right: var(--space-1h);
	}
	.steps .nr {
		display: grid;
		place-items: center;
		width: 18px;
		height: 18px;
		border-radius: var(--radius-dot);
		border: 1px solid var(--line);
		font-family: var(--font-mono);
		font-size: var(--text-xs);
		line-height: 1;
	}
	/* Where you are is a state, not an action: ink, so the window's one teal button is
	   its main one. */
	.steps li.now { color: var(--text-1); font-weight: 600; }
	.steps li.now .nr {
		background: var(--text-1);
		border-color: var(--text-1);
		color: var(--surface-1);
		/* Plex Mono has no heavier one, and the browser smears its own. */
		font-weight: 500;
	}
</style>
