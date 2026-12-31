import { test } from 'node:test';
import assert from 'node:assert/strict';
import { codeIn, qrPath } from '../src/lib/access.ts';

/** The code comes in behind the `#`, and nothing else there is taken for one. */
test('the code out of the address', () => {
	assert.equal(codeIn('#code=K7QM-4XRB'), 'K7QM-4XRB');
	assert.equal(codeIn('#code='), null);
	assert.equal(codeIn('#layers'), null);
	assert.equal(codeIn(''), null);
});

/** Every dark square once, four squares of quiet border around them. */
test('the QR code as one path', () => {
	assert.equal(qrPath(['110', '001']), 'M4 4h2v1h-2zM6 5h1v1h-1z');
	assert.equal(qrPath(['000']), '');
});
