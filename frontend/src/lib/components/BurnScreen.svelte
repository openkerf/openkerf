<script lang="ts">
	/**
	 * The job, large: what is burned, how much longer, and the two buttons.
	 *
	 * For the tablet beside the laser, read standing up and pressed with a glove. It lies
	 * over the work area and under the top bar, so Stop is where it always is as well.
	 * What is black is burned *by the clock*: a Ruida does not say how far it is, and the
	 * line under the figures says that.
	 */
	import { onMount } from 'svelte';
	import {
		formatDuration,
		jobBusy,
		jobFigures,
		jobLabel,
		lastKnownTitle,
		phaseBody,
		phaseTitle,
		restText,
		STOP_KEY,
		type JobPhase
	} from '$lib/api';
	import type { BurnScreen } from '$lib/burn.svelte';
	import HowItCameOut from './HowItCameOut.svelte';
	import { burnBox, burnedAt, planSeconds, stepPath } from '$lib/cutpath';
	import { gridRun } from '$lib/gridrun.svelte';
	import { layerLabel } from '$lib/layers';
	import { translateCode } from '$lib/i18n/core.ts';
	import { i18n, t } from '$lib/i18n/index.svelte';

	let {
		burn,
		phase,
		live,
		online,
		off = undefined,
		head = null,
		heardAt = null,
		canStop,
		canPause,
		canResume,
		onStop,
		onPause,
		onResume,
		onClose,
		onKept,
		onTestGrid
	}: {
		burn: BurnScreen;
		phase: JobPhase;
		/** Hearing from the machine; otherwise these are the last known figures. */
		live: boolean;
		online: boolean;
		/** Why no button here does anything, if so. */
		off?: string;
		/** Where the machine says its head is, in millimetres. */
		head?: [number, number] | null;
		heardAt?: number | null;
		canStop: boolean;
		canPause: boolean;
		canResume: boolean;
		onStop: () => void;
		onPause: () => void;
		onResume: () => void;
		onClose: () => void;
		onKept?: () => void;
		onTestGrid?: () => void;
	} = $props();

	let screenEl: HTMLElement;
	onMount(() => {
		// Not out of a window that somebody is typing in.
		if (!document.documentElement.dataset.modal) screenEl.focus();
	});

	let over = $derived(burn.outcome !== null);
	// The page's phase is about the bed once the job has gone; here it is about the job.
	let shownPhase = $derived<JobPhase>(burn.outcome === 'done' ? 'done' : phase);
	let figures = $derived(jobFigures(burn.job, shownPhase));
	let part = $derived(burn.outcome === 'done' ? 1 : figures.part);
	let title = $derived(
		burn.outcome === 'done'
			? t('burn.done')
			: burn.outcome === 'stopped'
				? t('burn.stopped')
				: burn.outcome === 'failed'
					? t('burn.failed')
					: burn.outcome === 'over'
						? t('burn.over')
						: live
							? phaseTitle(phase)
							: lastKnownTitle(phase, part)
	);
	let rest = $derived(over ? null : restText(burn.job, phase));
	let why = $derived(
		burn.ended?.phase === 'failed' && burn.ended.detail
			? translateCode(burn.ended.code ?? null, burn.ended.detail, burn.ended.values)
			: null
	);

	let steps = $derived(burn.path?.steps ?? []);
	let fragments = $derived(steps.map((step) => (step.k === 'move' ? '' : stepPath(step))));
	let waiting = $derived(fragments.filter((_, i) => steps[i].k !== 'raster').join(''));
	let rasters = $derived(steps.flatMap((step, i) => (step.k === 'raster' ? [{ step, i }] : [])));
	let box = $derived.by(() => {
		const work = burnBox(steps);
		if (!work) return null;
		const edge = Math.max(work.w, work.h, 20) * 0.06;
		return { x: work.x - edge, y: work.y - edge, w: work.w + 2 * edge, h: work.h + 2 * edge };
	});

	// Two heartbeats are two seconds apart; in between the clock runs on by itself.
	let now = $state(Date.now());
	$effect(() => {
		if (over || !live || phase !== 'burning') return;
		const timer = setInterval(() => (now = Date.now()), 500);
		return () => clearInterval(timer);
	});
	let seconds = $derived.by(() => {
		const total = burn.path?.seconds ?? 0;
		if (burn.outcome === 'done') return Infinity;
		const job = burn.job;
		if (!job) return 0;
		const since = over || !live || phase !== 'burning' ? 0 : (now - burn.heard) / 1000;
		const elapsed = (job.elapsed_seconds ?? 0) + Math.min(3, Math.max(0, since));
		return planSeconds(
			{ progress: job.progress, elapsed_seconds: elapsed, estimated: figures.estimated },
			total
		);
	});
	let burned = $derived(burnedAt(steps, fragments, seconds));
	let layer = $derived(
		over ? null : (burn.path?.layers?.find((one) => one.id === burned.op) ?? null)
	);
	let headIn = $derived(
		head && box && !over && live && head[0] >= box.x && head[1] >= box.y &&
			head[0] <= box.x + box.w && head[1] <= box.y + box.h
			? head
			: null
	);
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<section
	class="burn-screen"
	class:paused={!over && live && phase === 'paused'}
	class:stale={!over && !live}
	aria-label={t('burn.aria')}
	tabindex="-1"
	bind:this={screenEl}
