/** Where a test grid goes when there is work on the bed already. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { freeSpot, overlaps, type Box } from '../src/lib/free-spot.ts';

const ROOM = { width: 500, height: 300 };
const free = (spot: { x: number; y: number } | null, size: { width: number; height: number }, taken: Box[]) => {
	assert.ok(spot);
	const here = { ...spot, ...size };
	assert.ok(here.x >= 0 && here.y >= 0);
	assert.ok(here.x + here.width <= ROOM.width && here.y + here.height <= ROOM.height);
	for (const one of taken) assert.equal(overlaps(here, one), false, JSON.stringify([here, one]));
};

test('beside the work, and under it when there is no room beside it', () => {
	const size = { width: 70, height: 60 };
	const left = [{ x: 0, y: 0, width: 200, height: 100 }];
	free(freeSpot(size, left, ROOM), size, left);
	assert.equal(freeSpot(size, left, ROOM)?.y, 5);
	const wide = [{ x: 0, y: 0, width: 480, height: 100 }];
	free(freeSpot(size, wide, ROOM), size, wide);
	assert.ok((freeSpot(size, wide, ROOM)?.y ?? 0) >= 100);
});

test('a gap that is just large enough is found, one that is not is not', () => {
	const around = [
		{ x: 0, y: 0, width: 200, height: 300 },
		{ x: 280, y: 0, width: 220, height: 300 }
	];
	const size = { width: 70, height: 60 };
	free(freeSpot(size, around, ROOM), size, around);
	assert.equal(freeSpot({ width: 81, height: 60 }, around, ROOM), null);
	assert.equal(freeSpot({ width: 501, height: 10 }, [], ROOM), null);
	assert.deepEqual(freeSpot({ width: 498, height: 10 }, [], ROOM), { x: 0, y: 0 });
});

test('the size may be a box that lies somewhere already', () => {
	const there = { x: 20, y: 20, width: 56, height: 55 };
	const taken = [{ x: 40, y: 40, width: 80, height: 50 }];
	const spot = freeSpot(there, taken, ROOM);
	free(spot, { width: 56, height: 55 }, taken);
	assert.notDeepEqual(spot, { x: 20, y: 20 });
});

test('a bed with 800 shapes is answered at once', () => {
	const taken = Array.from({ length: 800 }, (_, i) => ({
		x: (i % 40) * 12,
		y: Math.floor(i / 40) * 12,
		width: 10,
		height: 10
	}));
	const size = { width: 70, height: 50 };
	const from = performance.now();
	free(freeSpot(size, taken, ROOM), size, taken);
	assert.ok(performance.now() - from < 200);
});
