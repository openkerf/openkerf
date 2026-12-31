<script lang="ts">
	/**
	 * "How did it come out?", once per setting that is not tested yet, when the job is done.
	 *
	 * The laser cannot say it and the person at the machine can. One question at a time, so
	 * it is one line above the bed however many layers there were. On the burn screen, beside
	 * the laser, the same with large buttons (`large`).
	 */
	import { tick } from 'svelte';
	import type { Ask, BurnScreen } from '$lib/burn.svelte';
	import { layerLabel } from '$lib/layers';
	import { again, i18n, t } from '$lib/i18n/index.svelte';

	let {
		burn,
		large = false,
		off = undefined,
		onKept,
		onTestGrid
	}: {
		burn: BurnScreen;
		large?: boolean;
		/** Why no answer can be given now. */
		off?: string;
		onKept?: () => void;
		onTestGrid?: () => void;
	} = $props();

	let ask = $derived(burn.asks[0] ?? null);
	const numbers = (one: Ask) => {
		const said = { speed: i18n.plain(one.speed_mm_s), power: i18n.plain(one.power_percent) };
		return one.passes > 1
			? t('panel.known.valuesPasses', { ...said, passes: String(one.passes) })
			: t('panel.known.values', said);
	};
	const material = (one: Ask) => `${one.material_name ?? ''} ${i18n.plain(one.thickness_mm)} mm`.trim();

	/** The next question takes the place of the one before: the second tap of a double tap
	 *  would answer it, and keep a setting as tested that nobody has looked at. */
	let since = 0;
	let box = $state<HTMLElement | null>(null);
	$effect(() => {
		if (ask?.id) since = Date.now();
	});

	async function say(good: boolean) {
		if (Date.now() - since < 500) return;
		if (ask && (await burn.answer(ask, good))) onKept?.();
		// The buttons go with the last question, and took the focus along to the page.
		await tick();
		if (document.activeElement === document.body) box?.focus({ preventScroll: true });
	}
</script>

{#if ask || burn.verdict || burn.trouble}
	<div class="came-out" class:large aria-live="polite" tabindex="-1" bind:this={box}>
		{#if ask}
			<p>
				<b>{t('burn.ask', { layer: layerLabel(ask) })}</b>
				<span class="numbers">{t('burn.ask.about', { values: numbers(ask), material: material(ask) })}</span>
			</p>
			<span class="answers">
				<button class="btn" disabled={Boolean(off)} title={off} onclick={() => say(true)}>{t('burn.ask.well')}</button>
				<button class="btn" disabled={Boolean(off)} title={off} onclick={() => say(false)}>{t('burn.ask.notWell')}</button>
			</span>
		{:else if burn.verdict?.good}
			<p>{t('burn.ask.kept', { values: numbers(burn.verdict.ask), material: material(burn.verdict.ask) })}</p>
		{:else if burn.verdict}
			<p>{t('burn.ask.notKept')}</p>
			{#if onTestGrid}
				<button class={large ? 'btn' : 'link'} onclick={onTestGrid}>{t('library.makeGrid')}</button>
			{/if}
		{/if}
		{#if burn.trouble}<p class="trouble">{again(burn.trouble)}</p>{/if}
	</div>
{/if}

<style>
	.came-out {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: var(--space-2) var(--space-4);
		/* Under the sentence about the end, over the whole width of the line. */
		flex: 1 0 100%;
	}
	p {
		margin: 0;
	}
	b {
		font-weight: 600;
	}
	.numbers {
		margin-left: var(--space-2);
		color: var(--text-2);
	}
	.answers {
		display: flex;
		gap: var(--space-2);
	}
	.trouble {
		flex-basis: 100%;
		color: var(--danger);
	}
	.large {
		flex: none;
		display: grid;
		gap: var(--space-3);
	}
	.large b {
		display: block;
		font-size: var(--text-lg);
	}
	.large .numbers {
		margin: 0;
	}
	/* With a glove, like Stop and Pause. */
	.large .answers {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: var(--space-3);
	}
	.large .btn {
		min-height: 64px;
		justify-content: center;
		white-space: normal;
	}
</style>
