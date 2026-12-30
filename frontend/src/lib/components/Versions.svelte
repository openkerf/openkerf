<script lang="ts">
	/**
	 * Previous versions of the open project: a picture, the moment, and two ways on.
	 *
	 * Going back asks nothing first: the present state is kept as a version, so it is
	 * undone in this same window. The sentence at the top says so.
	 */
	import { tick } from 'svelte';
	import Dialog from './Dialog.svelte';
	import EmptyState from './EmptyState.svelte';
	import Icon from './Icon.svelte';
	import Notice from './Notice.svelte';
	import { again, i18n, t } from '$lib/i18n/index.svelte';
	import { pictureOf, type ProjectsStore, type Version } from '$lib/projects.svelte';

	let {
		projects,
		open = $bindable()
	}: {
		projects: ProjectsStore;
		open: boolean;
	} = $props();

	let versions = $state<Version[] | null>(null);
	/** Pictures that did not come: a version from before they existed has none. */
	let bare = $state<Record<string, boolean>>({});
	const name = $derived(projects.current?.name ?? null);
	/** Two of one minute read alike, so those say their seconds. */
	const when = $derived(i18n.dateTimes((versions ?? []).map((one) => one.saved_at)));
	const busy = $derived(projects.busy ? t('reason.busy') : undefined);

	$effect(() => {
		if (!open || name === null) return;
		versions = null;
		projects.versions(name).then((list) => (versions = list));
	});

	/** A button that was off for a moment has lost the focus, and then Escape is not heard. */
	let body = $state<HTMLElement | null>(null);
	async function keepFocus() {
		await tick();
		body?.closest<HTMLElement>('[role="dialog"]')?.focus();
	}

	async function back(version: Version) {
		if (name !== null && (await projects.goBack(name, version))) open = false;
		else keepFocus();
	}

	async function copy(version: Version) {
		if (name !== null && (await projects.copyVersion(name, version.id))) open = false;
		else keepFocus();
	}
</script>

<Dialog title={t('versions.title', { name: projects.shown })} bind:open size="l">
	<div class="versions" bind:this={body}>
		{#if projects.error}<Notice tone="danger" live>{again(projects.error)}</Notice>{/if}
		{#if versions?.length}
			<p class="help">{t('versions.help')}</p>
			<ul>
				{#each versions as version, i (version.id)}
					<li class="version">
						<span class="picture">
							{#if name !== null && !bare[version.id]}
								<img
									src={pictureOf(name, version.saved_at, version.id)}
									alt=""
									loading="lazy"
									onerror={() => (bare[version.id] = true)}
								/>
							{:else}
								<Icon name="empty" size={20} />
							{/if}
						</span>
						<span class="when">{when[i]}</span>
						<button class="btn copy" disabled={Boolean(busy)} title={busy} aria-label={`${t('versions.copy')}, ${when[i]}`} onclick={() => copy(version)}>{t('versions.copy')}</button>
						<button class="btn back" disabled={Boolean(busy)} title={busy} aria-label={`${t('versions.restore')}, ${when[i]}`} onclick={() => back(version)}>{t('versions.restore')}</button>
					</li>
				{/each}
			</ul>
		{:else if versions}
			<EmptyState title={t('versions.empty.title')} text={t('versions.empty')} />
		{:else if !projects.error}
			<p class="help" role="status">{t('versions.loading')}</p>
		{/if}
	</div>
</Dialog>

<style>
	.versions { display: grid; align-content: start; gap: var(--space-3); min-height: 240px; }
	ul { display: grid; margin: 0; padding: 0; list-style: none; }
	.version {
		display: flex;
		gap: var(--space-3);
		align-items: center;
		padding: var(--space-2) 0;
		border-top: 1px solid var(--line);
	}
	.picture {
		position: relative;
		display: grid;
		flex: none;
		place-items: center;
		width: 96px;
		aspect-ratio: 4 / 3;
		overflow: hidden;
		border-radius: var(--radius-field);
		background: var(--bed);
		color: var(--text-2);
	}
	.picture img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
	.when { flex: 1; font-variant-numeric: tabular-nums; }
</style>
