<script lang="ts">
	/**
	 * The window behind Open…: every project with its picture, one press opens.
	 *
	 * Rename and Delete ask in the window itself, never through `window.prompt` or
	 * `window.confirm`: a browser dialog sits outside the theme, cannot be translated, and
	 * can be switched off by the user, at which point the button does nothing and says so
	 * to nobody.
	 */
	import { tick } from 'svelte';
	import Dialog from './Dialog.svelte';
	import Menu from './Menu.svelte';
	import Icon from './Icon.svelte';
	import Notice from './Notice.svelte';
	import NameField from './NameField.svelte';
	import EmptyState from './EmptyState.svelte';
	import { again, i18n, t } from '$lib/i18n/index.svelte';
	import {
		cleanName,
		pictureOf,
		shownName,
		type ProjectEntry,
		type ProjectsStore
	} from '$lib/projects.svelte';
	import { saveFile } from '$lib/saving';
	import type { Menu as MenuList } from '$lib/actions';

	/** From this many projects on, looking for one by eye takes longer than typing. */
	const SEARCH_FROM = 12;

	let {
		projects,
		open = $bindable(),
		onFromComputer
	}: {
		projects: ProjectsStore;
		open: boolean;
		/** *From this computer…*: the page holds the file field. */
		onFromComputer: () => void;
	} = $props();

	type Ask = { kind: 'rename'; entry: ProjectEntry } | { kind: 'delete'; entry: ProjectEntry };
	let ask = $state<Ask | null>(null);
	let typed = $state('');
	let words = $state('');
	let rowMenu = $state<{ label: string; list: MenuList; x: number; y: number } | null>(null);
	/** What was deleted while this window is open, the last one first. */
	let deleted = $state<{ name: string; shown: string; undo: string }[]>([]);

	// Plain: only the moment of opening and closing matters.
	let wasOpen = false;
	$effect(() => {
		if (open && !wasOpen) {
			wasOpen = true;
			projects.error = null;
			ask = null;
			words = '';
			projects.load();
		} else if (!open && wasOpen) {
			wasOpen = false;
			for (const { undo } of deleted) projects.removeForGood(undo);
			deleted = [];
		}
	});

	const searching = $derived(projects.list.length >= SEARCH_FROM);
	const found = $derived.by(() => {
		const folded = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
		const wanted = searching ? folded(words.trim()) : '';
		return projects.list.filter((entry) => folded(shownName(entry)).includes(wanted));
	});

	/** "Today, 14:05", "Yesterday, 9:12", and the date for what is older. */
	function when(iso: string): string {
		const then = new Date(iso);
		const days = Math.round(
			(new Date().setHours(0, 0, 0, 0) - new Date(iso).setHours(0, 0, 0, 0)) / 86_400_000
		);
		if (days > 1 || days < 0) return i18n.dateTime(iso);
		const day = new Intl.RelativeTimeFormat(i18n.locale, { numeric: 'auto' }).format(-days, 'day');
		const time = new Intl.DateTimeFormat(i18n.locale, { timeStyle: 'short' }).format(then);
		return `${day.charAt(0).toUpperCase()}${day.slice(1)}, ${time}`;
	}

	let body = $state<HTMLElement | null>(null);
	/** How tall the part that stays above the list is: a card under it is not in view. */
	let head = $state(0);

	/**
	 * The focus on this card, and the card in view. What was pressed is gone or has moved,
	 * and without a place for the focus the window no longer hears Escape.
	 */
	async function land(name: string | undefined, part: '.open' | '.more' = '.more') {
		if (name && !found.some((entry) => entry.name === name)) words = '';
		await tick();
		const card = [...(body?.querySelectorAll<HTMLElement>('.project') ?? [])].find(
			(one) => one.dataset.name === name
		);
		const target = card?.querySelector(part) ?? body?.querySelector('.from-computer');
		(target as HTMLElement | null)?.focus({ preventScroll: true });
		card?.scrollIntoView({ block: 'nearest' });
	}

	async function choose(entry: ProjectEntry) {
		if (projects.busy) return;
		// The open one is already on the bed, with changes the file may not have yet.
		if (entry.current || (await projects.open(entry.name))) open = false;
		else if (!projects.blocked) land(entry.name, '.open');
	}

	let leftOut = $state('');
	const renameOff = $derived.by(() => {
		if (ask?.kind !== 'rename') return undefined;
		if (projects.busy) return t('reason.busy');
		if (!ask.entry.untitled && cleanName(typed) === ask.entry.name) return t('projects.rename.same');
		return projects.refusal(typed, ask.entry.name);
	});

	async function rename() {
		if (ask?.kind !== 'rename' || renameOff) return;
		const name = cleanName(typed);
		if (!(await projects.rename(ask.entry.name, name))) return;
		ask = null;
		land(name);
	}

	/** The question goes, and nothing else: closing the window ends the undo of a delete. */
	function leave() {
		const name = ask?.entry.name;
		ask = null;
		land(name);
	}

	async function remove() {
		if (ask?.kind !== 'delete' || projects.busy) return;
		const { entry } = ask;
		const at = found.findIndex((one) => one.name === entry.name);
		const undo = await projects.remove(entry.name);
		if (undo === null) return;
		deleted = [{ name: entry.name, shown: shownName(entry), undo }, ...deleted];
		ask = null;
		land((found[at] ?? found[at - 1])?.name);
	}

	async function undo() {
		const [last, ...rest] = deleted;
		if (!last || projects.busy || !(await projects.undoRemove(last.undo))) return;
		deleted = rest;
		land(last.name);
	}

	async function duplicate(entry: ProjectEntry) {
		const name = await projects.duplicate(entry.name);
		if (name !== null) land(name, '.open');
		else land(entry.name);
	}

	function menuFor(entry: ProjectEntry, button: HTMLElement) {
		const box = button.getBoundingClientRect();
		const off = projects.busy ? t('reason.busy') : undefined;
		rowMenu = {
			label: shownName(entry),
			x: box.right,
			y: box.bottom,
			list: [
				{
					items: [
						{
							id: 'project.rename',
							label: t('projects.rename'),
							off,
							run: () => {
								typed = entry.untitled ? '' : entry.name;
								ask = { kind: 'rename', entry };
							}
						},
						{
							id: 'project.duplicate',
							label: t('projects.duplicate'),
							off,
							run: () => duplicate(entry)
						},
						{
							id: 'project.fetch',
							label: t('projects.download'),
							run: () =>
								saveFile(
									`/api/projects/${encodeURIComponent(entry.name)}/export.openkerf`,
									`${entry.name}.openkerf`
								)
						},
						'separator',
						{
							id: 'project.delete',
							label: t('projects.delete'),
							danger: true,
							off,
							run: () => (ask = { kind: 'delete', entry })
						}
					]
				}
			]
		};
	}
