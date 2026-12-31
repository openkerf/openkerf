<script lang="ts">
	/**
	 * What is burned by now, inside a drawing in millimetres: dark lines, and of an engraving
	 * the part the head has had. By the clock where the machine does not say how far it is;
	 * whoever draws this says so beside it.
	 */
	import type { burnedSoFar } from '$lib/burn.svelte';

	let {
		trace,
		waiting = false
	}: {
		trace: ReturnType<typeof burnedSoFar>;
		/** Also what still has to come, faint. Not where the design itself lies under it. */
		waiting?: boolean;
	} = $props();

	const id = $props.id();
	let rasters = $derived(
		trace.steps.flatMap((step, i) => (step.k === 'raster' ? [{ step, i }] : []))
	);
	let ahead = $derived(
		waiting ? trace.fragments.filter((_, i) => trace.steps[i].k !== 'raster').join('') : ''
	);
</script>

<g class="burn-trace">
	{#each rasters as { step, i } (i)}
		{@const had = trace.burned.areas.get(i)}
		{#if waiting}
			{#if step.img}
				<image class="waits" href={step.img} x={step.x0} y={step.y0} width={step.w} height={step.h} preserveAspectRatio="none" />
			{:else}
				<rect class="waits area" x={step.x0} y={step.y0} width={step.w} height={step.h} />
			{/if}
		{/if}
		{#if had}
			<clipPath id="{id}-{i}"><rect x={had.x} y={had.y} width={had.w} height={had.h} /></clipPath>
			{#if step.img}
				<image href={step.img} x={step.x0} y={step.y0} width={step.w} height={step.h} preserveAspectRatio="none" clip-path="url(#{id}-{i})" />
			{:else}
				<rect class="area" x={had.x} y={had.y} width={had.w} height={had.h} />
			{/if}
		{/if}
	{/each}
	{#if ahead}<path class="line waits" d={ahead} />{/if}
	<path class="line" d={trace.burned.lines} />
	<path class="line now" d={trace.burned.now} />
</g>

<style>
	.burn-trace {
		pointer-events: none;
	}
	.waits {
		opacity: 0.16;
	}
	.area {
		fill: var(--text-1);
	}
	.line {
		fill: none;
		stroke: var(--text-1);
		stroke-width: 3px;
		stroke-linecap: round;
		vector-effect: non-scaling-stroke;
	}
	.line.waits {
		stroke-width: 2px;
		opacity: 0.28;
	}
	.line.now {
		stroke: var(--accent);
		stroke-width: 5px;
	}
</style>
