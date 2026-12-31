<script lang="ts">
	/**
	 * Does the laser answer? Asked once, at the end of the setup.
	 *
	 * The page said "ready" without one attempt to reach the machine, and a wrong address
	 * showed only at the first job. This is the same attempt OpenKerf makes when it starts:
	 * it reads and moves nothing. Only for a machine that is connected with a button; the
	 * others open their line when work goes to them, and then there is nothing to test.
	 */
	import { onMount } from 'svelte';
	import { apiError } from '$lib/i18n/core.ts';
	import { again, noAnswer, t } from '$lib/i18n/index.svelte';
	import Notice from './Notice.svelte';

	let {
		machine,
		address,
		change
	}: { machine: string; address: string; /** Where the address is changed. */ change: string } = $props();

	type Outcome = 'none' | 'asking' | 'answered' | 'silent' | 'refused';
	let outcome = $state<Outcome>('none');
	let refusal = $state('');

	/** Longer than the server waits for an answer (`RuidaLink.connect_seconds`). */
	const PATIENCE_MS = 12_000;

	async function ask() {
		outcome = 'asking';
		refusal = '';
		const token = localStorage.getItem('openkerf.token') ?? '';
		try {
			const response = await fetch('/api/machine/connect', {
				method: 'POST',
				headers: token ? { Authorization: `Bearer ${token}` } : {},
				signal: AbortSignal.timeout(PATIENCE_MS)
			});
			const body = await response.json().catch(() => null);
			if (!response.ok) {
				refusal = apiError(response, body?.detail);
				outcome = 'refused';
				return;
			}
			outcome = body?.state === 'connected' ? 'answered' : 'silent';
		} catch (e) {
			refusal = noAnswer(e);
			outcome = 'refused';
		}
	}

	onMount(async () => {
		try {
			const [status, able] = await Promise.all([
				fetch('/api/status').then((r) => (r.ok ? r.json() : null)),
				fetch('/api/capabilities').then((r) => (r.ok ? r.json() : null))
			]);
			// The attempt goes to the machine that is in use, and to no other.
			const device = (status?.devices ?? []).find((d: { active: boolean }) => d.active);
			if (device?.path !== machine || !able?.connection?.connect) return;
			if (device.connection?.state === 'connected') outcome = 'answered';
			else await ask();
		} catch {
			/* Without a server there is no answer to give; the page says that elsewhere. */
		}
	});
</script>

<div aria-live="polite">
	{#if outcome === 'asking'}
		<p class="asking"><span class="spin" aria-hidden="true"></span>{t('setup.test.asking', { address })}</p>
	{:else if outcome === 'answered'}
		<Notice tone="ok">{t('setup.test.answered', { address })}</Notice>
	{:else if outcome === 'silent' || outcome === 'refused'}
		<Notice tone="warn">
			<p class="what">{outcome === 'silent' ? t('setup.test.silent', { address }) : again(refusal)}</p>
			{#if outcome === 'silent'}<p class="what">{t('setup.test.silent.do')}</p>{/if}
			<div class="actions">
				<button class="btn" onclick={ask}>{t('setup.test.again')}</button>
				<a class="btn" href={change}>{t('setup.test.change')}</a>
			</div>
		</Notice>
	{/if}
</div>

<style>
	.asking {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		margin: 0;
		color: var(--text-2);
	}
	.spin {
		flex: none;
		width: 14px;
		height: 14px;
		border: 2px solid var(--line);
		border-top-color: var(--accent);
		border-radius: var(--radius-dot);
		animation: turn var(--duration-slow) linear infinite;
	}
	@keyframes turn {
		to { transform: rotate(1turn); }
	}
	@media (prefers-reduced-motion: reduce) {
		.spin { animation: none; }
	}
	.what { margin: 0 0 var(--space-1); }
	.actions {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-2);
		margin-top: var(--space-2);
	}
</style>
