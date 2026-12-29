<script lang="ts">
	import {
		connectionWarning,
		formatDuration,
		machineConnection,
		formatMm,
		panelJob,
		pastEstimate,
		progressFromEstimate,
		remainingSeconds,
		totalSeconds,
		type Device,
		type Job,
		type MachineState
	} from '$lib/api';

	import type { Controller } from '$lib/control.svelte';
	import { connection } from '$lib/connection.svelte';
	import { t } from '$lib/i18n/index.svelte';
	import ConnectionCard from './ConnectionCard.svelte';
	import Notice from './Message.svelte';

	let {
		device,
		machineState,
		job,
		connected,
		control,
		edits = null,
		pointerMm = null,
		elementCount = null,
		actions = true
	}: {
		device: Device | null;
		machineState: MachineState;
		job: Job | null;
		connected: boolean;
		control: Controller;
		/** Refused edits ride along with the machine's complaints: see Message.svelte. */
		edits?: { error: string | null } | null;
		/** Pointer position on the bed; sits beside the machine position. */
		pointerMm?: { x: number; y: number } | null;
		/**
		 * How many elements the document holds.
		 *
		 * It used to be a `Design · 6 elements` row heading the Edit tab and the
		 * Layers tab, above the card that is the tab. It headed nothing and it pushed
		 * that card down. The count is a fact about the whole document, like the
		 * position and the time beside it, so it belongs on the one strip that is
		 * there on every tab.
		 *
		 * `null` while the design has not been read yet (`design.loaded`): a count is
		 * a statement of fact, and "0 elements" over a document still on its way is a
		 * wrong one. Then the strip shows no count at all.
		 */
		elementCount?: number | null;
		/** Does this bar carry the pause and stop buttons? Not on a tablet: there
		 *  the machine controls are in the top bar, and two places for the same stop
		 *  makes it unclear at the deciding moment which one is the real one. At 768
		 *  the bar also overflowed and the stop button fell off the screen. */
		actions?: boolean;
	} = $props();

	// Stopping used to live only in the Job tab. Anybody designing while the
	// machine was burning had no stop on screen — and that is exactly the moment
	// you need it. Hence here, always visible as soon as something is running or in
	// the queue.
	// A paused job counts too: on Lihuiyu that has `running === false` and so
	// disappeared from this bar — precisely when you are looking for resume.
	let busy = $derived(Boolean(job) || (device?.spooler.queue_length ?? 0) > 0);

	let mm = $derived(device?.position.mm ?? null);

	// Pausing and stopping moved to the top bar (see the comment further down), and
	// the three derivations that fed the buttons here stayed behind — a fourth answer
	// to "may I pause now" that no template read. `transportAllowed` in `$lib/api` is
	// the one that counts.
	let remaining = $derived(remainingSeconds(job));
	// From the same source as `remaining` — that is the whole fix for gap B1. With
	// `job.estimate_seconds` here the bar read "0:00 left of 13:45:04": a remainder
	// from the clock beside a total from the burn model.
	let total = $derived(totalSeconds(job));
	let percent = $derived(job?.progress !== null && job?.progress !== undefined
		? Math.round(job.progress * 100)
		: null);
	// A Ruida's figures are a clock against the plan's estimate; they say so.
	let estimated = $derived(progressFromEstimate(job));
	let outrun = $derived(pastEstimate(job));

	let link = $derived(machineConnection(device, connected));
	let fresh = $derived(link === 'connected');
	let unknown = $derived(link === 'unknown');
	// A line that works and loses our answers anyway: another program on the same
	// controller (`connectionWarning`). Said, not suffered — the bar alone used to
	// stay "Connected" while the head's position quietly stopped coming in.
	let waarschuwing = $derived(connectionWarning(device, connected));
	let verbindingstekst = $derived(
		link === 'offline' ? t('status.machine.unknown')
			: link === 'unplugged' ? t('status.machine.notConnected')
				: unknown ? t('status.machine.connectionUnknown')
					: waarschuwing ? t('status.machine.connectedShared')
						: t('status.machine.connected')
	);
	// Keep controller connection actions independent of the local job status.
	let hangt = $derived(device?.connection?.state === 'connected');
	let kanVerbinden = $derived(
		connected &&
			Boolean(
				hangt
					? control.capabilities?.connection?.disconnect
					: control.capabilities?.connection?.connect
			)
	);
	let zekerVerbreken = $state(false);

	let verbindingsuitleg = $derived(
		unknown
			? t('status.machine.connectionUnknown.hint')
			: undefined
	);
