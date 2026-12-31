<script lang="ts">
	import { page } from '$app/stores';
	import Logo from '$components/Logo.svelte';
	import Steps from '$components/Steps.svelte';
	import { t } from '$lib/i18n/index.svelte';

	let { children } = $props();

	// Every step is a route of its own, so the browser's back button works and a
	// refresh does not throw you back to step 1.
	// "Machines" used to be the first step here, but that is an overview of *all*
	// machines — a destination, not a step within one machine. Two levels in one row
	// of steps reads as a mistake, and it was one.
	const STEPS = [
		{ path: '/setup/kind', title: t('setup.step.kind') },
		{ path: '/setup/type', title: t('setup.step.model') },
		{ path: '/setup/name', title: t('setup.step.name') },
		{ path: '/setup/settings', title: t('setup.step.settings') },
		{ path: '/setup/done', title: t('setup.step.done') }
	];

	let current = $derived(STEPS.findIndex((s) => s.path === $page.url.pathname));

	// Steps with little on screen get a narrower card. Otherwise a 460px column sits
	// on the left of a 900px card with the right half empty — which reads as a page
	// something has fallen off.
	const SMAL = ['/setup/name', '/setup/done'];
	let narrow = $derived(SMAL.includes($page.url.pathname));
</script>

<header class="topbar">
	<div class="brand"><Logo />OpenKerf</div>
	<span class="crumb">{t('topbar.machine.setup')}</span>
	<div class="spacer"></div>
	<!-- One sentence, not "Back" glued to "to the work area": two halves only make a
	     sentence in languages that put the words in the same order. -->
	<a class="btn" href="/">{t('setup.backToWorkArea')}</a>
</header>

<main>
	{#if current >= 0}
	<nav class="where">
		<p class="help stepper">{t('setup.stepOf', { n: current + 1, total: STEPS.length })}</p>
		<Steps
			label={t('setup.progress')}
			now={current + 1}
			steps={STEPS.map((step, i) => ({
				name: step.title,
				href: i < current ? step.path : undefined
			}))}
		/>
	</nav>
	{/if}

	<!-- The steps sat as bare text in an empty window: at 1440 by 900 two thirds of the
	     screen was nothing. A card makes it a screen rather than a document. Inside it
	     a step uses `.card.inset` for a block of its own — never a second card. -->
	<div class="card sheetcard" class:narrow>
		{@render children()}
	</div>
</main>

<style>
	.topbar {
		height: var(--topbar-height);
		flex: none;
		display: flex;
		align-items: center;
		gap: var(--space-3);
		padding: 0 var(--space-3);
		background: var(--surface-1);
		border-bottom: 1px solid var(--line);
	}
	.brand {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		font-weight: 600;
		font-size: var(--text-md);
	}
	.crumb {
		color: var(--text-2);
	}
	.spacer {
		flex: 1;
	}
	main {
		flex: 1;
		overflow-y: auto;
		padding: var(--space-6);
		max-width: 900px;
		width: 100%;
		margin: 0 auto;
	}
	/* The card, and not the page: the steps above it stay where they were, or every
	   *Next* made them jump 170 px. */
	.sheetcard.narrow {
		max-width: 560px;
	}
	.sheetcard {
		box-shadow: var(--lift-1);
		padding: var(--space-6);
	}
	/* One height at every step, or the card below jumps once there is a link in the row. */
	.where {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: var(--space-2) var(--space-4);
		min-height: max(24px, var(--target-min));
		margin-bottom: var(--space-3);
	}
	.stepper {
		margin: 0;
	}
	/* Shared by all the steps — those are separate routes, so scoped styles per page
	   would repeat the same thing five times. Where things sit, not what they look like. */
	:global(.setup h1.title) {
		margin-bottom: var(--space-2);
	}
	:global(.setup .ask-actions) {
		margin-top: var(--space-6);
	}
</style>
