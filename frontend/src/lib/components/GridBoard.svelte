<script lang="ts" generics="Cell extends { row: number; column: number; speed_mm_s: number; power_percent: number; interval_mm: number | null; preset_id?: number | null }">
	/**
	 * A burned test grid without a photo of it: the same squares in the same places, with
	 * the values along the edge as they stand on the wood. You hold the board beside it and
	 * tap the square that came out best.
	 */
	import { shades } from '$lib/board';
	import { t } from '$lib/i18n/index.svelte';
	import Icon from './Icon.svelte';

	let {
		cells,
		picked,
		off = undefined,
		rowLabel,
		columnLabel,
		describe,
		onPick
	}: {
		cells: Cell[];
		picked: (cell: Cell) => boolean;
		/** Why no square can be chosen. */
		off?: string;
		rowLabel: (cell: Cell) => string;
		columnLabel: (cell: Cell) => string;
		describe: (cell: Cell) => string;
		onPick: (cell: Cell) => void;
	} = $props();

	let shade = $derived(shades(cells));
	let rows = $derived([...new Set(cells.map((cell) => cell.row))].sort((a, b) => a - b));
	let columns = $derived([...new Set(cells.map((cell) => cell.column))].sort((a, b) => a - b));
	const at = (row: number, column: number) =>
		cells.find((cell) => cell.row === row && cell.column === column);
</script>

<div class="scroll">
	<div class="board" style="--columns: {columns.length}" role="group" aria-label={t('result.board')}>
		<span></span>
		{#each columns as column (column)}
			{@const first = cells.find((cell) => cell.column === column)}
			<span class="value mono" aria-hidden="true">{first ? columnLabel(first) : ''}</span>
		{/each}
		{#each rows as row (row)}
			{@const first = cells.find((cell) => cell.row === row)}
			<span class="value side mono" aria-hidden="true">{first ? rowLabel(first) : ''}</span>
			{#each columns as column (column)}
				{@const cell = at(row, column)}
				{#if cell}
					<button
						class="square"
						class:kept={cell.preset_id != null}
						style="--burn: {shade(cell)}"
						aria-pressed={picked(cell)}
						aria-label={describe(cell)}
						title={off ?? describe(cell)}
						disabled={Boolean(off)}
						onclick={() => onPick(cell)}
					>
						{#if picked(cell) || cell.preset_id != null}<span class="mark"><Icon name="check" /></span>{/if}
					</button>
				{:else}
					<span></span>
				{/if}
			{/each}
		{/each}
	</div>
</div>

<style>
	/* A wide board scrolls in its own box, or the window would. */
	.scroll {
		overflow-x: auto;
	}
	.board {
		display: grid;
		grid-template-columns: max-content repeat(var(--columns), minmax(44px, 64px));
		gap: var(--space-1);
		width: fit-content;
		margin-inline: auto;
		padding: var(--space-3);
		/* The wood of the material card and of the board you set up. */
		background: var(--mat-wood);
		border-radius: var(--radius-card);
	}
	.value {
		display: grid;
		place-items: center;
		font-size: var(--text-xs);
		color: var(--void);
	}
	.value.side {
		justify-items: end;
		padding-right: var(--space-2);
	}
	.square {
		display: grid;
		place-items: center;
		min-height: 44px;
		border-radius: var(--radius-sharp);
		background: color-mix(in srgb, var(--void) calc(var(--burn) * 88%), var(--mat-wood));
		cursor: pointer;
	}
	.square:hover:not(:disabled) {
		outline: 2px solid var(--surface-1);
	}
	.square[aria-pressed='true'] {
		outline: 3px solid var(--accent);
		outline-offset: 1px;
	}
	.square:focus-visible {
		outline: 3px solid var(--accent);
		outline-offset: 3px;
	}
	/* On a disc of its own: the squares run from bare wood to black. */
	.mark {
		display: grid;
		place-items: center;
		width: 24px;
		height: 24px;
		border-radius: var(--radius-dot);
		background: var(--surface-1);
		color: var(--ok);
	}
	.square[aria-pressed='true'] .mark {
		background: var(--accent);
		color: var(--on-color);
	}
</style>
