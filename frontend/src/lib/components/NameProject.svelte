<script lang="ts">
	/**
	 * One field: the name for work that has none yet (*Save*), or for a copy (*Save a
	 * copy…*). A copy says that you go on in it, because the name in the bar changes.
	 */
	import Dialog from './Dialog.svelte';
	import NameField from './NameField.svelte';
	import Notice from './Notice.svelte';
	import { again, t } from '$lib/i18n/index.svelte';
	import { cleanName, type ProjectsStore } from '$lib/projects.svelte';

	let {
		projects,
		open = $bindable(),
		copy = false
	}: { projects: ProjectsStore; open: boolean; copy?: boolean } = $props();

	let typed = $state('');
	// While it opens the list may still be on its way; the suggestion waits for it.
	let ready = $state(false);
	$effect(() => {
		if (!open) {
			ready = false;
			return;
		}
		projects.error = null;
		projects.load().then(() => {
			typed = copy ? projects.freeName(projects.shown) : '';
			ready = true;
		});
	});

	let leftOut = $state('');
	const off = $derived(
		projects.busy ? t('reason.busy') : projects.refusal(typed, null)
	);

	async function save() {
		if (off) return;
		if (await projects.saveAs(cleanName(typed))) open = false;
	}
</script>

<Dialog title={copy ? t('nameProject.copy.title') : t('nameProject.title')} bind:open size="s">
	<div class="stack">
		{#if projects.error}<Notice tone="danger" live>{again(projects.error)}</Notice>{/if}
		<p>{copy ? t('nameProject.copy.body', { name: projects.shown }) : t('nameProject.body')}</p>
		{#if ready}
			<label class="field-label">
				<span>{t('nameProject.name')}</span>
				<NameField bind:value={typed} bind:leftOut class="project-name" invalid={Boolean(typed && off && !projects.busy)} onEnter={save} />
			</label>
			<!-- Said under the field while it is wrong, not only on the button that is off. -->
			<p class="help name-off" role="status">{(typed && !projects.busy && off) || leftOut}</p>
		{/if}
	</div>
	{#snippet footer()}
		<button class="btn" onclick={() => (open = false)}>{t('common.cancel')}</button>
		<button class="btn primary save" disabled={Boolean(off)} title={off} onclick={save}>
			{copy ? t('nameProject.copy.save') : t('nameProject.save')}
		</button>
	{/snippet}
</Dialog>

<style>
	.stack { display: grid; gap: var(--space-3); }
	/* Its line is always there, so the window does not grow while you type. */
	.name-off { min-height: 1.5em; }
</style>
