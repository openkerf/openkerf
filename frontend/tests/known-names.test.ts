/**
 * What comes in English from the server or the engine and is no name somebody gave: said
 * in the reader's language. What we do not know, and what somebody typed, stays.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { bindLanguage, toDate } from '../src/lib/i18n/core.ts';
import { isGridLayer, layerLabel } from '../src/lib/layers.ts';
import { modelNote, needsAddress } from '../src/lib/machines.svelte.ts';

const note = (extended_info: string | null) => modelNote({ extended_info } as never);

function inDutch(run: () => void) {
	bindLanguage(() => 'nl');
	try {
		run();
	} finally {
		bindLanguage(() => 'en');
	}
}

test('the layers a test grid brings along are in the language of the reader', () => {
	inDutch(() => {
		assert.equal(layerLabel({ label: 'Board labels', type: 'op engrave' }), 'Testraster: labels');
		assert.equal(layerLabel({ label: 'Board code', type: 'op raster' }), 'Testraster: code');
		assert.equal(layerLabel({ label: 'Test board cut-out', type: 'op cut' }), 'Testraster: uitsnede');
		assert.equal(layerLabel({ label: 'Hatch', type: 'op engrave' }), 'Arcering');
		assert.equal(layerLabel({ label: 'Wobble', type: 'op cut' }), 'Wobble');
		for (const own of ['Board', 'board labels', 'Board labels 2', 'Mijn laag'])
			assert.equal(layerLabel({ label: own, type: 'op cut' }), own);
	});
	assert.equal(isGridLayer({ label: 'Board code' }), true);
	assert.equal(isGridLayer({ label: 'toString' }), false);
});

test('the engine\'s line about a model is translated, and an unknown one is shown as it is', () => {
	// The Ruida note is about the engine's driver; OpenKerf uses its own line.
	assert.equal(note('This driver has been tested on Linux only so far.'), null);
	assert.equal(note('Extended device info would go here.'), null);
	assert.equal(note(null), null);
	inDutch(() => {
		assert.equal(note('Generic GRBL Laser Device.'), 'Laser met een GRBL-besturing');
		assert.equal(note('A driver of next year.'), 'A driver of next year.');
	});
});

test('a Ruida without a numeric address still needs one, and nothing else does', () => {
	const ruida = { provider: 'provider/device/ruida' };
	for (const bad of ['localhost', '', undefined, 'laser.local', '192.168.1'])
		assert.equal(needsAddress(ruida, bad), true, String(bad));
	assert.equal(needsAddress(ruida, '999.1.1.1'), true);
	assert.equal(needsAddress(ruida, ' 192.168.1.100 '), false);
	assert.equal(needsAddress({ provider: 'provider/device/grbl' }, 'localhost'), false);
	assert.equal(needsAddress(null, 'localhost'), false);
});

test('a date of the server is UTC, also without saying so', () => {
	assert.equal(toDate('2026-12-28 10:15:00')?.getTime(), Date.UTC(2026, 11, 28, 10, 15));
	assert.equal(toDate('never'), null);
});
