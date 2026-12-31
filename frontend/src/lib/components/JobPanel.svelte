<script lang="ts">
	// Closed by default: this is fault-finding gear, not daily fare.
	let showEvents = $state(false);
	import {
		formatDuration,
		isStalled,
		jobLabel,
		jobStatusLabel,
		progressIsLive,
		remainingSeconds,
		totalSeconds,
		type Device,
		type Job,
		type SignalEvent
	} from '$lib/api';
	import type { Controller } from '$lib/control.svelte';
	import type { TilingStore } from '$lib/tiling.svelte';
	import type { SeriesStore } from '$lib/series.svelte';
	import { isDesignSignal } from '$lib/design.svelte';
	import { t } from '$lib/i18n/index.svelte';
	import { connection } from '$lib/connection.svelte';
	import JobControls from './JobControls.svelte';
	import TileRun from './TileRun.svelte';
	import SeriesRun from './SeriesRun.svelte';
	import EmptyState from './EmptyState.svelte';

	let {
		device,
		tiling,
		series,
		events,
		control,
		activeJob,
		nothingBurns = false,
		designLoaded = true,
		sheetName = '',
		revision = 0,
		preflight = $bindable(),
		onJog,
		onHome,
		onUnlock,
		onLock,
		onFocus,
		onCutPath,
		colorFor,
		profile = null,
		selectedIds = [],
		sheetId = null,
		onSortLayers,
		onLayers,
		onTestGrid,
		onMaterial,
		onBurnScreen,
		onBringIn,
		onShow
	}: {
		device: Device | null;
		tiling: TilingStore;
		/**
		 * The list a series burns from, and the row the bed is pointing at.
		 *
		 * The same one instance `+page.svelte` builds beside `tiling` and hands to the
		 * Series window: the run block writes to it (burn, next, stop) and the window
		 * reads the answer, and a second store would be a second count of the plates.
		 */
		series: SeriesStore;
		events: SignalEvent[];
		control: Controller;
		activeJob: Job | null;
		/** Nothing on the bed that will burn — `burnsNothing` in `$lib/design.svelte`,
		 *  worked out once by the page so that this panel and the top bar cannot answer
		 *  the question differently. */
		nothingBurns?: boolean;
		/** Has the design been read? Travels the same road as `nothingBurns`; see
		 *  `designLoaded` in `JobControls`. */
		designLoaded?: boolean;
		/** The name of the sheet on the bed. The pre-flight fills the name the machine
		 *  will keep from it — see `JobControls`. */
		sheetName?: string;
		/** Revision of the drawing; the time estimate in the preflight follows it. */
		revision?: number;
		preflight: boolean;
		onJog?: (dxMm: number, dyMm: number) => void;
		/** `force` comes from the rotary question in the panel; it has to travel through
		 *  here, otherwise confirming does nothing and the API refuses again. */
		onHome?: (force?: boolean) => void;
		onUnlock?: () => void;
		/** Hold the motors again — the other half of the pair. */
		onLock?: () => void;
		onFocus?: (distanceMm: number) => void;
		/** Opening the cut-path window; the pre-flight is where you want it (gap S1). */
		onCutPath?: () => void;
		colorFor?: (operationId: string | null) => string;
		profile?: { has_z: number; has_autofocus: number } | null;
		/** What is picked on the canvas; print and cut takes its two marks from there. */
		selectedIds?: string[];
		/** These four go straight through to `JobControls`. */
		sheetId?: string | null;
		onSortLayers?: () => void;
		onLayers?: () => void;
		onTestGrid?: () => void;
		onMaterial?: () => void;
		onBurnScreen?: () => void;
		onBringIn?: () => void;
		onShow?: (ids: string[]) => void;
	} = $props();

	/** Not the signs that the drawing changed: those are for the canvas, not messages. */
	/** The whole of it, as it was written: a fault cut off after one line helps nobody. */
	const inFull = (args: unknown) =>
		(Array.isArray(args) ? args : [args])
			.map((one) => (typeof one === 'string' ? one : JSON.stringify(one)))
			.join('\n');
	let messages = $derived(events.filter((event) => !isDesignSignal(event.code)));
	let spooler = $derived(device?.spooler ?? null);
	let jobs = $derived(spooler?.jobs ?? []);
	/**
	 * The queue minus the job the controls are about.
	 *
	 * Since v5 that one sits at the top of the progress block, with the same bar,
	 * the same percentage and the same time remaining. Showing it here as well is
	 * the same number twice on one screen — and then the question is which of the
	 * two to believe as soon as they drift a poll apart.
	 */
	let waiting = $derived(jobs.filter((job) => job !== activeJob));
	/** Live, or the last thing we heard (`progressIsLive`): a remembered job does not
	 *  get the moving kerf line, because that line says "the laser is working now". */
	let reporting = $derived(progressIsLive(device, connection.online));
