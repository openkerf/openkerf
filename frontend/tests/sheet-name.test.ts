/**
 * A sheet nobody named is called in the reader's language; a name somebody gave stays.
 *
 * The server stores "Sheet 1" (`sheets.DEFAULT_SHEET_NAME`), and that stood between Dutch
 * words on the tabs, on the bed and in the check before burning.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { bindLanguage } from '../src/lib/i18n/core.ts';
import { jobLabel, type Job } from '../src/lib/api.ts';
import { sheetLabel } from '../src/lib/sheet-name.ts';

const src = new URL('../src/', import.meta.url);

test('an unnamed sheet is “Vel” in Dutch, and a given name stays as it is', () => {
	bindLanguage(() => 'nl');
	try {
		assert.equal(sheetLabel('Sheet 1'), 'Vel 1');
		assert.equal(sheetLabel('Sheet 2'), 'Vel 2');
		assert.equal(sheetLabel('Sheet 12'), 'Vel 12');
		for (const own of ['Deurbord', 'Sheet 1 berken', 'sheet 1', 'Sheet', 'Mijn Sheet 1', ''])
			assert.equal(sheetLabel(own), own);
		assert.equal(jobLabel({ label: 'Sheet 1' } as Job), 'Vel 1');
		assert.equal(jobLabel({ label: 'Deurbord' } as Job), 'Deurbord');
	} finally {
		bindLanguage(() => 'en');
	}
	assert.equal(sheetLabel('Sheet 2'), 'Sheet 2');
});

test('the name the server gives is the one recognised here', () => {
	const sheets = readFileSync(new URL('../../api/openkerf_api/sheets.py', import.meta.url), 'utf8');
	const given = /^DEFAULT_SHEET_NAME = "(.+)"$/m.exec(sheets)?.[1];
	assert.ok(given, 'the default name is not in sheets.py any more');
	bindLanguage(() => 'nl');
	try {
		assert.equal(sheetLabel(given), 'Vel 1');
	} finally {
		bindLanguage(() => 'en');
	}
});

// Handing the stored name on to the bed or the menu is not writing it: both ask `sheetLabel`.
const HANDED_ON = /\bname: (sheet|sheets\.active)\.name\b/;

test('no screen writes a sheet’s stored name directly', () => {
	const direct: string[] = [];
	for (const file of readdirSync(src, { recursive: true, encoding: 'utf8' }))
		if (file.endsWith('.svelte'))
			readFileSync(new URL(file, src), 'utf8')
				.split('\n')
				.forEach((line, i) => {
					if (file === 'routes/+page.svelte' && HANDED_ON.test(line)) return;
					if (/(sheet|sheets\.active)\??\.name\b/.test(line.replace(/sheetLabel\([^)]*\)/g, '')))
						direct.push(`${file}:${i + 1} ${line.trim()}`);
				});
	assert.deepEqual(direct, []);
});