</script>

<ConnectionCard burns={Boolean(job?.running) || panelJob(device, job) === 'burning'} />

<!-- Gap E2. The socket is back, the bar is green again, but it is a different
     engine from the one this page knows: the element tree on the other side is
     empty. Do not reload by ourselves — that throws work away without anybody
     asking — but do not keep quiet about it either, because everything you do
     after this is about a document that no longer exists over there. -->
{#if connection.restarted}
	<div class="restarted" role="alert">
		<div class="text">
			<strong>{t('status.restart.title')}</strong>
			<p>
				{t('status.restart.body')}
			</p>
		</div>
		<button class="btn primary" onclick={() => location.reload()}>{t('status.restart.reload')}</button>
	</div>
{/if}
<!-- The same band as the restart above, and never both at once: after a restart
     everything this page knows is stale anyway. -->
{#if waarschuwing && !connection.restarted}
	<div class="restarted secondclient" role="status" aria-live="polite">
		<div class="text">
			{#if waarschuwing.title}<strong>{waarschuwing.title}</strong>{/if}
			<p>{waarschuwing.body}</p>
			{#if waarschuwing.ack}<p class="ack">{waarschuwing.ack}</p>{/if}
		</div>
	</div>
{/if}
<!-- Errors from write actions are not really at home here, but this is the only
     component that runs along on every tab. Without it a failed import landed in
     a panel you did not have open at that moment — and a refused edit landed in the
     design panel, which is just as easy not to be looking at. -->
<Notice {control} {edits} />

<!-- Words in the interface face, values in mono: the bar used to be mono from end to
     end, so "Connect" and "Server connected" read as data. Only the coordinates, the
     count and the clock are set as figures now. -->
<footer class="statusbar">
	<!-- Two positions side by side: where the head is, and where your pointer is.
	     Without the distinction one reads as the other. -->
	<span class="what">{t('status.head')}</span>
	<span class="mono" class:stale={!fresh}>X <b>{formatMm(mm?.[0])}</b></span>
	<span class="mono" class:stale={!fresh}>Y <b>{formatMm(mm?.[1])}</b> mm</span>
	{#if !fresh}
		<!-- One word, but it is the difference between "the head is there" and "the
		     head was there when we last saw it". The figures beside it go muted and
		     slanted rather than faded: a position from before the silence has to stay
		     readable (4.5:1), it just must not read as fact. -->
		<span class="what">{t('status.lastSeen')}</span>
	{/if}
	<span class="sep pointerpart" aria-hidden="true"></span>
	<span class="what pointerpart">{t('status.mouse')}</span>
	<span class="pointer pointerpart mono">
		{#if pointerMm}
			<b>{formatMm(pointerMm.x)}</b>, <b>{formatMm(pointerMm.y)}</b> mm
		{:else}
			—
		{/if}
	</span>
	<!-- No word in front of it: "6 elements" says what it is, and the word in front
	     of it was exactly the "Design" heading that headed nothing. It stays on a
	     tablet, where the pointer position goes: the count is one short token against
	     the pointer's two, and the count is a fact about the document that used to be
	     on the Edit and Layers tabs — it moved here, it did not leave the screen. -->
	{#if elementCount !== null}
		<span class="sep docpart" aria-hidden="true"></span>
		<span class="docpart figures">{t('panel.elements', { n: elementCount })}</span>
	{/if}
	<span class="sep" aria-hidden="true"></span>
	<!-- During a job "how much longer" is the only number that counts; the total
	     estimate was there, but you had to subtract it from the clock yourself. -->
	<span class="time figures">
		{#if job && outrun}
			{#if percent !== null}<b class="pct mono">{percent}%</b>{/if}
			{t('status.pastEstimate', { total: formatDuration(total) })}
		{:else if job && remaining !== null}
			{#if percent !== null}<b class="pct mono">{percent}%</b>{/if}
			<!-- Two whole messages instead of one sentence with a styled tail: the
			     emphasis survives (how long is left is the number that counts) and
			     neither half is a fragment a translator cannot place. -->
			{estimated
				? t('status.remaining.estimated', { remaining: formatDuration(remaining) })
				: t('status.remaining', { remaining: formatDuration(remaining) })}
			<span class="of"
				>{estimated
					? t('status.total.estimated', { total: formatDuration(total) })
					: t('status.total', { total: formatDuration(total) })}</span
			>
		{:else if job}
			{t('status.estimated', { total: formatDuration(total) })}
		{:else}
			{panelJob(device, job) ? t('status.panelJob') : t('status.noJob')}
		{/if}
	</span>
	<span class="sep" aria-hidden="true"></span>
	<!-- The user's language, not the protocol's: whoever reads this wants to know
	     whether the laser is listening, not whether a socket is open. -->
	<span
		class:offline={!connected}
		class:onthecht={link === 'unplugged' || Boolean(waarschuwing)}
		class:afwachtend={Boolean(verbindingsuitleg)}
		title={verbindingsuitleg ?? waarschuwing?.body}
	>
		{verbindingstekst}
	</span>
	{#if kanVerbinden}
		{#if zekerVerbreken}
			<span class="verbreek-ask">
				{t('status.disconnect.ask')}
				<!-- The shared ask row (`.ask-actions` in tokens.css). It stood the other way
				     round — the verb that pulls the plug on the left and *Leave it* on the
				     right — which is the reverse of every other question in the app. -->
				<span class="ask-actions">
					<button class="btn mini verbind" onclick={() => (zekerVerbreken = false)}>{t('status.disconnect.keep')}</button>
					<button
						class="btn mini danger verbind"
						disabled={control.busy === 'disconnect'}
						title={control.busy === 'disconnect' ? t('reason.busy') : undefined}
						onclick={() => {
							zekerVerbreken = false;
							control.disconnect();
						}}
					>{t('status.disconnect')}</button>
				</span>
			</span>
		{:else}
			<!-- Connect is a plain small button. Disconnect is a ghost: it stays reachable
			     while a job burns — the connection is yours to release — but it must not
			     sit there as the most tempting thing in the bar. -->
			<button
				class="btn mini verbind"
				class:ghost={hangt}
				disabled={control.needsToken || control.busy === 'connect' || control.busy === 'disconnect'}
				title={control.needsToken
					? t('reason.needsToken')
					: hangt
						? t('status.disconnect.title')
						: t('status.connect.title')}
				onclick={() => (hangt ? (zekerVerbreken = true) : control.connect())}
			>
				{control.busy === 'connect'
					? t('status.connect.busy')
					: control.busy === 'disconnect'
						? t('status.disconnect.busy')
						: hangt
							? t('status.disconnect')
							: t('status.connect')}
			</button>
		{/if}
	{/if}
	<!--
		Pause and stop used to be here. They have gone to the top bar, where start
		and stop already were: the transport belongs together, and three bars each
		holding a part of it is exactly the scattering the complaint was about. What
		the status bar keeps is the progress, and that belongs here — it holds for the
		whole app, on every tab.
	-->
	<!-- The line to OpenKerf itself. The machine state used to be here, and that is
	     already on the left of this bar *and* in the top bar. -->
	<span
		class="right"
		class:offline={!connected}
		title={connected ? t('status.openkerf.live.title') : t('status.openkerf.away.title')}
	>
		{connected ? t('status.openkerf.live') : t('status.openkerf.away')}
	</span>
</footer>

<style>
	/* Above the status bar, across the full width: this is about the whole page and
	   not about one panel. Not centred at the top — the connection card is already
	   there, and two cards on top of each other is not a message.

	   In the page's column and not over it: the body is a flex column (work area, then
	   this, then the bar), so the band takes its own height and the work area gives it
	   up. It used to be fixed over the bottom of the page, and a second client on the
	   controller — a warning that stays as long as the other program does — then lay
	   across the canvas's zoom bar and the foot of the panel, with nothing to dismiss it
	   by (handbook shot 54). */
	.restarted {
		flex: none;
		display: flex;
		align-items: center;
		gap: var(--space-4);
		padding: var(--space-2) var(--space-4);
		border-top: 1px solid var(--warn-edge);
		background: var(--warn-tint);
		font-size: var(--text-xs);
		color: var(--text-1);
	}
	.restarted .text { min-width: 0; }
	.restarted strong { display: block; font-size: var(--text-sm); }
	.restarted p { margin: 0; color: var(--text-1); }
	.restarted .ack { color: var(--text-2); }
	/* The shared primary; this gets touched on a tablet beside the machine too, so it
	   keeps the 44px it always had. */
	.restarted .btn {
		flex: none;
		margin-left: auto;
		min-height: max(44px, var(--target-min));
	}
	.what {
		color: var(--text-2);
	}
	/* Fixed width: otherwise the whole bar jumps along with every pointer move. */
	.pointer { display: inline-block; min-width: 13ch; }
	/* On a tablet you do not draw, so the pointer position is not information — and
	   the control buttons do need the room: without this the bar broke over two
	   lines as soon as a job was running. */
	@media (max-width: 1199px) {
		.pointerpart { display: none; }
	}
	/* Below 900 px the head position, the job's figures, the machine link and the
	   server state no longer fit one line: at 800 the server state stood 86 px past
	   the edge of the screen. The bar takes a second line rather than hide any of
	   them — each is a fact you may need at the machine. */
	@media (max-width: 899px) {
		.statusbar {
			flex-wrap: wrap;
			row-gap: 0;
			column-gap: var(--space-3);
		}
		.statusbar .sep { display: none; }
	}
	.statusbar > span { white-space: nowrap; }

	.statusbar {
		/* Fixed height on the desktop; on touch the buttons grow to 44px and then the
		   bar has to give way instead of letting them stick out. */
		min-height: var(--statusbar-height);
		flex: none;
		display: flex;
		align-items: center;
		gap: var(--space-4);
		padding: 0 var(--space-3);
		background: var(--surface-1);
		border-top: 1px solid var(--line);
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	/* Words with a number inside them ("6 elements", "4:12 left") stay in the
	   interface face, with figures of one width so the line does not jitter as they
	   count. */
	.figures { font-variant-numeric: tabular-nums; }
	.offline { color: var(--danger); }
	/* Not red: the server is fine, there is simply no machine attached. Red would
	   equate this with a fault, and then nobody believes the red that does
	   matter. */
	.onthecht { color: var(--warn); }
	/* The shared small button, flattened to the bar on a desk (the bar is 28px) and
	   back on the 44px floor beside the machine. */
	.verbind {
		min-height: max(22px, var(--target-min));
		padding-block: 0;
		margin-left: var(--space-1);
	}
	.verbreek-ask {
		display: inline-flex;
		align-items: center;
		gap: var(--space-1);
		margin-left: var(--space-1);
		color: var(--text-1);
	}
	/* The bar is one line of small type; the row keeps its order and its alignment from
	   tokens.css and only its gap is the bar's own. */
	.verbreek-ask .ask-actions { gap: var(--space-1); }

	/* Not yet connected is neither a fault nor a promise. The same muted tone as
	   the rest of the bar, with an underline saying there is an explanation behind
	   it. Yellow would raise an alarm here about something entirely normal just
	   after the wizard. */
	.afwachtend {
		color: var(--text-2);
		text-decoration: underline dotted;
		text-underline-offset: 3px;
	}
	b {
		color: var(--text-1);
		font-weight: 400;
	}
	/* Positions from before the silence: readable, but no longer as fact. Muted and
	   slanted, with "last seen" beside them — never faded below 4.5:1 (--text-2 on the
	   bar measures 5.9:1). */
	.stale,
	.stale b {
		color: var(--text-2);
		font-style: italic;
	}
	.sep {
		width: 1px;
		height: 14px;
		background: var(--line);
	}
	/* The progress in figures: percentage bold, remaining bold, total muted —
	   three numbers side by side otherwise read as one mush. */
	.time { white-space: nowrap; }
	.pct { margin-right: var(--space-2); }
	.of { color: var(--text-2); }

	.right {
		margin-left: auto;
		display: flex;
		align-items: center;
		gap: var(--space-2);
		color: var(--text-1);
	}
</style>