</script>

<TileRun {tiling} />
<!-- Above the ordinary controls, and only while a run is going: what is on the bed
     now is the thing you came to this panel for. `SeriesRun` decides that for itself
     off the run in the status payload, the same way `TileRun` does. -->
<SeriesRun {series} />
<JobControls {control} {device} {series} job={activeJob} {revision} {nothingBurns} {designLoaded} {sheetName} bind:preflight {onJog} {onHome} {onUnlock} {onLock} {onFocus} {onCutPath} {colorFor} {profile} {selectedIds} {tiling} {sheetId} {onSortLayers} {onLayers} {onTestGrid} {onMaterial} {onBurnScreen} {onBringIn} {onShow} />

<!-- Only when there is something to report. "Spooler — nothing in the queue"
     under a block that already says nothing is running says it twice. -->
{#if !connection.online || !spooler?.present || waiting.length}
<div class="section">
	<!-- "Spooler" is what the engine calls it. What it is to the user is the
	     queue. -->
	<h2 class="label-section queue-title">{t('queue.title')}</h2>
	<!-- Three kinds of emptiness, and they do not mean the same thing: we do not
	     know (no connection), the machine has no queue (protocol problem), or
	     nothing is lined up. One line "the queue is empty" for all three
	     reassured the user at moments when it should not have. -->
	{#if !connection.online}
		<p class="help">{t('queue.unknown')}</p>
	{:else if !spooler?.present}
		<p class="help">{t('queue.noQueue')}</p>
	{:else}
		<p class="help queue-count">{t('queue.after', { n: waiting.length })}</p>
		{#each waiting as job, i (i)}
			<!-- Only the job the controls are about can stall; the rest are simply
			     waiting their turn. Without that distinction every waiting job got
			     the paused look. -->
			{@const quiet = job === activeJob && isStalled(job)}
			<!-- Running or stalled: either way the job is on the machine now, and the
			     card may speak in figures. One name for the rule the four blocks below
			     read. -->
			{@const live = job.running || quiet}
			<!-- The state is a badge and, when paused, a tint: a stripe down one side
			     said the same in a way the eye reads as decoration. -->
			<article class="job" class:running={live} class:paused={quiet}>
				<header>
					<!-- "Spooler:3 items" is the engine's internal tally, not a name
					     (gap P4). The wording lives in api.ts, so the Job panel and the
					     status bar do not each keep their own detour. -->
					<span class="name" title={job.label}>{jobLabel(job)}</span>
					<!-- The engine says "running"/"queued"; this app speaks the user's
					     language. -->
					<span class="badge status" class:warn={quiet}
						>{quiet ? t('job.status.paused') : jobStatusLabel(job)}</span
					>
				</header>

				{#if live}
					<!-- "How much longer" is the only number someone standing next to
					     the machine wants; elapsed and total sit below it so the sum can
					     be checked. -->
					<p class="remaining">
						<span class="mono big">{formatDuration(remainingSeconds(job))}</span>
						<span class="rest-label">{t('queue.remaining')}</span>
					</p>
				{/if}

				<!-- Only while it runs. A job waiting its turn used to show a bar at 0 %,
				     "0%", "0 / 412 steps", "ELAPSED 0:00" and "PASSES 0 / 1" — 105 px and
				     five figures, of which the only one a waiting job can honestly give is
				     how long it will take. The pre-flight, for the same job before it
				     starts, shows exactly that one number. -->
				{#if live && job.progress !== null}
					<!-- Kerf line as progress: the outline "cuts" itself away. At 2px it
					     did not read as progress; now it carries the card. -->
					<svg class="progress" viewBox="0 0 100 6" preserveAspectRatio="none" aria-hidden="true">
						<line x1="0" y1="3" x2="100" y2="3" class="track" />
						<line
							x1="0"
							y1="3"
							x2={Math.max(0.01, job.progress * 100)}
							y2="3"
							class="fill job-progress"
							class:kerf-anim={job.running && reporting}
							class:stale={!reporting}
						/>
					</svg>
					<div class="figures mono">
						<span class="pct">{Math.round(job.progress * 100)}%</span>
						<span>{t('job.steps', { done: job.steps_done ?? '—', total: job.steps_total ?? '—' })}</span>
					</div>
				{/if}

				{#if live}
					<dl class="meta mono">
						<div><dt>{t('queue.elapsed')}</dt><dd>{formatDuration(job.elapsed_seconds)}</dd></div>
						<!-- From the same source as "remaining" above; see gap B1. Two
						     sources side by side gave "0:00 left" under "Total 13:45:04". -->
						<div><dt>{t('queue.total')}</dt><dd>{formatDuration(totalSeconds(job))}</dd></div>
						<div>
							<dt>{t('queue.passes')}</dt>
							<dd>{job.loops_executed ?? 0} / {job.loops ?? '∞'}</dd>
						</div>
					</dl>
				{:else}
					<!-- Waiting: the name, "In the queue" beside it, and how long it will
					     take. Elapsed and passes have nothing to say yet, and a bar at nought
					     under a job that has not begun reads as a job that is stuck. -->
					<dl class="meta mono one">
						<div><dt>{t('queue.total')}</dt><dd>{formatDuration(totalSeconds(job))}</dd></div>
					</dl>
				{/if}
			</article>
		{/each}
	{/if}
</div>
{/if}

<div class="section">
	<!-- This was "Engine signals" with raw codes: developer language in the place
	     a new user looks first. Now collapsed, and named after what it is
	     about. -->
	<details class="fold" bind:open={showEvents}>
		<summary>
			{t('queue.messages')}
			<span class="mono count">{messages.length ? messages.length : ''}</span>
		</summary>
		<!-- Shut, the fold is its title and nothing else, the way the folds in the Edit
		     tab are. It used to explain underneath, while closed, what it would contain
		     if it were open: 95 characters over 56.5 px, at 13 px where every other hint
		     in this column is 11 — the longest paragraph in the panel, about the block
		     you are least likely to want. Opened and empty it says both: that nothing has
		     come in, and what would come in if it did. -->
		{#if messages.length === 0}
			<EmptyState icon={false} title={t('queue.messages.none')} text={t('queue.messages.hint')} />
		{:else}
			<ul class="events mono">
				{#each messages.slice(0, 12) as event (event.time + event.code)}
					<li><span class="code">{event.code}</span><span class="args">{inFull(event.args)}</span></li>
				{/each}
			</ul>
		{/if}
	</details>
</div>

<style>
	.section {
		margin-top: var(--space-6);
	}
	.queue-title {
		margin-bottom: var(--space-2);
	}
	/* The fold's own face is the shared fold in tokens.css. Only the count stays: how
	   many messages there are, without opening. */
	.fold .count {
		margin-left: auto;
		color: var(--text-2);
	}
	.queue-count {
		margin-bottom: var(--space-2);
	}
	.job {
		border: 1px solid var(--line);
		border-radius: var(--radius-card);
		padding: var(--space-3);
	}
	.job + .job {
		margin-top: var(--space-2);
	}
	/* The job on the machine should not look like the ones waiting below it. Running,
	   it carries its kerf line and a raised edge; paused, the warning tint and edge with
	   the badge in the same tone. */
	.job.running {
		border-color: var(--text-2);
	}
	.job.paused {
		border-color: var(--warn-edge);
		background: var(--warn-tint);
	}
	.remaining {
		display: flex;
		align-items: baseline;
		gap: var(--space-2);
		margin: var(--space-2) 0 0;
	}
	.big {
		font-size: var(--text-xl);
		line-height: 1.1;
		color: var(--text-1);
	}
	.rest-label {
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	.figures .pct { color: var(--text-1); }
	.job header {
		display: flex;
		justify-content: space-between;
		gap: var(--space-2);
		align-items: baseline;
	}
	.name {
		font-weight: 600;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.status {
		flex: none;
	}
	.progress {
		width: 100%;
		height: 6px;
		margin: var(--space-2) 0 var(--space-1);
		overflow: visible;
	}
	.track {
		stroke: var(--line);
		stroke-width: 6;
		stroke-linecap: round;
		vector-effect: non-scaling-stroke;
	}
	.fill {
		stroke: var(--accent);
		stroke-width: 6;
		stroke-dasharray: 6 4;
		vector-effect: non-scaling-stroke;
	}
	/* Last known, not live: the line stands still in muted ink. */
	.fill.stale {
		stroke: var(--text-2);
	}
	.figures {
		display: flex;
		justify-content: space-between;
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	.meta {
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: var(--space-2);
		margin: var(--space-3) 0 0;
	}
	/* A caption over a figure, in the interface face; the figure is the value. */
	.meta dt {
		font-size: var(--text-xs);
		color: var(--text-2);
		font-family: var(--font-ui);
	}
	.meta dd {
		margin: var(--space-1) 0 0;
		font-size: var(--text-sm);
	}
	/* One figure does not want a third of the card's width. */
	.meta.one {
		grid-template-columns: 1fr;
		justify-items: start;
	}
	.events {
		list-style: none;
		margin: 0;
		padding: 0;
		font-size: var(--text-xs);
	}
	.events li {
		display: grid;
		padding: var(--space-1) 0;
		border-bottom: 1px solid var(--line);
	}
	.code {
		color: var(--text-1);
	}
	.args {
		color: var(--text-2);
		overflow-wrap: anywhere;
		white-space: pre-wrap;
		user-select: text;
	}
</style>
