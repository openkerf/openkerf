<svelte:options namespace="svg" />

<script lang="ts">
	/**
	 * What a page of the panel would make, drawn over the bed as a dashed line.
	 *
	 * Only a picture: nothing here can be clicked, a screen reader does not hear it (the page
	 * says it in words), and it is in no list the burn or the estimate reads.
	 */
	import type { Preview } from '$lib/panel-page.svelte';

	let {
		preview,
		unitsPerMm,
		mark = null,
		mmPerPx
	}: {
		preview: Preview | null;
		unitsPerMm: number;
		/** Where a new text comes, for as long as there is nothing to draw yet. */
		mark?: { x: number; y: number } | null;
		mmPerPx: number;
	} = $props();

	const arm = $derived(7 * mmPerPx);

	/** Dashes in a picture this low on the screen are dots: a small text could not be read. */
	const SMALL_PX = 40;
	let drawn = $state<SVGGElement | null>(null);
	let small = $state<boolean[]>([]);
	$effect(() => {
		void preview;
		small = [...(drawn?.querySelectorAll<SVGPathElement>('.dash') ?? [])].map(
			(path) => path.getBBox().height / unitsPerMm / mmPerPx < SMALL_PX
		);
	});
</script>

<g class="edit-preview" aria-hidden="true">
	{#if preview}
		<g transform="scale({1 / unitsPerMm})" bind:this={drawn}>
			{#each preview.shapes as shape, index (index)}
				<!-- A thin line under the dashes: without it small letters fell apart, and the gap
				     of a bridge could not be told from the gap between two dashes. -->
				<path class="under" d={shape.path} vector-effect="non-scaling-stroke" />
				<path
					class="dash"
					class:solid={small[index]}
					d={shape.path}
					vector-effect="non-scaling-stroke"
				/>
			{/each}
		</g>
	{:else if mark}
		<path
			class="mark"
			d="M{mark.x - arm} {mark.y}h{2 * arm}M{mark.x} {mark.y - arm}v{2 * arm}"
			vector-effect="non-scaling-stroke"
		/>
	{/if}
</g>

<style>
	.edit-preview {
		pointer-events: none;
	}
	path {
		fill: none;
		stroke: var(--accent);
		stroke-width: 2;
		stroke-dasharray: 5 3;
	}
	.under {
		stroke-width: 1;
		stroke-dasharray: none;
	}
	.solid {
		stroke-width: 1.5;
		stroke-dasharray: none;
	}
	.mark {
		stroke-dasharray: none;
	}
</style>
