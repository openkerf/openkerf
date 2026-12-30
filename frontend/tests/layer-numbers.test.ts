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

test('one number speaks for its neighbours of the same layer', () => {
	// Four rows of six, 45 px apart: there were 24 numbers.
	const heap = Array.from({ length: 24 }, (_, i) => {
		const [x, y] = [50 + (i % 6) * 22.5, 60 + Math.floor(i / 6) * 22.5];
		return shape(1, x, y, x + 18, y + 18);
	});
	const placed = placeNumbers(heap, room);
	assert.ok(placed.length >= 2 && placed.length <= 8, String(placed.length));
	// Another layer in between has its own.
	assert.ok(placeNumbers([...heap, shape(2, 95, 82.5, 113, 100.5)], room).some((one) => one.number === 2));
});

test('a selected shape has its number, whatever stands beside it', () => {
	const near = [shape(1, 50, 60, 68, 78), { ...shape(1, 72, 60, 90, 78), chosen: true }];
	const placed = placeNumbers(near, room);
	assert.deepEqual(placed.map((one) => one.box[0]), [72]);
});

test('a number does not stand through the line of the shape above', () => {
	const above = shape(1, 50, 60, 68, 78);
	const [, at] = placeNumbers([above, shape(2, 50, 80, 68, 98)], room);
	assert.ok(at.y > 80 && ink(at)[1] > 80, JSON.stringify(at));
	// Within a shape that lies around it there is no line to cross.
	const [, inside] = placeNumbers([shape(1, 20, 20, 200, 200), shape(2, 80, 80, 98, 98)], room);
	assert.equal(inside.y, 78.5);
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

test('a number out of sight does not speak for the shapes that are in sight', () => {
	const pair = [shape(1, 50, 60, 68, 78), shape(1, 72, 60, 90, 78)];
	assert.equal(placeNumbers(pair, room)[0].box[0], 50);
	const placed = placeNumbers(pair, { ...room, view: [60, 0, 300, 200] });
	assert.deepEqual(placed.map((one) => one.box[0]), [72]);
	// Under the ruler there is no room above: inside.
	const [at] = placeNumbers(pair, { ...room, view: [0, 59, 300, 200] });
	assert.ok(at.y > 60);
});
