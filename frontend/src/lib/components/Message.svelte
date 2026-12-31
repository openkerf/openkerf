<script lang="ts">
	/**
	 * One place where a failed command becomes visible.
	 *
	 * An import's error message lived in the Job tab, and you import from the top bar
	 * while you are in Design. Consequence: a broken file produced a neatly worded message
	 * nobody ever saw — all you saw was a bed that stayed empty. An error should appear
	 * where you are looking, not where it came from.
	 *
	 * It stays up until you click it away. A refusal that disappears by itself is one you
	 * miss precisely when you glanced at the machine. The page puts its own messages in the
	 * same stack (`children`); of those only "it went well" goes by itself (`passes`).
	 *
	 * The refusal of an *edit* comes here for the same reason. It used to live only at the
	 * top of the design panel, and you draw from the tool rail, the right-click menu and
	 * the text window — from every tab, in other words. Placing a text with a placeholder
	 * no column fills while the Job tab was open therefore closed the window, put no shape
	 * on the bed and said nothing at all. Same complaint as the import, so the same answer,
	 * and the panel no longer says it a second time.
	 *
	 * `role="alert"` and not `status`: this is the answer to something you have just done,
	 * and the thing you asked for did not happen. That is worth interrupting for.
	 */
	import { again, t } from '$lib/i18n/index.svelte';
	import type { Controller } from '$lib/control.svelte';
	import Icon from './Icon.svelte';

	let {
		control,
		edits = null,
		children
	}: {
		control: Controller;
		/** A refused edit — drawing, moving, a layer. Anything with a sentence to clear. */
		edits?: { error: string | null } | null;
		children?: import('svelte').Snippet;
	} = $props();

	// Two senders, two sentences, and neither may push the other off the screen: a
	// machine that complains and a refused edit are separate facts. One below the other,
	// each with its own cross.
	let notices = $derived(
		[
			{
				key: 'control',
				text: control.error,
				clear: () => {
					control.error = null;
				}
			},
			{
				key: 'edits',
				text: edits?.error ?? null,
				clear: () => {
					if (edits) edits.error = null;
				}
			}
		].filter((notice) => Boolean(notice.text))
	);
</script>

<div class="notices">
	{@render children?.()}
		{#each notices as notice (notice.key)}
			<!-- The shared danger notice (tokens.css): tinted box and icon, the sentence,
			     and its own cross. -->
			<div class="notice danger" role="alert">
				<span class="notice-icon"><Icon name="danger" /></span>
				<p class="notice-body">{again(notice.text)}</p>
				<button
					class="btn ghost icon"
					aria-label={t('common.dismiss')}
					title={t('common.dismiss')}
					onclick={notice.clear}><Icon name="close" /></button
				>
			</div>
		{/each}
</div>

<style>
	.notices {
		position: fixed;
		/* In the middle of the bed, and beside the panel: at the right it covered the layers
		   it was about. `--panel-room` is the width of the panel, measured in `+page.svelte`. */
		left: calc(var(--rail-width) + var(--space-4));
		right: calc(var(--panel-room, 0px) + var(--space-4));
		/* Below the bars above the canvas, not over them (DESIGN-SYSTEM v4, "a message
		   does not cover a control"). `--topedge-height` is measured in `+page.svelte` and is
		   zero where there are no bars. The alarm card hangs from the same line.
		   Under the connection card and the alarm: beside them there is no room. */
		top: calc(
			var(--topbar-height) + var(--topedge-height, 0px) + var(--space-3) +
				var(--notice-column, 0px) + var(--alarm-column, 0px)
		);
		z-index: 60;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: var(--space-2);
		/* The bed beside a message can still be drawn on. */
		pointer-events: none;
	}
	.notices > :global(.notice) {
		max-width: min(560px, 100%);
		pointer-events: auto;
		box-shadow: var(--lift-2);
	}
	/* A sentence with its buttons behind it, or under it where that does not fit. */
	.notices > :global(.notice > .notice-body) {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: var(--space-1) var(--space-4);
	}
	.notice-body {
		flex: 1;
		margin: 0;
	}
	.notice .btn.icon {
		margin: calc(-1 * var(--space-1)) calc(-1 * var(--space-1)) 0 0;
	}
</style>