</script>

<Dialog title={t('projects.title')} bind:open size="l" footer={ask ? question : undefined}>
	<div class="projects" bind:this={body} style="--head: {head}px">
		<div class="head" bind:clientHeight={head}>
			{#if projects.unread}
				<Notice tone="danger" live>
					<span>{t('projects.unread')}</span>
					<button class="link" onclick={() => projects.load()}>{t('keeping.retry')}</button>
				</Notice>
			{/if}
			{#if projects.error}<Notice tone="danger" live>{again(projects.error)}</Notice>{/if}
			{#if deleted.length}
				<Notice live class="deleted">
					<span>{t('projects.deleted', { name: deleted[0].shown })}</span>
					<button class="link" onclick={undo}>{t('projects.undo')}</button>
				</Notice>
			{/if}
			{#if projects.list.length || !projects.loaded}
				<div class="top">
					{#if searching}
						<input
							class="search"
							type="search"
							bind:value={words}
							placeholder={t('projects.search')}
							aria-label={t('projects.search')}
							onkeydown={(e) => {
								if (e.key !== 'Escape' || !words) return;
								e.preventDefault();
								e.stopPropagation();
								words = '';
							}}
						/>
					{/if}
					<button class="btn from-computer" title={t('projects.fromComputer.title')} onclick={onFromComputer}>{t('projects.fromComputer')}</button>
				</div>
			{/if}
		</div>
		{#if projects.list.length}
			<ul class="cards">
				{#each found as entry (entry.name)}
					<li class="project" class:current={entry.current} data-name={entry.name}>
						<button
							class="open"
							aria-label={t('projects.open', { name: shownName(entry), when: when(entry.saved_at) })}
							aria-current={entry.current || undefined}
							title={shownName(entry)}
							onclick={() => choose(entry)}
						>
							<span class="picture">
								{#if entry.picture}
									<img src={pictureOf(entry.name, entry.saved_at)} alt="" loading="lazy" draggable="false" />
								{:else if entry.empty}
									<span class="help">{t('projects.isEmpty')}</span>
								{:else}
									<Icon name="empty" size={20} />
								{/if}
								{#if entry.current}<span class="badge">{t('projects.current')}</span>{/if}
							</span>
							<span class="name">{shownName(entry)}</span>
							<span class="when">{when(entry.saved_at)}</span>
						</button>
						<button
							class="btn ghost icon more"
							aria-haspopup="menu"
							aria-label={t('projects.more', { name: shownName(entry) })}
							title={t('common.more')}
							onclick={(e) => menuFor(entry, e.currentTarget)}
						><Icon name="more" /></button>
					</li>
				{/each}
			</ul>
			{#if !found.length}<p class="help">{t('projects.search.none', { words: words.trim() })}</p>{/if}
		{:else if projects.loaded}
			<EmptyState title={t('projects.empty.title')} text={t('projects.empty')}>
				{#snippet action()}
					<button class="btn from-computer" title={t('projects.fromComputer.title')} onclick={onFromComputer}>{t('projects.fromComputer')}</button>
				{/snippet}
			</EmptyState>
		{:else if !projects.unread}
			<p class="help" role="status">{t('projects.loading')}</p>
		{/if}
	</div>
</Dialog>

{#snippet question()}
	{#if ask?.kind === 'rename'}
		<div class="asking" role="group">
			<label class="field-label">
				<span>{t('projects.rename.to', { name: shownName(ask.entry) })}</span>
				<NameField bind:value={typed} bind:leftOut class="rename-name" invalid={Boolean(typed && renameOff && !projects.busy)} onEnter={rename} />
			</label>
			<button class="btn" onclick={leave}>{t('common.cancel')}</button>
			<button class="btn primary" disabled={Boolean(renameOff)} title={renameOff} onclick={rename}>{t('projects.rename')}</button>
			<p class="help name-off" role="status">{(typed !== ask.entry.name && typed && !projects.busy && renameOff) || leftOut}</p>
		</div>
	{:else if ask?.kind === 'delete'}
		<p class="question" role="alert">
			{t(ask.entry.current ? 'projects.delete.askOpen' : 'projects.delete.ask', { name: shownName(ask.entry) })}
		</p>
		<button class="btn" onclick={leave} {@attach (node) => node.focus()}>{t('common.cancel')}</button>
		<button class="btn danger" onclick={remove}>{t('projects.delete')}</button>
	{/if}
{/snippet}

<!-- On its way down, so before the window hears it: Escape ends the question first. -->
<svelte:window
	onkeydowncapture={(e) => {
		if (e.key !== 'Escape' || e.isComposing || !open || !ask) return;
		e.preventDefault();
		e.stopPropagation();
		leave();
	}}
/>

{#if rowMenu}
	<Menu menu={rowMenu.list} label={rowMenu.label} x={rowMenu.x} y={rowMenu.y} onClose={() => (rowMenu = null)} />
{/if}

<style>
	/* As tall with one row of projects as with two: a window that jumps while the list
	   comes in is a window you press beside. */
	.projects { display: grid; align-content: start; gap: var(--space-3); min-height: 320px; }
	/* It stays while the list goes by: an answer has to be where you are looking. As wide
	   as the window, so no card shows beside it. */
	.head {
		position: sticky;
		z-index: 1;
		top: calc(-1 * var(--space-4));
		display: grid;
		gap: var(--space-3);
		margin: calc(-1 * var(--space-4)) calc(-1 * var(--space-4)) 0;
		padding: var(--space-4) var(--space-4) var(--space-2);
		background: var(--surface-1);
	}
	.top { display: flex; gap: var(--space-2); justify-content: flex-end; }
	.search { flex: 1; min-width: 0; }
	.cards {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
		gap: var(--space-3);
		margin: 0;
		padding: 0;
		list-style: none;
	}
	.project { position: relative; min-width: 0; }
	.project,
	.project button { scroll-margin-top: var(--head); }
	.open {
		display: grid;
		gap: var(--space-1);
		width: 100%;
		padding: var(--space-2);
		border: 1px solid var(--line);
		border-radius: var(--radius-card);
		background: var(--surface-1);
		color: var(--text-1);
		text-align: left;
	}
	.open:hover:not(:disabled) { background: var(--hover); }
	.current .open { border-color: var(--accent); }
	.picture {
		position: relative;
		display: grid;
		place-items: center;
		aspect-ratio: 4 / 3;
		overflow: hidden;
		border-radius: var(--radius-field);
		background: var(--bed);
		color: var(--text-2);
	}
	.picture img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
	.name {
		overflow: hidden;
		padding-right: calc(var(--icon-btn) + var(--space-1));
		font-weight: 500;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.picture .badge { position: absolute; top: var(--space-1); left: var(--space-1); }
	.when {
		padding-right: calc(var(--icon-btn) + var(--space-1));
		color: var(--text-2);
		font-size: var(--text-xs);
	}
	.more { position: absolute; right: var(--space-2); bottom: var(--space-2); }
	.asking {
		display: grid;
		flex: 1;
		grid-template-columns: minmax(0, 1fr) auto auto;
		gap: var(--space-1) var(--space-2);
		align-items: end;
	}
	/* Its line is always there, so the window does not grow while you type. */
	.name-off { grid-column: 1 / -1; min-height: 1.5em; }
	.question { flex: 1; }
</style>
