<script lang="ts">
	/**
	 * Where you are in a row of steps: numbered, with the one you are at in ink.
	 *
	 * The setup drew its own row of teal pills, which looked like five buttons beside the
	 * real one, and the test grid had this. A step with an `href` lies behind you and is a
	 * link back.
	 */
	let {
		label,
		now,
		steps
	}: { label: string; now: number; steps: { name: string; href?: string }[] } = $props();
</script>

<ol class="steps" aria-label={label}>
	{#each steps as step, i (i)}
		<li class:now={now === i + 1} aria-current={now === i + 1 ? 'step' : undefined}>
			{#if step.href}
				<a href={step.href}><span class="nr">{i + 1}</span>{step.name}</a>
			{:else}
				<span class="nr">{i + 1}</span>{step.name}
			{/if}
		</li>
	{/each}
</ol>

<style>
	.steps {
		display: flex;
		flex-wrap: wrap;
		gap: var(--space-2);
		margin: 0;
		padding: 0;
		list-style: none;
	}
	li,
	a {
		display: flex;
		align-items: center;
		gap: var(--space-1h);
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	li + li::before {
		content: '';
		width: 12px;
		height: 1px;
		background: var(--line);
		margin-right: var(--space-1h);
	}
	/* A step behind you is a touch target beside the machine. */
	a {
		min-height: max(24px, var(--target-min));
		color: var(--accent);
		text-decoration: none;
	}
	a:hover { text-decoration: underline; text-underline-offset: 3px; }
	.nr {
		display: grid;
		place-items: center;
		width: 18px;
		height: 18px;
		border-radius: var(--radius-dot);
		border: 1px solid var(--line);
		font-family: var(--font-mono);
		font-size: var(--text-xs);
		line-height: 1;
	}
	/* Where you are is a state, not an action: ink, so the window's one teal button is
	   its main one. */
	.now { color: var(--text-1); font-weight: 600; }
	.now .nr {
		background: var(--text-1);
		border-color: var(--text-1);
		color: var(--surface-1);
		/* Plex Mono has no heavier one, and the browser smears its own. */
		font-weight: 500;
	}
</style>
