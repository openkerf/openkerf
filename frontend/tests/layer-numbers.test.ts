/**
 * The number of a layer beside its shape is readable: not under another one, not through the
 * edge of the bed and not over the zero point.
 *
 * Run: `node --test frontend/tests/layer-numbers.test.ts`
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { placeNumbers, type NumberedShape } from '../src/lib/layer-numbers.ts';

const room = { px: 0.5, size: 5.5, bed: { width: 500, height: 300 } };
const shape = (number: number, ...box: [number, number, number, number]): NumberedShape => ({ number, box });
/** Left, top, right, bottom of the figure itself. */
const ink = (at: { number: number | string; x: number; y: number }) => [
	at.x,
	at.y - 0.7 * room.size,
	at.x + String(at.number).length * 0.6 * room.size,
	at.y
];
const apart = (a: number[], b: number[]) => a[2] <= b[0] || b[2] <= a[0] || a[3] <= b[1] || b[3] <= a[1];

test('with room above, it stands above the left corner', () => {
	const [at] = placeNumbers([shape(1, 50, 60, 90, 100)], room);
	assert.deepEqual([at.x, at.y], [51, 58.5]);
});

test('two shapes with the same corner have their numbers beside each other', () => {
	const placed = placeNumbers([1, 2, 3].map((n) => shape(n, 50, 60, 90, 100)), room);
	const all = placed.map(ink);
	assert.ok(apart(all[0], all[1]) && apart(all[1], all[2]) && apart(all[0], all[2]), JSON.stringify(all));
	assert.ok(placed.every((one) => one.y === placed[0].y));
});

test('the same number in the same place stays one number', () => {
	const [a, b] = placeNumbers([shape(1, 50, 60, 90, 100), shape(1, 50, 60, 70, 80)], room);
	assert.equal(a.x, b.x);
});

test('at the edges of the bed it stays on the bed', () => {
	const boxes = [
		[3, 2, 80, 60],
		[495, 100, 540, 140],
		[-20, 100, 40, 140],
		[60, -10, 90, 40]
	] as [number, number, number, number][];
	for (const at of placeNumbers(boxes.map((box, i) => shape(i + 1, ...box)), room)) {
		const [left, top, right] = ink(at);
		assert.ok(left >= 0 && top >= 0 && right <= 500, `${at.number}: ${ink(at)}`);
	}
});

test('a heap at the right edge goes down, not off the bed', () => {
	const placed = placeNumbers([1, 2, 3, 4].map((n) => shape(n, 490, 60, 530, 100)), room).map(ink);
	for (const [i, one] of placed.entries()) {
		assert.ok(one[2] <= 500, JSON.stringify(placed));
		for (const other of placed.slice(i + 1)) assert.ok(apart(one, other), JSON.stringify(placed));
	}
});

test('it makes way for the zero point', () => {
	const zero: [number, number, number, number] = [0, 0, 13, 11];
	const [at] = placeNumbers([shape(1, 2, 2, 80, 60)], { ...room, taken: [zero] });
	assert.ok(apart(ink(at), zero), JSON.stringify(ink(at)));
});

test('a shape wholly off the bed keeps its number with it', () => {
	const [at] = placeNumbers([shape(1, 10, -80, 60, -40)], room);
	assert.equal(at.y, -81.5);
});
