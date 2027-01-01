<script lang="ts">
	import '$lib/tokens.css';
	import { page } from '$app/stores';
	import { afterNavigate, goto } from '$app/navigation';
	import { codeIn } from '$lib/access';
	import Welcome from '$components/Welcome.svelte';
	import { i18n, t } from '$lib/i18n/index.svelte';

	let { children } = $props();

	// The access code out of the QR code is kept by now (+layout.ts). The router still has
	// the address it came with, and would write the code back into the bar.
	afterNavigate(({ to }) => {
		if (to && codeIn(to.url.hash))
			void goto(to.url.pathname + to.url.search, { replaceState: true, keepFocus: true, noScroll: true });
	});

	/**
	 * The document's language follows the interface.
	 *
	 * `app.html` ships `lang="en"` because English is the source language and the
	 * static build has no idea who will open it. The moment the client knows
	 * better — a stored choice, or the browser's preference — this puts it right.
	 * It matters: screen readers pick their voice from this attribute, and the
	 * browser hyphenates by it. A page claiming English while showing Dutch is
	 * read out as gibberish.
	 */
	$effect(() => {
		document.documentElement.lang = i18n.language;
	});

	/**
	 * The cold start has a screen of its own.
	 *
	 * MeerK40t boots with an invented default device, so that the kernel always has
	 * something to talk to. Without the gate below, OpenKerf opened on a work area that
	 * reported "lihuiyu-device — Ready — Connected to the laser" to somebody who had never
	 * set up a machine, and there was no route to /setup anywhere. Anybody who does not
	 * type the wizard into the address bar does not find it. Hence: no configured machine,
	 * then this screen first.
	 *
	 * The gate lives in the root layout and not on the work area page, because it covers
	 * *all* routes except the wizard itself.
	 */
	type Machine = { path: string; label: string; configured?: boolean };

	let gateState = $state<'unknown' | 'needed' | 'ready'>('unknown');
	// Looking around is a choice for this session, not for good: starting up next time
	// should begin at the question again.
	let lookingAround = $state(false);

	let inWizard = $derived($page.url.pathname.startsWith('/setup'));

	/**
	 * The wizard changes the answer, so ask again after the wizard.
	 *
	 * This was the bug the owner found: anybody starting on the work area gets `gateState =
	 * 'needed'` here, goes into the wizard, creates their machine and clicks "To the work
	 * area" — and lands on the welcome gate again, because that `gateState` from before the
	 * wizard was still there. Only a manual refresh helped, and that is precisely the
	 * action this gate is supposed to save.
	 *
	 * Not a `$state`: this flag must not set the effect going again by itself. It only
	 * changes along with the route, and the effect already hangs off that through
	 * `inWizard`.
	 */
	let askAgain = false;

	/**
	 * Backspace is "previous page" in some browsers. Measured in WebKit, the engine of Safari:
	 * pressed in the material library, outside a field, it left OpenKerf altogether.
	 */
	function stayHere(event: KeyboardEvent) {
		const typing = (event.target as Element | null)?.closest?.(
			'input:not([type="checkbox"], [type="radio"], [type="range"]), textarea, [contenteditable="true"]'
		);
		if (event.key === 'Backspace' && !typing) event.preventDefault();
	}

	$effect(() => {
		if (inWizard) {
			// Whatever happens here — creating, deleting, renaming — on return the answer
			// from a moment ago is worth nothing.
			askAgain = true;
			return;
		}
		if (gateState !== 'unknown' && !askAgain) return;
		askAgain = false;
		(async () => {
			try {
				const response = await fetch('/api/machines');
				if (!response.ok) return (gateState = 'ready');
				const machines: Machine[] = await response.json();
				// An older server does not know `configured`. Then better to let everybody
				// through than to strand them on a welcome screen.
				const knows = machines.some((m) => 'configured' in m);
				gateState = knows && !machines.some((m) => m.configured) ? 'needed' : 'ready';
			} catch {
				gateState = 'ready';
			}
		})();
	});
</script>

<svelte:window onkeydown={stayHere} />

<!-- Since v3.3 the fonts come from the build itself (@font-face in tokens.css, six woff2
     files totalling 128 KB). The link to fonts.googleapis.com that used to be here added
     nothing to that and was the app's *only* external request; without a network it
     produced ERR_FAILED in the console. -->

{#if inWizard || lookingAround || gateState === 'ready'}
	{@render children()}
{:else if gateState === 'needed'}
	<Welcome onrondkijken={() => (lookingAround = true)} />
{:else}
	<!-- As long as `gateState` is unknown we do not draw the work area: that would flash up
	     with the message that the laser is ready. But an entirely blank page cannot be
	     told apart from a broken screen, and on a slow server "one moment" took
	     noticeably longer than a moment. So this line only appears after 400 ms: if the
	     server is fast you never see it; if it is slow, it says what we are waiting
	     for. -->
	<p class="waiting" role="status">{t('layout.lookingForMachine')}</p>
{/if}

<style>
	:global(body) {
		display: flex;
		flex-direction: column;
		overflow: hidden;
	}
	.waiting {
		flex: 1;
		display: grid;
		place-items: center;
		margin: 0;
		color: var(--text-2);
		background: var(--surface-0);
		/* Delayed on screen: a fast server should not flash text up here, a slow one has
		   to account for itself. */
		opacity: 0;
		/* Duration and timing written out separately: --transition is "150ms ease-out",
		   so in an animation shorthand it produces a second timing function and the whole
		   rule is dropped as invalid. Measured: opacity stayed 0. The 400 ms wait is
		   twice the panel duration, so it stays a token too. */
		animation: opdoemen var(--duration) var(--ease) forwards;
		animation-delay: calc(var(--duration-panel) * 2);
	}
	@keyframes opdoemen {
		to {
			opacity: 1;
		}
	}
	/* Anybody who switches motion off gets the line at once: it is a message, not
	   decoration, and must not disappear entirely. */
	@media (prefers-reduced-motion: reduce) {
		.waiting {
			opacity: 1;
			animation: none;
		}
	}
</style>
