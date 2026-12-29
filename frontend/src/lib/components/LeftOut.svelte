<script lang="ts">
	/**
	 * The shapes an edit would leave alone, by name, each with the reason. A reason in
	 * `together` is said once, for all the shapes it holds for.
	 */
	import { elementName, type DesignStore } from '$lib/design.svelte';
	import { i18n, t } from '$lib/i18n/index.svelte';
	import { translateCode } from '$lib/i18n/core';
	import type { PanelPages } from '$lib/panel-page.svelte';
	import Notice from './Notice.svelte';

	let {
		pages,
		design,
		together
	}: {
		pages: PanelPages;
		design: DesignStore;
		together?: { code: string; say: (shapes: string) => string };
	} = $props();

	const all = $derived(
		(pages.preview?.left_out ?? []).flatMap((one) => {
			const shape = design.elements.find((element) => element.id === one.id);
			return shape ? [{ ...one, name: elementName(shape) }] : [];
		})
	);
	const same = $derived([
		...new Set(all.filter((one) => one.code === together?.code).map((one) => one.name))
	]);
	const left = $derived([
		...(together && same.length ? [together.say(i18n.list(same))] : []),
		...all
			.filter((one) => !together || one.code !== together.code)
			.map(({ name, code, reason, values }) =>
				t('page.leftOut', { name, reason: translateCode(code, reason, values) })
			)
	]);
</script>

{#if left.length}
	<Notice tone="warn" live>
		<ul>
			{#each left as one, index (index)}<li>{one}</li>{/each}
		</ul>
	</Notice>
{/if}

<style>
	ul {
		display: grid;
		gap: var(--space-1);
		margin: 0;
		padding: 0;
		list-style: none;
	}
</style>
