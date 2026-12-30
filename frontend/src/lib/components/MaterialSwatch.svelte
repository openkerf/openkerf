<script lang="ts">
	/**
	 * A small picture of a material, drawn and not photographed: enough to find birch
	 * between acrylic and leather without reading. The name always stands beside it.
	 */
	import { materialLook } from '$lib/materials';

	let { name }: { name: string } = $props();
	const id = $props.id();
	let look = $derived(materialLook(name));
</script>

<!-- A repeating pattern: a wide tile shows more of the material, not a bigger piece of it. -->
<svg class="look" data-look={look} aria-hidden="true">
	<pattern {id} width="40" height="28" patternUnits="userSpaceOnUse">
	<rect width="40" height="28" class="base" />
	{#if look === 'wood'}
		<path class="line" d="M0 5q10-3 20 0t20 0M0 11q10-4 20 0t20 0M0 17q10 4 20 0t20 0M0 23q10-3 20 0t20 0" />
		<ellipse class="line" cx="25" cy="14" rx="4" ry="2" />
	{:else if look === 'ply'}
		<path class="line" d="M0 5q10-3 20 0t20 0M0 11q10-4 20 0t20 0" />
		<path class="layer" d="M0 17h40v3H0zM0 24h40v4H0z" />
	{:else if look === 'mdf'}
		<path class="dots" d="M4 6h0M11 4h0M19 8h0M28 5h0M35 9h0M7 14h0M15 17h0M24 14h0M32 18h0M4 22h0M12 24h0M21 22h0M29 25h0M37 23h0" />
	{:else if look === 'acrylic' || look === 'glass'}
		<path class="shine" d="M6 28 20 0h7L13 28zM22 28 36 0h3L25 28z" />
	{:else if look === 'leather'}
		<path class="dots" d="M3 4h0M8 7h0M13 3h0M18 8h0M23 4h0M28 7h0M33 3h0M38 8h0M5 13h0M10 16h0M15 12h0M20 17h0M25 13h0M30 16h0M35 12h0M3 21h0M8 25h0M13 21h0M18 25h0M23 21h0M28 25h0M33 21h0M38 25h0" />
	{:else if look === 'card'}
		<path class="line" d="M0 18q2.5-6 5 0t5 0 5 0 5 0 5 0 5 0 5 0 5 0M0 12.5h40M0 21h40" />
	{:else if look === 'paper'}
		<path class="layer" d="M28 0 40 12H28z" />
	{:else if look === 'cork'}
		<path class="dots big" d="M5 5h0M14 8h0M23 4h0M33 9h0M9 16h0M19 18h0M29 15h0M37 20h0M4 24h0M14 25h0M25 24h0" />
	{:else if look === 'felt'}
		<path class="line" d="M3 6l5 3M14 3l3 5M24 7l5-3M33 4l4 4M6 15l4-3M16 14l5 3M27 13l3 5M35 15l4-2M4 23l5 2M15 22l4-3M24 24l5-2M33 22l3 4" />
	{:else if look === 'metal'}
		<path class="line" d="M0 4h40M0 8h40M0 12h40M0 16h40M0 20h40M0 24h40" />
	{:else if look === 'stone'}
		<path class="line" d="M0 9l11-3 8 5 21-2M0 20l14-4 9 5 17-1" />
	{/if}
	</pattern>
	<rect width="100%" height="100%" fill="url(#{id})" />
</svg>

<style>
	.look {
		display: block;
		width: var(--look-width, 40px);
		height: 28px;
		flex: none;
		border-radius: var(--radius-field);
		--paint: var(--mat-unknown);
	}
	[data-look='wood'], [data-look='ply'] { --paint: var(--mat-wood); }
	[data-look='mdf'] { --paint: var(--mat-mdf); }
	[data-look='acrylic'] { --paint: var(--mat-acrylic); }
	[data-look='leather'] { --paint: var(--mat-leather); }
	[data-look='card'] { --paint: var(--mat-cardboard); }
	[data-look='paper'] { --paint: var(--mat-paper); }
	[data-look='cork'] { --paint: var(--mat-cork); }
	[data-look='felt'] { --paint: var(--mat-felt); }
	[data-look='metal'] { --paint: var(--mat-metal); }
	[data-look='glass'] { --paint: var(--mat-glass); }
	[data-look='stone'] { --paint: var(--mat-stone); }
	[data-look='rubber'] { --paint: var(--mat-rubber); }
	.base { fill: var(--paint); }
	.line { fill: none; stroke: color-mix(in srgb, var(--paint) 70%, black); stroke-width: 1; }
	.layer { fill: color-mix(in srgb, var(--paint) 75%, black); }
	.shine { fill: color-mix(in srgb, var(--paint) 60%, white); }
	.dots { stroke: color-mix(in srgb, var(--paint) 72%, black); stroke-width: 1.6; stroke-linecap: round; }
	.dots.big { stroke-width: 3; }
</style>
