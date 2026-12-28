/**
 * Removing a layer that still holds shapes: where they go, and how many would stop
 * burning.
 *
 * Run: `node --test frontend/tests/merge-layer.test.ts`.
 *
 * The report: "I cannot delete layers that have objects in them — no message, it simply
 * doesn't do it." The API removed the layer fine (200); the panel drew its question
 * inside the layer's settings fold, so *Remove layer* from the row menu showed nothing.
 * For a layer with shapes it now offers to move them first. These are the two rules that
 * question reads; the source check at the end holds the question where it is always seen:
 * in the edit area, in place of the settings, and not behind *More settings*.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { mergeTarget, shapesOnlyIn } from '../src/lib/layers.ts';

const layer = (id: string, type: string, color: string | null, element_ids: string[] = []) => ({
	id,
	type,
	color,
	element_ids
});

test('the shapes go to the other layer of the same kind and colour first', () => {
	const dup = layer('C2', 'op cut', '#ff0000');
	const list = [
		layer('E1', 'op engrave', '#ff0000'),
		layer('C1', 'op cut', '#0000ff'),
		layer('C3', 'op cut', '#FF0000ff'),
		dup
	];
	assert.equal(mergeTarget(dup, list), 'C3');
});

test('then the same kind, then any other layer, then none', () => {
	const dup = layer('C2', 'op cut', '#ff0000');
	assert.equal(mergeTarget(dup, [layer('E1', 'op engrave', '#ff0000'), layer('C1', 'op cut', '#00ff00'), dup]), 'C1');
	assert.equal(mergeTarget(dup, [layer('E1', 'op engrave', '#ff0000'), dup]), 'E1');
	assert.equal(mergeTarget(dup, [dup]), null);
});

test('only the shapes in no other layer would stop burning', () => {
	const op = layer('C2', 'op cut', null, ['a', 'b', 'c']);
	const elements = [
		{ id: 'a', operation_ids: ['C2'] },
		{ id: 'b', operation_ids: ['C2', 'E1'] },
		{ id: 'c', operation_ids: ['C2'] },
		{ id: 'd', operation_ids: [] }
	];
	assert.equal(shapesOnlyIn(op, elements), 2);
});

test('the removal question is not drawn inside a fold', () => {
	const read = (name: string) =>
		readFileSync(new URL(`../src/lib/components/${name}`, import.meta.url), 'utf8');
	const panel = read('LayersPanel.svelte');
	const markup = panel.slice(panel.lastIndexOf('</script>'), panel.indexOf('<style>'));
	const area = markup.indexOf('class="layer-editor"');
	const question = markup.indexOf('{#if asking}');
	const settings = markup.indexOf('<LayerEditor');
	assert.ok(area > 0 && area < question, 'the question has its own block in the edit area');
	// Instead of the settings: the other branch of the same {#if}, and no fold around it.
	assert.ok(question < settings, 'the question comes after the settings');
	assert.match(markup.slice(question, settings), /\{:else if chosenOp\}/);
	assert.doesNotMatch(markup, /<details/, 'a fold in the panel');
	assert.doesNotMatch(read('LayerEditor.svelte'), /panel\.drop\./, 'the question is in the settings');
	// The row menu and the menu of the edit area are one menu, and it opens the question.
	assert.equal((panel.match(/remove: \(\) => ask\(op\)/g) ?? []).length, 1);
	assert.match(markup, /onMenu=\{\(event\) => rowMenu\(event, op\)\}/);
	assert.match(markup, /onMenu=\{\(button\) => \{[\s\S]*?openLayerMenu\(op/);
});
