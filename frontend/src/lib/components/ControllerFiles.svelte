<script lang="ts">
	/**
	 * "On the machine": the files a Ruida keeps in its own memory. Read-only.
	 *
	 * Reading talks to the machine, so this window reads once when it opens and then only
	 * when somebody presses "Read again" — never on a timer. Each read holds the machine's
	 * line for its length (milliseconds on the emulator; not yet measured on the KH-5030),
	 * and a job, an upload or a move pressed meanwhile is refused.
	 *
	 * The rows are not buttons. Nothing here starts, selects or deletes a stored file:
	 * starting one from here would skip the pre-flight and the estimate, and the delete
	 * command's form is not certain enough to risk. The panel does both.
	 */
	import Dialog from './Dialog.svelte';
	import Notice from './Notice.svelte';
	import EmptyState from './EmptyState.svelte';
	import Why from './Why.svelte';
	import { t } from '$lib/i18n/index.svelte';
	import { number } from '$lib/i18n/core.ts';
	import {
		missingReason,
		readAt,
		readController,
		warningText,
		type FilesAnswer
	} from '$lib/controller';

	let {
		open = $bindable(),
		token
	}: {
		open: boolean;
		/** The write token, or empty; off loopback the read asks for it. */
		token: string;
	} = $props();

	let answer = $state<FilesAnswer | null>(null);
	let refusal = $state<{ text: string; tone: 'warn' | 'danger' } | null>(null);
	let reading = $state(false);

	async function read() {
		if (reading) return;
		reading = true;
		refusal = null;
		const result = await readController<FilesAnswer>('files', token);
		reading = false;
		if (result.ok) answer = result.answer;
		else refusal = { text: result.refusal, tone: result.tone };
	}

	// Once per opening. Closing forgets nothing, but the next opening asks again: what
	// is on the panel may have changed while the window was shut.
	let wasOpen = false;
	$effect(() => {
		if (open && !wasOpen) void read();
		wasOpen = open;
	});

	let files = $derived(answer?.files ?? null);
	let warning = $derived(warningText(answer?.warning));
</script>

<Dialog title={t('controller.files.title')} bind:open size="l">
	<div class="body">
		{#if refusal}
			<Notice tone={refusal.tone} live>{refusal.text}</Notice>
		{/if}
		{#if warning}
			<Notice tone="warn" live>{warning}</Notice>
		{/if}

		{#if !files}
			{#if reading}
				<p class="help" role="status">{t('controller.reading')}</p>
			{/if}
		{:else}
			<div class="summary" role="status">
				{#if files.count === null}
					{@const why = missingReason(files.missing)}
					<p>{t('controller.files.countMissing')}</p>
					<p class="help" title={why.long}>{why.short}</p>
				{:else if files.count > 0}
					<!-- None is said by the empty state below, with how a file gets there. -->
					<p>{t('controller.files.summary', { n: files.count })}</p>
				{/if}
				<p class="help">
					{reading ? t('controller.reading') : t('controller.readAt', { time: readAt(answer?.read_at) })}
				</p>
			</div>

			{#if files.truncated}
				<Notice tone="warn">
					{t('controller.files.truncated', { count: number(files.count ?? 0), cap: number(files.cap) })}
				</Notice>
			{/if}

			{#if files.count === 0}
				<EmptyState
					title={t('controller.files.empty.title')}
					text={t('controller.files.empty.text')}
				/>
			{:else if files.files.length}
				<div class="scroll">
					<table>
						<thead>
							<tr>
								<th scope="col" class="num">{t('controller.files.column.number')}</th>
								<th scope="col">{t('job.upload.name')}</th>
								<th scope="col" class="num">
									{t('controller.files.column.runTime')}
									{#if !files.run_time_unit_certain}
										<span class="help unit" title={t('controller.files.runTime.unit')}>
											{t('controller.unitNotMeasured')}
										</span>
									{/if}
								</th>
							</tr>
						</thead>
						<tbody>
							{#each files.files as file (file.number)}
								<tr>
									<td class="num mono">{number(file.number)}</td>
									<td>
										{#if file.name !== null}
											<span class="mono">{file.name}</span>
										{:else}
											{@const why = missingReason(file.missing.name)}
											<span class="mono">—</span>
											<span class="help reason" title={why.long}>{why.short}</span>
										{/if}
									</td>
									<td class="num">
										{#if file.run_time_raw !== null}
											<span class="mono">{number(file.run_time_raw, 0)}</span>
										{:else}
											{@const why = missingReason(file.missing.run_time)}
											<span class="help reason" title={why.long}>{why.short}</span>
											<span class="mono">—</span>
										{/if}
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			{/if}
		{/if}

		<p class="help">{t('controller.files.help')}</p>
		<Why label={t('controller.files.why.label')}>{t('controller.files.why')}</Why>
	</div>

	{#snippet footer()}
		<button class="btn" onclick={read} disabled={reading} title={reading ? t('reason.busy') : undefined}>
			{reading ? t('common.busy') : t('controller.readAgain')}
		</button>
	{/snippet}
</Dialog>

<style>
	.body {
		display: grid;
		gap: var(--space-3);
		min-width: 0;
	}
	.summary {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: var(--space-1) var(--space-3);
	}
	.summary p {
		margin: 0;
	}
	/* A long list scrolls inside the window and keeps its column heads in sight. */
	.scroll {
		max-height: min(60vh, 520px);
		overflow: auto;
		border-top: 1px solid var(--line);
	}
	table {
		width: 100%;
		border-collapse: collapse;
	}
	th {
		position: sticky;
		top: 0;
		background: var(--surface-1);
		text-align: left;
		font-size: var(--text-xs);
		font-weight: 600;
		color: var(--text-2);
		padding: var(--space-2) var(--space-3);
		border-bottom: 1px solid var(--line);
		vertical-align: bottom;
	}
	td {
		padding: var(--space-1h) var(--space-3);
		border-bottom: 1px solid var(--line);
		vertical-align: baseline;
		min-height: max(36px, var(--target-min));
	}
	tr {
		height: max(36px, var(--target-min));
	}
	.num {
		text-align: right;
		white-space: nowrap;
	}
	/* The marker under a column head, and the reason beside a dash: quiet, one line. */
	.unit {
		display: block;
		font-weight: 400;
	}
	.reason {
		display: inline;
		margin-inline: var(--space-1);
	}
</style>