>
	<div class="picture">
		{#if box}
			<svg
				viewBox="{box.x} {box.y} {box.w} {box.h}"
				role="img"
				aria-label={t('burn.picture', { percent: i18n.number(Math.round((part ?? 0) * 100)) })}
			>
				{#each rasters as { step, i } (i)}
					{@const had = burned.areas.get(i)}
					{#if step.img}
						<image class="waits" href={step.img} x={step.x0} y={step.y0} width={step.w} height={step.h} preserveAspectRatio="none" />
					{:else}
						<rect class="waits area" x={step.x0} y={step.y0} width={step.w} height={step.h} />
					{/if}
					{#if had}
						<clipPath id="burned-{i}"><rect x={had.x} y={had.y} width={had.w} height={had.h} /></clipPath>
						{#if step.img}
							<image href={step.img} x={step.x0} y={step.y0} width={step.w} height={step.h} preserveAspectRatio="none" clip-path="url(#burned-{i})" />
						{:else}
							<rect class="area" x={had.x} y={had.y} width={had.w} height={had.h} />
						{/if}
					{/if}
				{/each}
				<path class="line waits" d={waiting} />
				<path class="line" d={burned.lines} />
				<path class="line now" d={burned.now} />
				{#if headIn}
					<!-- Reported by the machine, so it may be a little off the picture. -->
					<path class="head" d="M{headIn[0]} {headIn[1]}h0" />
				{/if}
			</svg>
		{:else if !burn.loading}
			<p class="help">{burn.path?.state === 'limited' ? t('burn.tooMuch') : t('burn.noPicture')}</p>
		{/if}
	</div>

	<div class="side">
		<div class="what" aria-live="polite">
			<h2>{title}</h2>
			{#if burn.job?.label}<p class="name" title={burn.job.label}>{jobLabel(burn.job)}</p>{/if}
		</div>

		{#if part !== null}
			<p class="percent mono">{i18n.number(Math.round(part * 100))}%</p>
			<div class="bar" role="progressbar" aria-valuenow={Math.round(part * 100)} aria-valuemin="0" aria-valuemax="100" aria-label={t('job.progressAria')}>
				<span style:width="{Math.round(part * 1000) / 10}%"></span>
			</div>
		{/if}
		<div class="times">
			{#if rest}<p class="rest">{rest}</p>{/if}
			<p>{t('job.elapsed', { time: formatDuration(burn.job?.elapsed_seconds ?? null) })}</p>
			{#if layer}<p>{t('burn.layer', { layer: layerLabel(layer) })}</p>{/if}
		</div>

		{#if why}<p class="notice danger">{why}</p>{/if}
		<HowItCameOut {burn} {off} large {onKept} {onTestGrid} />

		<div class="buttons">
			{#if over}
				{#if burn.outcome === 'done' && gridRun.id !== null && gridRun.phase === 'burned'}
					<!-- The next step of a test grid; this screen lies over the one in the tab. -->
					<button
						class="btn primary"
						onclick={() => {
							onClose();
							gridRun.read();
						}}>{t('job.grid.read')}</button
					>
					<button class="btn" onclick={onClose}>{t('burn.close')}</button>
				{:else}
					<button class="btn primary" onclick={onClose}>{t('burn.close')}</button>
				{/if}
			{:else}
				<!-- The one that cannot be undone first, the one a thumb ends at last. -->
				<button class="btn danger stop" disabled={!canStop} title={off ?? t('transport.stop.now', { key: STOP_KEY })} onclick={onStop}>
					{online ? t('transport.stop') : t('transport.stop.onMachine')}
				</button>
				{#if phase === 'paused'}
					<button class="btn primary" disabled={!canResume} title={off ?? t('transport.resume.title')} onclick={onResume}>{t('transport.resume')}</button>
				{:else}
					<button class="btn" disabled={!canPause} title={off ?? (jobBusy(phase) ? t('transport.pause.title') : t('transport.pause.nothing'))} onclick={onPause}>{t('transport.pause')}</button>
				{/if}
			{/if}
		</div>

		<div class="notes">
			{#if !over}
				<!-- A tablet has no pointer to read a tooltip with. -->
				{#if !online}
					<p class="help">{t('transport.noServer.stop')}</p>
				{:else if off}
					<p class="help">{off}</p>
				{/if}
				{#if !live && heardAt}
					<p class="help">{t('job.lastKnown.ago', { ago: i18n.ago(heardAt) })}</p>
				{/if}
				<p class="help">{phaseBody(phase)}</p>
				{#if figures.estimated}<p class="help">{t('burn.estimated')}</p>{/if}
				<button class="link" onclick={onClose}>{t('burn.close')}</button>
			{:else if burn.outcome === 'over'}
				<p class="help">{t('burn.over.body')}</p>
			{/if}
		</div>
	</div>
</section>

<style>
	.burn-screen {
		position: absolute;
		inset: 0;
		z-index: 60;
		display: grid;
		grid-template-columns: minmax(0, 1fr) clamp(300px, 34%, 420px);
		background: var(--surface-0);
		outline: none;
	}
	.picture {
		display: grid;
		place-items: center;
		min-width: 0;
		min-height: 0;
		padding: var(--space-6);
	}
	.picture svg {
		width: 100%;
		height: 100%;
		min-height: 0;
		background: var(--bed);
		border: 1px solid var(--line);
		border-radius: var(--radius-card);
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
	.head {
		stroke: var(--accent);
		stroke-width: 18px;
		stroke-linecap: round;
		vector-effect: non-scaling-stroke;
	}
	.side {
		display: flex;
		flex-direction: column;
		gap: var(--space-4);
		min-height: 0;
		overflow-y: auto;
		padding: var(--space-6);
		background: var(--surface-1);
		border-left: 1px solid var(--line);
	}
	h2 {
		margin: 0;
		font-size: var(--text-xl);
		font-weight: 600;
		color: var(--accent);
	}
	.paused h2 {
		color: var(--warn);
	}
	.stale h2 {
		color: var(--text-2);
		font-size: var(--text-lg);
	}
	p {
		margin: 0;
	}
	.name {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		color: var(--text-2);
	}
	/* Read from the other side of the machine. */
	.percent {
		font-size: var(--text-far);
		line-height: 1;
		letter-spacing: -0.04em;
		font-variant-numeric: tabular-nums;
	}
	.stale .percent {
		color: var(--text-2);
	}
	.bar {
		flex: none;
		height: 14px;
		overflow: hidden;
		border-radius: var(--radius-dot);
		background: var(--surface-2);
	}
	.bar span {
		display: block;
		height: 100%;
		border-radius: var(--radius-dot);
		background: var(--accent);
		transition: width var(--transition);
	}
	.paused .bar span {
		background: var(--warn-solid);
	}
	.stale .bar span {
		background: var(--text-2);
	}
	.times {
		display: grid;
		gap: var(--space-1);
		color: var(--text-2);
	}
	.rest {
		font-size: var(--text-xl);
		color: var(--text-1);
	}
	.buttons {
		display: flex;
		gap: var(--space-6);
		margin-top: auto;
		/* On a phone on its side the figures scroll and the buttons stay. */
		position: sticky;
		bottom: 0;
		background: var(--surface-1);
	}
	.buttons .btn {
		flex: 1;
		min-height: 72px;
		justify-content: center;
		font-size: var(--text-lg);
	}
	/* Filled, as in the top bar while something burns. */
	.stop:not(:disabled) {
		background: var(--danger-solid);
		border-color: var(--danger-solid);
		color: var(--on-color);
	}
	.notes {
		display: grid;
		gap: var(--space-2);
		justify-items: start;
	}
	@media (max-height: 520px) {
		.side {
			gap: var(--space-2);
			padding-block: var(--space-2);
		}
		.buttons .btn {
			min-height: 56px;
		}
	}
	/* Standing up: the picture above, the figures and the buttons under it. */
	@media (max-width: 899px) and (orientation: portrait) {
		.burn-screen {
			grid-template-columns: minmax(0, 1fr);
			grid-template-rows: minmax(0, 1fr) auto;
		}
		.picture {
			padding: var(--space-3);
		}
		.side {
			max-height: 62vh;
			gap: var(--space-3);
			padding: var(--space-4);
			border-left: 0;
			border-top: 1px solid var(--line);
		}
	}
</style>
