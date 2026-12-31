<script lang="ts">
	/**
	 * "Use on a tablet": one switch, and a QR code with the address and the access code.
	 *
	 * Only on the computer OpenKerf runs on (`lets_in` in the capabilities). Before this
	 * somebody had to start OpenKerf from a Terminal, look up the address and type 32
	 * characters that were others after every start.
	 */
	import Dialog from './Dialog.svelte';
	import Notice from './Notice.svelte';
	import { access, qrPath, type Access } from '$lib/access';
	import { t } from '$lib/i18n/index.svelte';
	import { noAnswer } from '$lib/i18n/core.ts';

	let { open = $bindable() }: { open: boolean } = $props();

	let now = $state<Access | null>(null);
	let trouble = $state<string | null>(null);
	let busy = $state(false);
	let renewed = $state(false);

	/** Which question is the last one: an older answer comes too late to count. */
	let turn = 0;
	/** The trouble is that nobody answers; asking on is how it goes away. */
	let lost = false;

	async function ask(path = '', init?: { method: string; body?: object }) {
		const mine = ++turn;
		try {
			const answer = await access(path, init);
			if (mine === turn) {
				now = answer;
				trouble = null;
			}
			return true;
		} catch (error) {
			if (mine === turn) {
				lost = error instanceof TypeError;
				trouble = lost ? noAnswer(error) : (error as Error).message;
			}
			return false;
		}
	}

	async function change(path: string, init: { method: string; body?: object }) {
		busy = true;
		renewed = false;
		const done = await ask(path, init);
		busy = false;
		return done;
	}
	const letIn = (on: boolean) => change('', { method: 'PUT', body: { open: on } });
	async function renew() {
		renewed = await change('/code', { method: 'POST' });
	}

	// Read when it opens, and along with the network while it is open. Not over a refusal
	// that somebody is still reading, and not through a button that is at work.
	$effect(() => {
		if (!open) return;
		renewed = false;
		void ask();
		const beat = setInterval(() => {
			if ((!trouble || lost) && !busy) void ask();
		}, 4000);
		return () => clearInterval(beat);
	});

	let side = $derived((now?.qr?.length ?? 0) + 8);
</script>

<Dialog title={t('tablet.title')} bind:open size="m">
	<div class="body">
		{#if trouble}<Notice tone="danger" live>{trouble}</Notice>{/if}

		{#if now?.open && now.qr}
			<div class="way">
				<svg class="qr" viewBox="0 0 {side} {side}" role="img" aria-label={t('tablet.qr')} shape-rendering="crispEdges">
					<rect width={side} height={side} fill="#fff" />
					<path d={qrPath(now.qr)} fill="#000" />
				</svg>
				<div class="words">
					<p class="lead">{t('tablet.scan')}</p>
					<dl>
						<dt>{t('tablet.address')}</dt>
						<dd class="mono">{now.url}</dd>
						<dt>{t('job.token.label')}</dt>
						<dd class="mono code">{now.code}</dd>
					</dl>
					<p class="help">{t('tablet.byHand')}</p>
				</div>
			</div>
			{#if renewed}<Notice tone="ok" live>{t('tablet.renewed')}</Notice>{/if}
			<p class="help">{t('tablet.care')} {t('tablet.look')} {t('tablet.stays')}</p>
		{:else if now?.wanted}
			<Notice tone="warn" live>{now.taken ? t('api.access.taken', { port: location.port }) : t('tablet.noNetwork')}</Notice>
		{:else if now}
			<p>{t('tablet.what')}</p>
			<p class="help">{t('tablet.care')} {t('tablet.look')}</p>
		{/if}
	</div>

	{#snippet footer()}
		{#if now?.wanted}
			{#if now.open}<button class="btn" disabled={busy} title={busy ? t('reason.busy') : undefined} onclick={renew}>{t('tablet.renew')}</button>{/if}
			{#if !now.fixed}<button class="btn" disabled={busy} title={busy ? t('reason.busy') : undefined} onclick={() => letIn(false)}>{t('tablet.close')}</button>{/if}
			<button class="btn primary" onclick={() => (open = false)}>{t('common.close')}</button>
		{:else}
			<button class="btn" onclick={() => (open = false)}>{t('common.cancel')}</button>
			<button class="btn primary" disabled={!now || busy} title={!now || busy ? t('reason.busy') : undefined} onclick={() => letIn(true)}>{t('tablet.open')}</button>
		{/if}
	{/snippet}
</Dialog>

<style>
	.body {
		display: grid;
		gap: var(--space-4);
		min-width: 0;
	}
	p {
		margin: 0;
	}
	.way {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: var(--space-4) var(--space-6);
	}
	/* Black on white whatever the colours of the app: a camera reads it. */
	.qr {
		flex: none;
		width: 220px;
		height: 220px;
		border: 1px solid var(--line);
		border-radius: var(--radius-field);
	}
	.words {
		flex: 1 1 240px;
		min-width: 0;
		display: grid;
		gap: var(--space-3);
	}
	.lead {
		font-weight: 500;
	}
	dl {
		display: grid;
		gap: var(--space-1);
		margin: 0;
	}
	dt {
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	dd {
		margin: 0 0 var(--space-2);
		overflow-wrap: anywhere;
		user-select: all;
	}
	.code {
		font-size: var(--text-lg);
	}
</style>
