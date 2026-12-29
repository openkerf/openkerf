<script lang="ts">
	/**
	 * A page in the panel: it takes the place of what the tab shows, and the bed stays in
	 * sight beside it.
	 *
	 * A page that adjusts something has two buttons at the bottom that never scroll away, and
	 * above them a line that says in words what the bed shows as a picture. A page without
	 * `apply` works at once and has only the way back.
	 *
	 * Escape and the arrow do what *Cancel* does. Enter in a field does what the main button
	 * does. `Dialog` listens to its own keys in the same way, and for the same reason: the
	 * page's shortcuts leave a field alone.
	 */
	import { tick, untrack, type Snippet } from 'svelte';
	import { again, t } from '$lib/i18n/index.svelte';
	import { firstField, keepFocus } from '$lib/first-field';
	import Icon from './Icon.svelte';

	let {
		title,
		onBack,
		apply,
		status = null,
		refusal = null,
		working = false,
		focusKey = null,
		children
	}: {
		title: string;
		onBack: () => void;
		apply?: {
			label: string;
			/** Why it cannot be done now. It stands above the button, not only in a tooltip. */
			off?: string | null;
			busy?: boolean;
			run: () => void;
		};
		/** What applying gives, in words. */
		status?: string | null;
		refusal?: string | null;
		/** The picture on the bed is on its way; said when it takes long enough to wonder. */
		working?: boolean;
		/** Another value puts the focus in the first field again. */
		focusKey?: unknown;
		children: Snippet;
	} = $props();

	let body = $state<HTMLElement | null>(null);
	let back = $state<HTMLElement | null>(null);
	let page = $state<HTMLElement | null>(null);

	$effect(() => {
		void focusKey;
		untrack(() => void tick().then(() => (firstField(body) ?? back)?.focus()));
	});

	$effect(() => {
		if (page) return keepFocus(page, () => firstField(body) ?? back);
	});

	const LONG_MS = 400;
	let slow = $state(false);
	$effect(() => {
		slow = false;
		if (!working) return;
		const timer = setTimeout(() => (slow = true), LONG_MS);
		return () => clearTimeout(timer);
	});

	function go() {
		if (apply && !apply.off && !apply.busy) apply.run();
	}

	function keys(event: KeyboardEvent) {
		if (event.isComposing) return;
		if (event.key === 'Escape') {
			event.stopPropagation();
			onBack();
		} else if (event.key === 'Enter' && apply) {
			const at = event.target as HTMLElement;
			if (!at.matches('input:not([type="search"], [type="checkbox"])')) return;
			event.preventDefault();
			go();
		}
	}
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<section class="page" aria-label={title} tabindex="-1" bind:this={page} onkeydown={keys}>
	<header>
		<button
			class="btn ghost icon"
			bind:this={back}
			aria-label={t('common.back')}
			title={t('common.back')}
			onclick={onBack}><Icon name="chevron-left" size={20} /></button
		>
		<h2>{title}</h2>
	</header>
	<div class="content" bind:this={body}>{@render children()}</div>
	{#if apply}
		<footer>
			<!-- Always there, so that a screen reader hears it change and the buttons stay put. -->
			<p class="help result" role="status">{refusal ? '' : (apply.off ?? (slow ? t('page.working') : status) ?? '')}</p>
			{#if refusal}<p class="refusal" role="alert">{again(refusal)}</p>{/if}
			<div class="ask-actions">
				<button class="btn" onclick={onBack}>{t('common.cancel')}</button>
				<button
					class="btn primary"
					disabled={Boolean(apply.off) || apply.busy}
					title={apply.off ?? (apply.busy ? t('reason.busy') : undefined)}
					onclick={go}>{apply.label}</button
				>
			</div>
		</footer>
	{/if}
</section>

<style>
	.page {
		flex: 1;
		min-height: 0;
		display: flex;
		flex-direction: column;
		outline: none;
	}
	header {
		flex: none;
		display: flex;
		align-items: center;
		gap: var(--space-1);
		padding: var(--space-2) var(--space-4) var(--space-2) var(--space-2);
	}
	h2 {
		margin: 0;
		font-size: var(--text-md);
		font-weight: 600;
	}
	.content {
		flex: 1;
		min-height: 0;
		overflow-y: auto;
		padding: var(--space-2) var(--space-4) var(--space-4);
	}
	footer {
		flex: none;
		padding: var(--space-3) var(--space-4) var(--space-4);
		border-top: 1px solid var(--line);
	}
	.result,
	.refusal {
		margin: 0 0 var(--space-3);
	}
	/* One line high while it is empty, and out of the way of a refusal, but never away. */
	.result { min-height: 1lh; }
	.result:has(+ .refusal) {
		min-height: 0;
		margin: 0;
	}
</style>
