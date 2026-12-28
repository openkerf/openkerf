# Layers panel Implementation Plan

> **For agentic workers:** one builder works this plan task by task; three reviewers who
> did not build it judge the result (see "Review"). Steps use checkbox (`- [ ]`) syntax.

**Goal:** Replace the card list on the Layers tab by a table with one fixed edit area.

**Architecture:** The Layers half of `DesignPanel.svelte` moves to three components:
`LayersPanel` (state, header, table, menus), `LayerRow` (one row, no state of its own) and
`LayerEditor` (the edit area, questions and grid cells included). The rules are plain
functions in `layers.ts` with unit tests. `DesignPanel` keeps the Edit tab only.

**Tech Stack:** Svelte 5 runes, TypeScript, `node --test`, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-28-layers-panel-design.md` — read it whole first;
where this plan is silent, the spec decides.

## Global Constraints

- Follow `CLAUDE.md` and `DESIGN.md`. English is the source language; every message is a
  whole sentence with a semantic key, in `en.ts` and `nl.ts`; numbers go through `Intl`.
- No change in `api/`, in `meerk40t` or in what is burned. If something seems to need it: stop
  and report.
- No new dependency, colour, font or kind of control. Use the tokens and the shared parts
  (`Segmented`, `Menu`, `Icon`, `EmptyState`, `NumberField`, `.fold`, `.btn`).
- Work only in `/Users/jelle/git/openkerf-controller`. **Never commit, push or stash.** Leave
  `.nodeterm/` alone.
- Only the scratch server with `--ruida-emulator` on 127.0.0.1. Never the real controller,
  never a real installation, never start a job.
- Stop only processes you started, by their id. Another session may be using the computer.
- Temporary files go in the scratchpad, or are removed before you report.
- Never weaken or skip a test to get it green. A test that guards the old form is rewritten to
  guard the same promise in the new form; say which and why.
- Sizes: eight layers visible with the edit area open at 1440 × 900, five at 1024 × 768; name
  at least 90 px on the desktop and 66 px on the tablet; text contrast at least 4.5 : 1; touch
  targets 44 px.

## Review Focus

- A layer is removed or changes kind (it gets a **new id**) while it is chosen: the edit area
  follows the new id, or falls back to a layer that exists; it never shows a dead layer.
- A value is being typed when the layer list reloads (websocket, undo) or another row is
  pressed: the number lands on the layer it was typed for, or is dropped, never on another.
- Twenty layers and a 60-character name: the list scrolls, the edit area stays in view, the
  name is cut with its full text in the tooltip, and the numbers still line up.
- A sheet with material but no thickness, or a setting without thickness: never "Tested".
- Shapes from two layers are selected: the edit area shows the first of them in burn order,
  and the rows say tick or dash truthfully.

---

### Task 1: The rules

**Files:** Modify `frontend/src/lib/layers.ts`; Test `frontend/tests/layer-rules.test.ts` (new)

**Produces:**
```ts
export type RowStatus = 'off' | 'empty' | 'hidden' | 'normal';
export function rowStatus(l: { output: boolean; element_ids: string[] }, hidden: boolean): RowStatus;
export function cutsBeforeEngraving(layers: { type: string; output: boolean; element_ids: string[] }[]): boolean;
export type KnownSetting = { preset: Preset; kind: 'tested' | 'own' | 'starting'; inUse: boolean };
export function knownSetting(
  layer: { type: string; speed: number | null; power: number | null; passes: number | null },
  sheet: { material_id: number | null; thickness_mm: number | null } | null,
  machine: string | null,
  presets: Preset[]
): KnownSetting | null;
export function chosenLayer(wanted: string | null, layerIds: string[], selectionLayers: string[]): string | null;
```

- [ ] **Step 1: Failing tests**, one per line:
  - `rowStatus`: off wins over empty, empty over hidden, hidden over normal.
  - `cutsBeforeEngraving`: `[cut, engrave]` true; `[engrave, cut]` false; false when the
    earlier cut or the later engraving is off or empty; `op dots` counts as engraving.
  - `knownSetting`: null without machine, material or sheet thickness; null when the preset has
    no thickness, another machine, another material, or 3 mm against 4 mm; thickness is equal
    within 0.01; operation goes through `OPERATION_LAYER`; `testraster` gives `tested`,
    `handmatig` gives `own`, `geextrapoleerd` and `geimporteerd` give `starting`; tested wins
    over own over starting, then the latest `last_used_at`; `inUse` is true when speed (within
    0.01), power (within 0.1 %, engine per mille against per cent) and passes are equal.
  - `chosenLayer`: a wanted id that exists stays; gone → first selection layer in burn order,
    else first layer; no layers → null.
- [ ] **Step 2:** `node --test frontend/tests/layer-rules.test.ts` fails on the missing exports.
- [ ] **Step 3:** Implement. No other file repeats these rules.
- [ ] **Step 4:** The same command passes; `merge-layer.test.ts` still passes.

### Task 2: The words

**Files:** `en.ts`, `nl.ts`, every page in `docs/` that quotes them; the tests that quote them

Exact labels: `panel.kind.cut` Cut / Snijden; `panel.kind.engrave` Engrave lines / Lijn
graveren; `panel.kind.raster` Engrave area / Vlak graveren; `panel.kind.dots` Dots / Punten.
New short keys for the four-way control: `panel.kind.engraveShort` Lines / Lijn,
`panel.kind.rasterShort` Area / Vlak.

- [ ] **Step 1:** Test in `layer-rules.test.ts`: outside the keys of test grids and the snap
  grid, no `nl` message matches `/raster(laag|lagen|en|t)?\b/i` as a kind of layer, and no `en`
  message matches `/raster layers?/i`. Write the exempt key prefixes in the test.
- [ ] **Step 2:** It fails and lists the messages.
- [ ] **Step 3:** Change them all (layer nouns, right-click menu, Job tab, library operations,
  explanations), so that one thing has one name on every surface. Stored and API values stay.
- [ ] **Step 4:** It passes, and so do `i18n`, `docs`, `one-name` and `layer-types`.

### Task 3: The table

**Files:** Create `LayersPanel.svelte`, `LayerRow.svelte` in `frontend/src/lib/components/`;
modify `DesignPanel.svelte` (remove everything only the Layers half used) and
`routes/+page.svelte` (render `LayersPanel` on the Layers tab); Test
`frontend/tests/layer-table.test.ts` (new, replaces `compact-layer-names.test.ts`)

**Produces:** `LayersPanel` takes from `+page.svelte`: `design, edits, canEdit, library, sheet,
onAssign, onChooseMaterial(layerId), onSheetMaterial(), onLayerChange, onPrune`. `LayerRow`
marks its root `data-layer={id}` and `aria-current` when chosen; columns carry `data-col` =
`chip | name | speed | power | passes | on`.

- [ ] **Step 1:** Failing browser tests at 1440 × 900 and 1024 × 768, both languages, seeded
  with the five layers of `compact-layer-names.test.ts` plus an empty one, and once with 20
  layers and a 60-character name:
  - the left and right edge of every `data-col` is equal over all rows, within 0.5 px;
  - name widths and the number of fully visible rows as in Global Constraints;
  - the second line reads the kind, *does not burn*, *empty* or "Cut, hidden" as the spec says;
  - choosing another row changes no row's top;
  - pressing a speed focuses the speed field of that layer in the edit area (needs Task 4);
  - arrow keys on a focused chip move the layer, and focus stays on that layer;
  - without a token: values are text, no switch, no edit area.
- [ ] **Step 2:** They fail.
- [ ] **Step 3:** Build the material line, the header with the list menu, the rows, the
  selection marks, the wrong-order line with *Put in burn order*, *Add layer*, the empty state
  and the test-grid row. Move the drag code along unchanged in behaviour; the chip is the
  handle, a press without movement chooses the layer. On the tablet the passes column goes and
  passes above 1 stand in the second line. Delete compact/roomy and its localStorage key.
- [ ] **Step 4:** They pass, apart from the focus test.

### Task 4: The edit area

**Files:** Create `LayerEditor.svelte`; modify `actions.ts` (`layerMenu` without
`layer-settings` and its handler); Tests: `layer-table.test.ts`, `layer-editor.test.ts` (new),
`one-fold`, `merge-layer`, `actions`, `fold-units`, `one-number-field`, `one-button`,
`ask-rows`, `bar-and-panel-button`, `machine-fit`, `burns-word`, `one-name`

- [ ] **Step 1:** Failing tests:
  - the edit area stays in view with 20 layers, is at most half the panel, scrolls inside;
  - changing the kind keeps the edit area on the converted layer (new id);
  - a typed speed followed by a press on another row lands on the first layer only;
  - removing the chosen layer shows a layer that exists; the question offers the same choices
    as before, for one layer and for all;
  - *Use* posts to `/api/library/presets/{id}/apply`, after which the line shows a tick; the
    word "Tested" only appears for a `testraster` setting;
  - *Put selection in this layer* appears only with a selection and toggles;
  - *More settings* shows only what the kind and `layerCapabilities` allow; absent when empty;
  - a test-grid row shows its cells here, each with its switch.
- [ ] **Step 2:** They fail.
- [ ] **Step 3:** Build it as the spec describes, with `knownSetting` and `chosenLayer`.
- [ ] **Step 4:** All tests of Tasks 1–4 pass; the rewritten old guards pass.

### Task 5: Handbook, pictures and the whole suite

**Files:** `docs/layers.md`, other pages that describe the panel, `frontend/gauntlet/docs-shots.mjs`
(shots 09, 10, 52 and every shot that shows the panel), `docs/images/`, `DESIGN.md` where it
describes the layer row

- [ ] **Step 1:** Go through the present `docs/layers.md` function by function and write down
  where each one lives now. A function without a place is a fault: repair it.
- [ ] **Step 2:** Rewrite the pages; retake the pictures; look at every changed picture.
- [ ] **Step 3:** Run `npm run check` and `npm run build` in `frontend`, then all frontend tests
  against the scratch server with the new build. Compare failures with the same tests on the
  old build before calling one pre-existing.
- [ ] **Step 4:** Report: files changed, tests rewritten and why, commands with their results,
  measured numbers for each line of "Done when", the function list, and every deviation.

## Review

After the builder: three fresh reviewers, read-only on the source, each with only the spec, this
plan's constraints and the running app. (1) the seven-point bar; (2) function, against the old
`docs/layers.md` in git; (3) keyboard, contrast, touch. Every finding needs a screenshot,
measurement or `file:line`. The builder repairs what is proven; one more look checks the repairs.
The owner decides about committing.
