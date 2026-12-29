/**
 * What somebody types is the number that goes to the machine.
 *
 * "1.250" typed in Dutch is twelve hundred and fifty to one reader and one and a quarter to
 * the next. The field used to make 1.25 of it without a word. Now the limits of the field
 * decide, and where they leave both open the reader does.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { bindLanguage, readNumber, withMark } from '../src/lib/i18n/core.ts';
import { layerLabel } from '../src/lib/layers.ts';

function inDutch(run: () => void) {
	bindLanguage(() => 'nl');
	try {
		run();
	} finally {
		bindLanguage(() => 'en');
	}
}

test('a comma and a point are both a decimal mark, in both languages', () => {
	const both = () => {
		for (const [text, value] of [
			['12,5', 12.5],
			['12.5', 12.5],
			['0,125', 0.125],
			['0.125', 0.125],
			['.5', 0.5],
			[',5', 0.5],
			['-3,25', -3.25],
			['1250', 1250],
			['1.2505', 1.2505],
			['1250.125', 1250.125],
			[' 7, ', 7]
		] as const)
			assert.deepEqual(readNumber(text), { value }, text);
	};
	both();
	inDutch(both);
});

test("the reader's own mark is always the decimal one", () => {
	assert.deepEqual(readNumber('1.250'), { value: 1.25 });
	inDutch(() => assert.deepEqual(readNumber('1,250'), { value: 1.25 }));
});

test('1.250 in Dutch is what the field allows, and otherwise a question', () => {
	inDutch(() => {
		assert.deepEqual(readNumber('1.250', 1, 100), { value: 1.25 });
		assert.deepEqual(readNumber('1.250', 10, 2000), { value: 1250 });
		assert.deepEqual(readNumber('-1.250', -5, 5), { value: -1.25 });
		assert.deepEqual(readNumber('1.250', 0.1), { value: null, either: [1250, 1.25] });
		assert.deepEqual(readNumber('1.250'), { value: null, either: [1250, 1.25] });
	});
	assert.deepEqual(readNumber('1,250'), { value: null, either: [1250, 1.25] });
});

test('two marks say themselves which one is which', () => {
	inDutch(() => {
		assert.deepEqual(readNumber('1.250,5'), { value: 1250.5 });
		assert.deepEqual(readNumber('1,250.5'), { value: 1250.5 });
		assert.deepEqual(readNumber('1.250.000'), { value: 1250000 });
	});
	for (const wrong of ['1.2.3', '1,25,5', '1.250,5,5', '12.50.000', 'abc', '', '-', '1e', '5 mm'])
		assert.deepEqual(readNumber(wrong), { value: null }, wrong);
});

test('a stored number is shown digit for digit, with the mark of the reader', () => {
	assert.equal(withMark('12.5'), '12.5');
	assert.equal(withMark('12,5'), '12.5');
	inDutch(() => {
		assert.equal(withMark('12.50'), '12,50');
		assert.equal(withMark('12,5'), '12,5');
		assert.equal(withMark('v1.2.3'), 'v1.2.3');
	});
});

test('the name a test grid gives a layer shows the mark, and a name somebody typed stays', () => {
	const name = (label: string) => layerLabel({ type: 'op cut', label });
	assert.equal(name('12.5 mm/s · 40%'), '12.5 mm/s · 40%');
	inDutch(() => {
		assert.equal(name('12.5 mm/s · 40%'), '12,5 mm/s · 40%');
		assert.equal(name('0.05mm · 37.5%'), '0,05mm · 37,5%');
		assert.equal(name('300 mm/s · 0.125mm'), '300 mm/s · 0,125mm');
		for (const own of ['Birch 12.5', '12.5 mm/s', 'v1.2 · 40%']) assert.equal(name(own), own);
	});
});
