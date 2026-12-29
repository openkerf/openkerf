# Design round, part 3: wording

Status: approved by the owner on 28 December 2026; built after part 2.
The bar for the whole round is in `2026-12-28-layers-panel-design.md`; points 3 (one word per
concept) and 5 (explanation is the exception) are the subject here.

## Why

The app reads as a technical project that explains itself, not as a product. The owner chose on
28 December 2026: **fixed words and short texts**, not only a replacement of terms.

## What is wrong today, measured

On the catalogue of commit `e3dc799`, plural forms counted separately:

- 2,368 Dutch texts, 18,065 words; 227 texts are longer than 20 words, the longest is 76.
- 258 texts hold at least one word that has to go: the engine in 36, the server in 16, a token in
  14, preset in 67.
- One thing has several names: preset and setting; test grid, test board, board and raster; sheet
  and plate, with "Sheet 1" on a Dutch screen; throwing away and removing.
- Two buttons in one panel read *To origin* (0,0 of the bed) and *To zero point* (of the work).
- The app speaks as "I" in some places and as "we" in others.
- 371 of the 558 places in `api/` that raise a refusal have no translation: 244 have no code, 127
  have a code without a text. They can appear in English on a Dutch screen. Not every one can be
  reached from a screen; that is not measured.
- The app has no way to open the handbook, and the handbook is in English only (68,815 words).

## Approaches

- **A. Words and length** (chosen). Every text is looked at once.
- **B. Words only.** Faster, but the long explanations stay, and those set the tone.
- **C. A simple and an expert mode.** Two texts for everything; twice the upkeep.

## The words

One word per concept, on every surface, in the handbook and in the refusals of the API.

| Concept | English | Dutch | Goes |
|---|---|---|---|
| the third tab | Burn | Branden | Job |
| what the machine is given | job | opdracht | klus; "opdracht" for a command |
| values for a material | material setting; "setting" where the material stands beside it | materiaalinstelling; instelling | preset |
| the board with squares | test grid | testraster | test board, board, raster |
| the material in the machine and its drawing | sheet | vel | plate, plaat |
| its first name | Sheet 1 | Vel 1 | |
| looking before burning | check | controle | pre-flight |
| the key to a protected OpenKerf | access code | toegangscode | token |
| how often a layer burns | passes | herhalingen | passes (Dutch) |
| taking away for good | remove | verwijderen | throw away, discard, clear out |
| the program | OpenKerf, or nothing | OpenKerf, or nothing | engine, server, driver |
| where you draw | bed | bed | canvas |
| the box in the machine | controller | besturing | |
| tracing the outline without burning | Show outline | Omtrek tonen | frame, kader |
| to 0,0 of the bed | To the corner of the bed | Naar de hoek van het bed | origin, oorsprong |
| to the zero point of the work | To the zero point | Naar het nulpunt | |
| moving the head step by step | move | verplaatsen | jog |

The kinds of layer are in part 1, the words for saving and opening in part 2.

MeerK40t keeps its name where it is a fact the reader needs: the credits, and the machine settings
that come from it. "Sheet 1" is shown in the reader's language as long as nobody renamed the sheet;
what is stored does not change.

## How a text is written

1. **Say what it means for the work**, not what the program does. "The engine is running, but no
   machine is attached" becomes "No laser is connected".
2. **Length.** A button: a verb and at most three words. A tooltip: at most 12 words. Help: at most
   20. A refusal or warning: at most 25, what is wrong first and what to do second.
3. **One thought per sentence.** A dash that glues two sentences becomes a full stop.
4. **"You" for the reader, OpenKerf for the program.** No "I" and no "we".
5. **A question names the act and the thing**, says what is lost, and has a verb on its buttons.
6. **An explanation has to earn its place.** If a control needs one, first look whether its name is
   wrong.
7. **Never shorter than true.** What OpenKerf cannot do, has not measured or cannot see stays said.
   Safety and loss of work may break the length rules; each such text is on a list with its reason.

This changes one line in `PRODUCT.md`: the product says what it cannot do, and says why only when
that helps the reader decide.

### Examples

| Now | Then |
|---|---|
| De engine draait, maar er hangt geen machine aan. | Er is geen laser aangesloten. |
| Deze token wordt geweigerd | Deze toegangscode klopt niet. |
| De USB-driver die de engine nodig heeft, ontbreekt op deze computer. | Deze computer mist software voor de USB-verbinding met je laser. |
| Deze klok telt ook langer dan de schatting op de startknop: … (76 words) | Deze tijd kan afwijken van de schatting op de startknop. |
| “{label}” weggooien? De vormen blijven, de instellingen niet. | “{label}” verwijderen? De vormen blijven, de instellingen niet. |

## Where the explanation goes

Since the app cannot open the handbook, nothing a reader needs may move there and vanish.

- Needed to choose or to stay safe: stays on the screen, short.
- Helps to understand: behind the existing *Why?* fold beside the control, at most 40 words, in the
  reader's language.
- Background, measurements and engine detail: the handbook, on the page of that feature.

Every text that is cut is on a list with one of these three places, or "said twice", or "of no use to
a reader" as the reason.

## Refusals

- Every refusal that a screen can cause gets a code and a text in both languages, saying what to do.
  Its numbers travel in the header that exists (`X-OpenKerf-Error-Values`) and are written the way
  the reader writes numbers.
- A refusal that means a fault in OpenKerf itself gets one general sentence, with the technical text
  under the machine's messages, so that it can still be reported.
- Status codes, routes and the conditions under which something is refused do not change.
- A test calls every way to refuse it can find in the code and fails when one has neither a
  translation nor a place on the list "cannot be reached from a screen", with the reason.

## Keeping it so

The word list and the lengths are tests over both catalogues, with the exceptions and their reasons
in the test. The list itself goes into `DESIGN.md`, where a writer looks first.

## Limits

- Texts only: no control moves, appears or goes. Where a text shows that a control is wrong, that is a
  finding for part 4.
- English stays the source language; Dutch is written as Dutch and not translated word for word.
- Stored values and API fields stay. Names a user gave stay. The machine settings that come from
  MeerK40t in English stay English.
- Not here, but worth its own part: opening the handbook from the app, and a Dutch handbook.

## Done when

- The word tests and the length tests pass on both catalogues; every exception has a reason.
- No refusal reachable from a screen appears in English in the Dutch app, shown by the test above.
- Every cut explanation has its place on the list.
- On every tab and in every window, in both languages, at 1440 × 900 and 1024 × 768, no text is cut
  off without a way to read it.
- Every page of the handbook and every picture shows the new words.
- The API and frontend suites pass. Tests that quote old texts follow the new ones and keep guarding
  the same thing.
- The owner has read the list of old and new Dutch texts of the main screens.

## How it is built and judged

After part 2, one screen at a time: Edit, Layers, Burn, material library, test grid, machine setup,
the rest, refusals last. One builder, then three reviewers who did not write the texts:

1. a reader without knowledge of the code, who says per screen what it means and what to do next;
2. a checker of truth, who lays old and new side by side: nothing untrue, no warning lost;
3. a checker of the screens: fit, screen reader names and touch, in both languages.

The builder repairs what they prove; one more look checks the repairs.
