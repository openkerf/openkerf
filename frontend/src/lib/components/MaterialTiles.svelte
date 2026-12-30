<script lang="ts">
	/** The materials to choose from, each with its picture and the thicknesses it has settings for. */
	import MaterialSwatch from './MaterialSwatch.svelte';
	import { i18n, t } from '$lib/i18n/index.svelte';
	import type { MaterialChoice } from '$lib/materials';

	let {
		choices,
		chosen = null,
		busy = false,
		label,
		onPick
	}: {
		choices: MaterialChoice[];
		chosen?: number | null;
		busy?: boolean;
		/** What this group of tiles is, for whoever hears the screen. */
		label: string;
		onPick: (choice: MaterialChoice) => void;
	} = $props();
</script>

<div class="tiles" role="group" aria-label={label}>
	{#each choices as choice, index (`${choice.id} ${choice.name}`)}
		<!-- `data-focus`: the page opens here and not in a number field, which on a tablet
		     brings up a keyboard over the tiles. -->
		<button
			class="tile"
			data-focus={index === 0 ? '' : undefined}
			aria-pressed={choice.id !== null && choice.id === chosen}
			disabled={busy}
			title={busy ? t('reason.busy') : undefined}
			onclick={() => onPick(choice)}
		>
			<MaterialSwatch name={choice.name} />
			<span class="what">
				<span class="name">{choice.name}</span>
				{#if choice.thicknesses.length}
					<span class="sizes">{choice.thicknesses.map((mm) => i18n.number(mm)).join(' · ')} mm</span>
				{/if}
			</span>
		</button>
	{/each}
</div>

<style>
	.tiles {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(124px, 1fr));
		gap: var(--space-2);
	}
	.tile {
		/* The picture on top: beside it, half of the names broke inside a word. */
		--look-width: 100%;
		display: grid;
		align-content: start;
		gap: var(--space-1h);
		min-width: 0;
		min-height: max(44px, var(--target-min));
		padding: var(--space-1h);
		border: 1px solid var(--line);
		border-radius: var(--radius-field);
		background: var(--surface-1);
		color: var(--text-1);
		font: inherit;
		text-align: left;
		cursor: pointer;
	}
	.tile:hover:not(:disabled) { border-color: var(--accent); }
	.tile[aria-pressed='true'] {
		border-color: var(--accent);
		background: var(--accent-tint);
	}
	.tile:disabled { cursor: default; }
	.what { display: grid; min-width: 0; }
	.name { overflow-wrap: anywhere; font-size: var(--text-sm); line-height: 1.25; }
	.sizes { color: var(--text-2); font-size: var(--text-xs); font-variant-numeric: tabular-nums; }
</style>
