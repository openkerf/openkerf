/**
 * The source catalogue. English, and the only complete one by definition.
 *
 * Rules for editing this file:
 *
 * - **Keys are semantic**, grouped by the surface they live on. Rewording the
 *   English costs one line here instead of a rename across the app.
 * - **Placeholders are `{name}`**, never positional. A translator moving a
 *   number to the other end of a sentence should not have to count.
 * - **A count gets `{ one, other }`.** Do not build "1 shape(s)" by hand; the
 *   runtime picks the variant and Dutch needs a different split than English.
 * - **Never assemble a sentence from fragments in the markup.** Word order is
 *   not a constant across languages, and a translator handed half a clause
 *   cannot do anything with it. One key per sentence.
 * - **Units stay outside the message** where they are the same everywhere
 *   (mm, %, mm/s); the number formatting is the runtime's job, because 3.5 and
 *   3,5 are the same length but not the same number.
 *
 * Adding a language: copy this file, translate the values, add it to
 * `LANGUAGES` and `CATALOGUES` in `index.svelte.ts`. The types then refuse to
 * compile until every key is present, and `frontend/tests/i18n.test.ts` checks
 * that the placeholders survived the translation.
 */
export const en = {
	// ── App ────────────────────────────────────────────────────────────────────
	'app.name': 'OpenKerf',
	'app.language': 'Language',

	// ── Top bar ────────────────────────────────────────────────────────────────
	'topbar.machine.setup': 'Set up machine',
	'topbar.machine.busy': 'You can set up the machine when the job is done',
	'topbar.material.choose': 'Choose material',
	'topbar.material.short': 'Material',
	'topbar.material.none': 'This sheet has no material yet. Click to choose one.',
	'topbar.material.isThickness': 'This sheet is {material}, {thickness}. Click to change it.',
	'topbar.material.noThickness':
		'This sheet is {material}, thickness not entered. Click to change it.',
	'topbar.project.aria': 'Project {name}: open, save and add',
	'topbar.project.name': 'Name of the project',
	'topbar.project.rename': 'Change the name “{name}”',
	'topbar.project.new': 'New',
	'topbar.project.open': 'Open…',
	'topbar.project.save': 'Save',
	'topbar.project.saveAs': 'Save a copy…',
	'topbar.project.versions': 'Previous versions…',
	'topbar.project.hint': 'Design, sheets, materials and machine profiles in one file.',
	'topbar.project.untitled': 'Untitled',

	// ── Whether the project is saved, beside its name ───────────────────────────
	'keeping.saving': 'Saving…',
	'keeping.saved': 'Saved',
	'keeping.failed': 'Not saved',
	'keeping.of': '{name}: {state}',
	'keeping.failed.notice': 'The latest changes are not saved. {reason}',
	'keeping.retry': 'Try again',
	'keeping.leave': 'The latest changes are not saved. If you leave now, you lose them.',
	'keeping.ask.title': 'The latest changes are not saved',
	'keeping.ask.body': '{reason} If you go on now, you lose the latest changes in “{name}”.',
	'keeping.ask.failed': 'Saving still fails.',
	'keeping.ask.discard': 'Go on without saving',
	'api.project.diskFull': 'The disk is full. Make some room; OpenKerf keeps trying.',
	'api.project.noRights': 'OpenKerf may not write in the projects folder. Check the rights of that folder; OpenKerf keeps trying.',
	'api.project.notWritten': 'The project file cannot be written. OpenKerf keeps trying.',
	'api.project.notSaved': 'The latest changes cannot be saved, so they would be lost. Solve that first, or go on without them.',
	'api.project.badName': 'A project name has at most {max} characters, no dot at the start or end, none of / \\ : * ? " < > | and is no Windows name like CON.',
	'api.job.stoppedBeforeStart': 'You pressed Stop before the job had started, so it was not started.',
	'api.job.workChanged': 'The work on the bed has changed since you looked at it, so nothing was sent. Look at what is there now, then try again.',
	'api.project.bedChanged': 'This change was not made, because the work on the bed changed in the meantime. Do it again if you still want it.',
	'api.project.stillBusy': 'Something else is still busy, so this has not been done. Try it again.',
	'api.project.stopping': 'OpenKerf is stopping, so this change was not made.',
	'api.project.exists': 'A project called “{name}” already exists. Choose another name.',
	'api.project.missing': 'There is no project called “{name}” any more.',
	'api.project.damaged': 'This project file is damaged and cannot be opened. What you had open is still there.',
	'api.project.noPicture': 'This project has no picture yet.',
	'api.project.gone': 'This project has been removed for good.',
	'api.project.notOpen': 'Open this project first; then you can go back to a version of it.',
	'api.project.versionMissing': 'This version is no longer there. Choose another one.',

	// ── The window that opens a project ─────────────────────────────────────────
	'projects.title': 'Open',
	'projects.fromComputer': 'From this computer…',
	'projects.fromComputer.title': 'Open an OpenKerf project, or start with an SVG, DXF or image',
	'projects.search': 'Search projects',
	'projects.search.none': 'No project has “{words}” in its name.',
	'projects.loading': 'Loading your projects…',
	'projects.unread': 'Your projects cannot be read now. Try again later.',
	'projects.empty.title': 'No projects yet',
	'projects.empty': 'Everything you draw is saved here automatically.',
	'projects.current': 'Open now',
	'projects.open': 'Open “{name}”, saved {when}',
	'projects.more': 'More for “{name}”',
	'projects.rename': 'Rename',
	'projects.rename.to': 'New name for “{name}”',
	'projects.rename.same': 'This is already the name',
	'projects.duplicate': 'Duplicate',
	'projects.download': 'Download',
	'projects.delete': 'Delete',
	'projects.delete.ask': 'Delete “{name}” and its previous versions?',
	'projects.delete.askOpen':
		'Delete “{name}” and its previous versions? It is open now, so the bed becomes empty.',
	'projects.deleted': '“{name}” is deleted. You can undo this until you close this window.',
	'projects.undo': 'Undo',

	// ── Giving a name ───────────────────────────────────────────────────────────
	'nameProject.title': 'Save',
	'nameProject.body': 'Give this project a name. After that it is saved automatically.',
	'nameProject.name': 'Name',
	'nameProject.save': 'Save',
	'nameProject.copy.title': 'Save a copy',
	'nameProject.copy.body': 'You continue in the copy. “{name}” stays as it is now.',
	'nameProject.copy.save': 'Save copy',

	// ── Previous versions ───────────────────────────────────────────────────────
	'versions.title': 'Previous versions of “{name}”',
	'versions.help': 'OpenKerf first saves what you have now, so you can come back to it here.',
	'versions.loading': 'Loading the previous versions…',
	'versions.empty.title': 'No previous versions yet',
	'versions.empty': 'OpenKerf keeps one while you work, and each time you press Save.',
	'versions.restore': 'Restore this version',
	'versions.copy': 'Open as a copy',
	'versions.restored': 'The version of {when} is back. What you had is under Previous versions.',

	'topbar.add': 'Add a design…',
	'topbar.add.title': 'Add a file to this sheet: SVG, DXF, RD, G-code or image',
	'topbar.add.aria': 'Choose a design to add to this sheet',
	'topbar.export': 'Export',
	'topbar.export.project': 'OpenKerf project',
	'topbar.export.sheet': 'This sheet as SVG',
	'topbar.frame': 'Show outline',
	'topbar.frame.short': 'Outline',
	'topbar.frame.title': 'Moves the head around your work, without burning',
	'topbar.frame.cannot': 'OpenKerf cannot move this machine',
	'topbar.frame.noServer': 'This needs a connection to OpenKerf',

	// ── Transport (top bar, panel, status bar all read these) ──────────────────
	'transport.pause': 'Pause',
	'transport.pause.title': 'Pause the job (Pause)',
	'transport.pause.unsupported':
		'OpenKerf cannot pause this machine. Use the button on the machine.',
	'transport.pause.nothing': 'There is nothing to pause',
	'transport.resume': 'Resume',
	'transport.resume.title': 'Go on where it stopped (Pause)',
	'transport.stop': 'Stop',
	'transport.stop.onMachine': 'Stop on the machine',
	'transport.stop.now': 'Stop the job right away ({key})',
	'transport.stop.armed': 'No job is running now ({key})',
	'transport.noServer': 'No connection to OpenKerf, so this button does nothing now',
	'transport.noServer.stop': 'Use the emergency stop on the machine; this button cannot stop it',
	'transport.noServer.pause': 'You can only pause on the machine itself now',
	'transport.noServer.resume': 'You can only resume on the machine itself now',

	// ── Tool rail ──────────────────────────────────────────────────────────────
	'rail.aria': 'Tools',
	'rail.needsToken': '{label}: enter the access code first',
	'rail.tool.select': 'Select',
	'rail.tool.nodes': 'Nodes: select a shape, then drag its points',
	'rail.tool.nodes.short': 'Nodes',
	'rail.tool.rect': 'Rectangle',
	'rail.tool.circle': 'Ellipse',
	'rail.tool.line': 'Line',
	'rail.tool.pen': 'Pen: click for a corner, drag for a curve, Enter to finish',
	'rail.tool.pen.short': 'Pen',
	'rail.tool.point': 'Point, for a dots layer',
	'rail.tool.text': 'Text',
	'rail.tool.measure': 'Measure',
	'rail.placeImage': 'Place image',
	'rail.generators': 'Generators: repeats, boxes, codes and more',
	'rail.generators.short': 'Generators',
	'rail.clipart': 'Search clipart in public collections',
	'rail.series': 'Series: one design with different text on each copy',
	'rail.series.short': 'Series',
	'rail.library.short': 'Material',
	'rail.more': 'More',
	'rail.more.aria': 'More tools',
	'menu.point': 'Point of a path',
	'menu.bed': 'The bed',
	'rail.group.tools': 'Tools',
	'rail.group.add': 'Add',
	'rail.group.file': 'File',
	'rail.group.windows': 'Windows',

	// ── Status bar ─────────────────────────────────────────────────────────────
	'status.head': 'head',
	'status.mouse': 'mouse',
	'status.lastSeen': 'last seen',
	'status.noJob': 'no job',
	'status.remaining': '{remaining} left',
	'status.total': 'total {total}',
	'status.estimated': '~{total} estimated',
	// A Ruida's progress is its burning time over the cut plan's estimate (the
	// controller does not report how far it has got), so its times say so.
	'status.remaining.estimated': '~{remaining} left (estimate)',
	'status.total.estimated': 'total ~{total}',
	'status.pastEstimate': 'taking longer than the estimate of {total}',
	'status.restart.title': 'OpenKerf has restarted',
	'status.restart.body':
		'This page still shows the design from before. Reload to see what is open now.',
	'status.restart.reload': 'Reload',
	'status.machine.unknown': 'Machine unknown',
	'status.machine.notConnected': 'Machine not connected',
	'status.machine.connectionUnknown': 'Connection unknown',
	'status.machine.connected': 'Connected to the laser',
	'status.machine.connectionUnknown.hint':
		'OpenKerf cannot see whether the laser is connected. Check that first.',
	'status.machine.connectedShared': 'Connected, but not alone',
	'status.machine.secondClient.title': 'Another program seems to use this laser',
	'status.machine.secondClient.body':
		'{unanswered} of the last {asked} status questions got no answer. Close the other program: this controller can serve only one.',
	'status.machine.secondClient.ack':
		'The controller took {ms} ms to respond. With one program that takes a few milliseconds.',
	'status.connect': 'Connect',
	'status.connect.busy': 'Connecting…',
	'status.connect.title': 'Connect to the laser. Nothing moves.',
	'status.disconnect': 'Disconnect',
	'status.disconnect.busy': 'Disconnecting…',
	'status.disconnect.title': 'Release the laser, for example for another program',
	'status.disconnect.ask':
		'Disconnect from the laser? It can change while disconnected, so check it before you connect again.',
	'status.disconnect.keep': 'Stay connected',
	'status.openkerf.live': 'Connected to OpenKerf',
	'status.openkerf.away': 'No connection to OpenKerf',
	'status.openkerf.live.title': 'This page is connected to OpenKerf',
	'status.openkerf.away.title': 'What you see is the last known state',

	// ── Machine state ──────────────────────────────────────────────────────────
	'machine.state.offline': 'Offline',
	'machine.state.unplugged': 'Not connected',
	'machine.hint.unknown':
		'OpenKerf cannot see whether the laser is connected. Check it before you start.',
	'machine.state.ready': 'Ready',
	'machine.state.busy': 'Busy',
	'machine.state.paused': 'Paused',
	'machine.state.alarm': 'Alarm',
	'machine.hint.offline': 'There is no connection to OpenKerf. Check whether it is still running.',
	'machine.hint.unplugged': 'The laser is not connected. Check the machine and its connection.',
	'machine.hint.alarm': 'The machine reports an alarm. Unlock it before you start anything.',

	// ── The job ────────────────────────────────────────────────────────────────
	'job.label.operations': {
		one: '1 operation',
		other: '{n} operations'
	},
	'job.label.unnamed': 'Unnamed job',
	'job.move.head': 'Move head',
	'job.move.home': 'Home',
	'job.move.setOrigin': 'Set zero point',
	'job.move.unknown': 'Movement of the machine',
	'job.move.to': '{what} to {x} × {y}',
	'axis.speed': 'Speed',
	'axis.power': 'Power',
	'axis.interval': 'Interval',
	'job.status.paused': 'Paused',
	'job.status.running': 'Busy',
	'job.status.queued': 'In the queue',
	'job.status.done': 'Done',
	'job.phase.nothing.title': 'Nothing to burn',
	'job.phase.nothing.body': 'The bed is empty. Draw something, or add a design.',
	'job.phase.ready.title': 'Ready to start',
	'job.phase.ready.body': 'Go through the checks, then start.',
	'job.phase.queued.title': 'In the queue',
	'job.phase.queued.body':
		'The machine has not taken the job yet. If this lasts longer than a few seconds, check the connection.',
	'job.phase.burning.title': 'Burning',
	'job.phase.burning.body': 'Stay with the machine and keep the stop button within reach.',
	'job.phase.paused.title': 'Paused',
	'job.phase.paused.body': 'The head stands still. Resume to go on where it stopped.',
	'job.phase.done.title': 'Done',
	'job.phase.done.body': 'The work is finished. It stays in the queue until you clear it.',

	// ── Action bar ─────────────────────────────────────────────────────────────
	'bar.aria': 'Edit',
	'bar.history': 'History',
	'bar.alignH': 'Align, horizontal',
	'bar.alignV': 'Align, vertical',
	'bar.arrange': 'Arrange',
	'bar.more': 'More',
	'bar.more.aria': 'More actions',
	'bar.more.title': 'All actions. You can also right-click a shape.',
	'bar.selection.none': 'Select a shape on the bed',
	'bar.selection.count': { one: '1 shape selected', other: '{n} shapes selected' },

	// ── Operations (menus, action bar, keyboard — all read these) ──────────────
	'action.cut': 'Cut',
	'action.copy': 'Copy',
	'action.paste': 'Paste',
	'action.pasteHere': 'Paste here',
	'action.duplicate': 'Duplicate',
	'action.delete': 'Remove',
	'action.selectAll': 'Select all',
	'action.clearSelection': 'Deselect',
	'action.undo': 'Undo',
	'action.redo': 'Redo',
	'action.align': 'Align and distribute',
	'action.align.left': 'Align left',
	'action.align.centerH': 'Centre horizontally',
	'action.align.right': 'Align right',
	'action.align.spaceH': 'Distribute horizontally',
	'action.align.top': 'Align top',
	'action.align.centerV': 'Centre vertically',
	'action.align.bottom': 'Align bottom',
	'action.align.spaceV': 'Distribute vertically',
	'action.group': 'Group',
	'action.ungroup': 'Ungroup',
	'action.mirrorH': 'Mirror horizontally',
	'action.mirrorV': 'Mirror vertically',
	'action.rotate': 'Rotate',
	'action.rotateLeft': '90° anticlockwise',
	'action.rotateRight': '90° clockwise',
	'action.rotate180': '180°',
	'action.combine': 'Combine',
	'action.union': 'Union',
	'action.difference': 'Subtract',
	'action.intersection': 'Intersection',
	'action.xor': 'Exclude',
	'action.path': 'Edit path',
	'action.offset': 'Offset…',
	'action.simplify': 'Simplify',
	// Locking: the shapes you must not touch are the ones you touch by accident.
	'action.duplicates': 'Remove duplicates…',
	'duplicates.title': 'Shapes on top of each other',
	'duplicates.none': 'No shapes lie on top of each other.',
	'duplicates.found': {
		one: 'One shape lies on top of another. If you remove it, the oldest one stays.',
		other: '{n} shapes lie on top of another one, in one place. If you remove them, the oldest one stays.'
	},
	'duplicates.foundSpread':
		'{n} shapes lie on top of another one, in {stacks} places. The oldest one stays in each place.',
	'duplicates.why': 'A duplicate burns the same line twice.',
	'duplicates.skipped': {
		one: 'One shape was not compared, because an image or a group has no outline.',
		other: '{n} shapes were not compared, because images and groups have no outline.'
	},
	'duplicates.remove': 'Remove {n}',
	'notice.duplicates.removed': {
		one: '1 duplicate removed.',
		other: '{n} duplicates removed.'
	},
	'action.lock': 'Lock',
	'action.unlock': 'Unlock',
	'reason.locked': 'This shape is locked',
	'reason.someLocked': '{n} of the selected shapes are locked',
	'notice.lock.locked': {
		one: '1 shape locked. Unlock it to move, resize or remove it.',
		other: '{n} shapes locked. Unlock them to move, resize or remove them.'
	},
	'notice.lock.unlocked': {
		one: '1 shape unlocked.',
		other: '{n} shapes unlocked.'
	},
	'panel.locked': 'Locked',
	'panel.locked.body':
		'You cannot move, resize or remove it. You can change its layer, colour and bridges.',
	'action.nest': 'Nest',
	'action.split': 'Split into separate shapes',
	'action.splitInto': 'Split into {n} shapes',
	'action.hatch': 'Hatch',
	'action.wobble': 'Wobble',
	'action.corners': 'Corners…',
	'action.bridges': 'Add bridges (4 × 2 mm)',
	'action.bridgesOff': 'Remove bridges',
	// Making a stencil: the two settings, and what the app found before you choose them.
	'stencil.title': 'Make a stencil',
	'stencil.why':
		'In a stencil, the inside of an O is a loose part. OpenKerf finds these parts, called islands, and connects them to the sheet with bridges.',
	'stencil.looking': 'Looking for loose parts…',
	// Two counts, and `t()` has one plural slot — it reads `n`. So two whole sentences, each
	// with its own count, rather than one sentence that says "1 islands" or "1 bridges".
	// Measured before this: with the island count passed as `{islands}` the selector saw no
	// `n` at all, read it as zero, and put every single island in the plural.
	'stencil.found.islands': {
		one: 'One island would fall out.',
		other: '{n} islands would fall out.'
	},
	'stencil.found.bridges': {
		one: 'One bridge goes in.',
		other: '{n} bridges go in.'
	},
	'stencil.crossing': 'The shortest bridge is {mm} long.',
	'stencil.nothingToBridge': 'Nothing falls out of this shape, so it needs no bridges',
	'stencil.unbridged': {
		one: 'One island is too small for this bridge width and will fall out. Try a narrower bridge.',
		other: '{n} islands are too small for this bridge width and will fall out. Try a narrower bridge.'
	},
		'stencil.open': {
			one: 'One line is not closed, so it is not certain what falls out. Close it or leave it out.',
			other: '{n} lines are not closed, so it is not certain what falls out. Close them or leave them out.'
		},
'stencil.wide': 'The bridge is wider than the gap, so it will look like a solid block.',
	'stencil.bridge': 'Bridge width',
	'stencil.per': 'Bridges per island',
	// The button repeats what you asked for, the way the corners and the offset buttons do,
	// in the idiom the bridges row already uses: "(4 × 2 mm)".
	// Without a report there is no count to name, and "(0 × 3 mm)" on a button that is
	// switched off reads as a promise of nothing. The plain wording stands until the
	// measurement comes back.
	'stencil.apply.plain': {
		one: 'Add bridges',
		other: 'Bridge {n} shapes'
	},
	'stencil.apply': {
		one: 'Add bridges ({bridges} × {mm} mm)',
		other: 'Bridge {n} shapes ({bridges} × {mm} mm)'
	},
	'action.stencil': 'Make a stencil…',
	'explain.stencil': 'Keeps loose parts in the sheet, such as inside an O',
	'explain.library': 'Speed and power per material and thickness, for your own laser',
	'explain.testGrid': 'Burn squares, take a photo and pick the best one as setting',
	'action.fill': 'Fill',
	'action.unfill': 'Remove fill',
	// "Burn only once": one row, two wordings, for a jig frame in a series. The word is
	// "plate" and not "row", because what the reader is holding is a plate.
	'action.burnOnce': 'First sheet only',
	'action.burnEvery': 'Burn on every sheet',
	'action.layer': 'Layer',
	'action.onlyCut': 'Cut layer only',
	'action.onlyEngrave': 'Line layer only',
	'action.onlyRaster': 'Area layer only',
	'action.toSheet': 'Move to another sheet',
	'action.editText': 'Edit text…',
	'action.crop': 'Crop',
	'action.uncrop': 'Undo crop',
	'action.vectorise': 'Vectorise',
	'action.view': 'View',
	'action.zoomAll': 'Show everything',
	'action.zoomSelection': 'Show the selection',
	'action.zoomBed': 'Show the whole bed',
	'action.zoomHundred': '100 % (actual size)',
	'action.snap': 'Snap',
	'action.layerNumbers': 'Show layer numbers',
	'action.rescue': 'Move design to bed',
	// Node editing (P1). "Curve" and "corner" and not "quadratic" and "straight": the word
	// on the row is the thing that happens to the line, not the name of the maths.
	'action.nodeAdd': 'Add node',
	'action.nodeCurve': 'Make this a curve',
	'action.nodeCorner': 'Make this straight',
	'action.nodeRemove': 'Remove node',

	// ── Why an operation cannot run now ────────────────────────────────────────
	'reason.needsToken': 'Enter the access code first',
	'reason.busy': 'OpenKerf is still busy with something else',
	'reason.needsName': 'Type a name first',
	'reason.needsProjectName': 'Type a name for the project first',
	'reason.nameReserved': 'Windows does not allow this name. Choose another one.',
	'reason.nameTaken': 'There is already a project called “{name}”. Choose another name.',
	'reason.noProjectYet': 'Draw or add something first',
	'reason.needsText': 'Type a text first',
	'reason.needsQuery': 'Type at least two letters',
	'reason.needsMaterial': 'Choose a material first',
	'reason.noneYet': 'There is nothing here yet',
	'reason.stillReading': 'OpenKerf is still reading the photo',
	'reason.notLoaded': 'Nothing has been read yet',
	'reason.pickShape': 'Select a shape first',
	'reason.needsTwo': 'Select at least two shapes',
	'reason.needsThree': 'Select at least three shapes',
	'reason.notInGroup': 'The selection is not in a group',
	'reason.noBridges': 'A line, text or image cannot have bridges',
	'reason.noList': 'Add a list in the Series window first',
	'reason.onePiece': 'This shape is one piece',
	'reason.clipboardEmpty': 'The clipboard is empty',
	'reason.nothingSelected': 'Nothing is selected',
	'reason.bedEmpty': 'The bed is empty',
	'reason.layerEmpty': 'This layer is empty',
	'reason.alreadyFirst': 'This layer already burns first',
	'reason.alreadyLast': 'This layer already burns last',
	'reason.pickNode': 'Click a node first',
	'reason.nodeIsLast': 'This is the last node; nothing comes after it',
	'reason.nodeOpenTwo': 'A line needs two nodes',
	'reason.nodeClosedThree': 'A closed shape needs three nodes',

	// ── What an operation means, when nothing is in the way ────────────────────
	'explain.group': 'The shapes then move together',
	'explain.mirrorH': 'Left becomes right. Click again to undo it.',
	'explain.mirrorV': 'Top becomes bottom. Click again to undo it.',
	'explain.combine': 'Makes one path out of the separate shapes',
	'explain.nest': 'Puts the shapes close together to save material',
	'explain.hatch': 'Fills the shape with lines. From an area layer: 20 mm/s, 100%.',
	'explain.wobble': 'Makes the line curl. From an area layer: 20 mm/s, 100%.',
	'explain.offset': 'Draws a new outline around or inside the shape',
	'explain.corners': 'Round or chamfer the corners, with a preview',
	'explain.bridges': 'Leaves small gaps in the cut, so the part stays in place',
	'explain.bridgesOff': 'The cut closes again and the part comes loose',
	'explain.fill': 'An area layer then burns the whole area, not only the outline',
	'explain.unfill': 'Without a fill, an area layer burns only the outline',
	'explain.burnOnce': 'Burns only on the first sheet of a series, like a jig',
	'explain.burnEvery': 'This shape burns on every sheet of the series again',
	'explain.crop': 'Then drag a box over the image',
	'explain.vectorise': 'Turns the image into paths',
	'explain.pasteHere': 'The top left corner lands where you clicked',
	'explain.snap': 'To the grid and other shapes. Hold Alt to skip it once.',
	'explain.rescue': 'Also what lies off screen, where you cannot click it',
	'explain.burns': 'When this is off, the layer is not burned',
	'explain.visible': 'Changes only what you see, not what burns',
	'explain.layerMaterial': 'Pick a speed and power from the material library for this layer',
	'explain.layerRemove': 'The shapes stay on the bed',
	'explain.nodeAdd': 'Halfway to the next node. Double-click the line to choose the spot.',
	'explain.nodeCurve': 'The line stays put and gets a handle to bend it',

	// ── The menu on a layer row ───────────────────────────────────────────────
	'layerMenu.selectShapes': {
		one: 'Select its shape',
		other: 'Select its {n} shapes'
	},
	'layerMenu.putIn': 'Put selection in layer',
	'layerMenu.takeOut': 'Take out the selection',
	'layerMenu.burns': 'Burn this layer',
	'layerMenu.visible': 'Show on the bed',
	'layerMenu.earlier': 'Burn earlier',
	'layerMenu.later': 'Burn later',
	'layerMenu.material': 'Choose material setting…',
	'layerMenu.remove': 'Remove layer',

	// ── Camera ────────────────────────────────────────────────────────────────
	'camera.button': 'Camera',
	'camera.title': 'Camera view of the bed',
	'camera.opacity': 'Visibility of the camera view',
	'camera.calibrate': 'Align',
	'camera.recalibrate': 'Align again',

	// ── Shared wording ────────────────────────────────────────────────────────
	'common.cancel': 'Cancel',
	'common.dismiss': 'Close message',
	'common.done': 'Done',
	'common.save': 'Save',
	'common.remove': 'Remove',
	'common.close': 'Close',
	'common.back': 'Back',
	'common.busy': 'Working…',
	'common.more': 'More',
	'common.why': 'Why?',
	// The − and + of a number field, named after the field itself.
	'field.decrease': 'Decrease {label}',
	'field.increase': 'Increase {label}',


	// ── Window titles ─────────────────────────────────────────────────────────
	'notifications.title': 'Notifications',
	'sheetMaterial.title': 'Material of this sheet',
	'library.title': 'Material library',
	'testgrid.title': 'Test grid',
	'series.title': 'Series',

	// ── Panel tabs ─────────────────────────────────────────────────────────────
	'tabs.edit': 'Edit',
	'tabs.layers': 'Layers',
	'tabs.job': 'Burn',
	'tabs.notifications.on': 'Notifications are on',
	'tabs.notifications.off': 'Notifications are off',
	'panel.aria': 'Properties',
	'panel.collapse': 'Collapse panel',
	'panel.expand': 'Expand panel',
	'panel.rotate.step': 'Rotate {angle}°',
	'panel.rotate.stepAria': 'Rotate {angle} degrees',
	// The caption of a text, quoted, for when the name above it had to cut it short.
	// The quotation marks live here and only here — they used to be hard-coded in the
	// markup as well, and a language that quotes differently could only fix one of them.
	'panel.textValue': '“{text}”',
	// A selection whose shapes are in different kinds of layer: the sentence that would
	// otherwise be said is true of some of them. `{n}` is how many are not cut, because
	// that is the number the verb follows; `{shapes}` is the whole selection.
	'panel.bridges.offSome': {
		one: 'No bridges. 1 of these {shapes} shapes is not in a cut layer; the others can come loose.',
		other: 'No bridges. {n} of these {shapes} shapes are not in a cut layer; the others can come loose.'
	},
	'panel.bridges.notCutSome': {
		one: '1 of these {shapes} shapes is not in a cut layer. Bridges do nothing there.',
		other: '{n} of these {shapes} shapes are not in a cut layer. Bridges do nothing there.'
	},
	'panel.size.widthPositive': 'The width must be more than 0 mm.',
	'panel.size.heightPositive': 'The height must be more than 0 mm.',
	// ── Canvas ────────────────────────────────────────────────────────────────────
	'canvas.headUnknown': 'Position of the laser head unknown',
	'canvas.headAt': 'Laser head at {x} by {y} millimetres',
	'canvas.selectShape': 'Select {name}',
	'canvas.dragEndpoint': 'Drag endpoint {n}',
	'canvas.dragNode': 'Drag node {n}',
	'canvas.dragHandle': 'Drag the handle of piece {n}',
	'canvas.pen.hint':
		'Click for a corner, drag for a curve. Enter finishes, Backspace removes the last point, Escape stops.',
	'canvas.nodes.hint':
		'Double-click the line for a new node. On a node: Delete removes it, Shift+U curves, Shift+L straightens.',
	'canvas.layerNumbers.on': 'Layer numbers are on',
	'canvas.layerNumbers.off': 'Layer numbers are off',
	'canvas.snap.on': 'Snapping is on. Hold Alt to skip it once.',
	'canvas.snap.off': 'Snapping is off. Hold Alt to use it once.',
	'canvas.bedSize': 'bed {width} × {height} mm',
	'canvas.empty.body': 'Add a design, open a project, or draw with the tools on the left.',
	'canvas.deeper': 'Shape {index} of {total} under the pointer. Alt+click selects the next one.',
	'canvas.under': 'Under the pointer',
	// Numbered by depth, so two shapes of the same kind and size are still two
	// different rows — and the number is the one the hint counts with.
	'canvas.under.item': '{index}. {name} · {width} × {height} mm',
	'canvas.nodes.pickOne': 'Click the shape whose nodes you want to edit.',
	'canvas.nodes.tooMany':
		'You can edit the nodes of one shape at a time; {n} are selected. Click one of them.',
	'canvas.nodes.noPoints':
		'This shape has no nodes. Turn it into a path first with Combine, in the panel on the right.',
	'canvas.nodes.failed':
		'The nodes of this shape cannot be read. Click it again. If it keeps failing, OpenKerf is not responding.',
	'canvas.trace': 'Measured path of the head, including the jumps between shapes.',
	'canvas.traceProgress': 'The ring around the head shows {percent}%.',
	'canvas.traceProgressEstimated': 'The ring around the head shows {percent}%, an estimate.',
	'canvas.outsideBed': {
		one: 'One shape lies outside the bed. The head cannot reach it.',
		other: '{n} shapes lie outside the bed. The head cannot reach them.'
	},
	'canvas.outsideSheet': {
		one: 'One shape lies outside {sheet}. There is no material there.',
		other: '{n} shapes lie outside {sheet}. There is no material there.'
	},
	'canvas.theSheet': 'the sheet',
	'canvas.burnsHere': 'burns here',
	'canvas.selectImage': 'Select image',
	'canvas.dragMove': 'Drag to move',
	'canvas.dragRotate': 'Drag to rotate',
	'canvas.dragScale': 'Drag to scale',
	'canvas.zoomOut.title': 'Zoom out (−)',
	'canvas.zoomOut': 'Zoom out',
	'canvas.zoomLevels': 'Zoom levels',
	'canvas.fit.title': 'Show everything (3)',
	'canvas.zoomIn.title': 'Zoom in (+)',
	'canvas.zoomIn': 'Zoom in',
	'canvas.empty.title': 'Empty bed',
	'canvas.noMachine': 'No laser connected',
	'canvas.tooBig': 'This sheet is larger than the bed.',
	'canvas.burnInTiles': 'Burn in tiles?',

	// ── Layer palette ─────────────────────────────────────────────────────────────
	'palette.new.blank': 'Your next drawing gets this colour. It has no layer yet.',
	'palette.new.remembered': 'Your next drawing gets this colour and its last values: {values}.',
	'palette.new.layer': 'Your next drawing goes on {layer}.',
	'palette.move.blank': {
		one: 'Move the selection to a new layer in this colour.',
		other: 'Move {n} shapes to a new layer in this colour.'
	},
	'palette.move.remembered': {
		one: 'Move the selection to a new layer with the last values: {values}.',
		other: 'Move {n} shapes to a new layer with the last values: {values}.'
	},
	'palette.move.layer': {
		one: 'Move the selection to {layer}.',
		other: 'Move {n} shapes to {layer}.'
	},
	'palette.noLayerYet': 'no layer yet',
	'palette.remembered': 'last used',
	'palette.aria': 'Layer colours',
	'palette.forNewWork': 'Colour for new work',
	'palette.selectionToLayer': 'Selection to layer',
	'palette.colourAria': 'Colour {n}. {description}',
	'palette.layerValues': 'The values of this layer',
	'palette.memory': 'What you last used with this colour, not a tested material setting',
	'palette.nothingRemembered': 'nothing used yet',
	'palette.clickHintOne': 'Click a colour to move this shape to that layer',
	'palette.clickHintMany': 'Click a colour to move these {n} shapes to that layer',
	'palette.clickHintNew': 'Click a colour for what you draw next',
	'palette.inUse': 'in use',
	'palette.newWork': 'new work',

	// ── Job panel ─────────────────────────────────────────────────────────────────
	'job.origin.clearTitle': 'Remove the zero point; the work burns where you drew it',
	'job.noRaster.title': 'OpenKerf cannot burn area layers here.',
	'job.autofocus': 'Start autofocus on the machine itself.',
	'job.spotName.placeholder': 'for example corner of the jig',
	'job.adjust.resetTitle': 'Back to the setting of the layer',
	'job.progressAria': 'Progress of the job',
	'job.forgetSpot': 'Remove this position',
	'job.nothing.title': 'There is nothing to burn',
	'job.adjust.title': 'Adjust during the job',
	'job.token.placeholder': 'paste the access code',
	'job.checklist.air': 'Extraction and air assist are on',
	'job.layerAria': 'Layer {n}',
	'job.checklist.workpiece': 'Material lies flat and cannot move',
	'job.jog.down': 'Move down',
	'job.jog.right': 'Move right',
	'job.printcut': 'Print and cut',
	'job.printcut.off': 'Cuts along an existing print. Select two marks that are also on your material.',
	'job.printcut.needsTwo': 'Select exactly two shapes on the bed first',
	'job.printcut.use': 'Use the selected shapes',
	'job.printcut.useTitle': 'Use these two shapes as the marks on the material',
	'job.printcut.driveTo': {
		one: 'One mark is measured. Move the head over the other one and press its button.',
		other: 'Move the head over a mark and press its button. You need both marks.'
	},
	'job.printcut.capture': 'Mark {n} is here',
	'job.printcut.again': 'Measure mark {n} again',
	'job.printcut.captureTitle': 'Set mark {n} at {x}, {y} mm',
	'job.printcut.pose': 'Mark 1 lies this far off. The sheet is turned {angle}°.',
	'job.printcut.instead': 'The job follows the marks. The zero point is not used while this is on.',
	'job.printcut.clear': 'Remove alignment',
	'job.printcut.clearTitle': 'The next job burns where you drew it again',
	'job.printcut.lapsed.marks':
		'The alignment no longer works: one of the marks is gone from the drawing. Select two marks again.',
	'job.printcut.lapsed.machine':
		'The alignment no longer works: it was measured on another machine. Measure the marks again.',
	'job.noPosition.printcut': 'This machine does not report where its head is',
	'job.workOrigin': 'Zero point of the work',
	'job.jog.up': 'Move up',
	'job.jog.left': 'Move left',
	'job.keepSpot': 'Save this position',
	'job.checklist.title': 'Check before you start',
	// A series is one plate on the bed and an afternoon in front of you, and the clock
	// above this line is about the plate. The count and the total both come from
	// `/api/job/estimate` (`burns_left`, `seconds_total`), so the panel never
	// multiplies anything itself: two places counting plates is how a number on the
	// screen comes to be nobody's.
	'job.seriesLeft':
		'This time is for the sheet on the bed. The {burns} still to go take about {time} together.',
	'job.toOrigin': 'To the corner of the bed',
	'job.toPoint': 'Go to a position',
	'job.keep': 'Save',
	'job.unlock': 'Release motors',
	'job.lock': 'Hold motors',
	'job.lock.why': 'Locks the motors again, so the head stays where it is',
	'job.unlock.why': 'Releases the motors, so you can push the head by hand',
	'job.toZero': 'To the zero point',
	'job.clearZero': 'Remove zero point',
	'job.material': 'Material',
	'job.frame': 'Show outline',
	// Sending the job to the machine's memory instead of burning it: one tap, not two.
	// VEILIGHEID.md asks for two taps for what burns; this puts a file down and moves
	// nothing, and a confirmation in front of that only teaches clicking through them.
	'job.more': 'Other ways to send this job',
	'job.upload': 'Send to the machine',
	'job.upload.why': 'Nothing burns yet. Start the job on the panel of the machine.',
	'job.upload.name': 'Name on the machine',
	'job.upload.send': 'Send',
	'job.upload.sending': 'Sending…',
	'job.upload.done': '{name} is in the machine. Start it on the panel of the machine.',
	// The state of a feature that is set up elsewhere, as a value beside its name — the
	// way the layer table says a number. What "off" means is behind the label; a
	// paragraph about a feature nobody has switched on is the panel's most expensive
	// space spent on the one thing that is not happening.
	'job.state.off': 'Off',
	// On the buttons the keys work, as the second line of their tooltip. It used to be a
	// paragraph under them, in burning, paused, queued and done alike, while both keys
	// were already on the buttons themselves.
	'job.keysHere': 'This key works everywhere in OpenKerf while this window is in front',
	'job.adjust.reset': 'Reset',
	'job.checklist.lid': 'Lid is closed',
	'job.origin': 'Zero point',
	'job.move': 'Move',
	'job.home': 'Home',
	'job.home.title': 'Moves the head to its home position. On a Ruida: 0,0.',
	'job.first': 'Burns first',
	'job.layer': 'Layer',
	'job.source': 'Source',
	'job.section.preparing': 'Prepare',
	'job.section.theJob': 'The job',
	'job.token.rejected': 'This access code is not right',
	'job.token.label': 'Access code',
	'job.token.rejectedHint': 'The right one is in the window OpenKerf runs in.',
	'job.token.hint': 'The code is in the window OpenKerf runs in.',
	'job.noRaster.one':
		'The layer “{label}” will not burn and its time is not counted. Make it a line or cut layer.',
	'job.noRaster.many':
		'{n} area layers will not burn and their time is not counted. Make them line or cut layers.',
	'job.material.none': 'not entered for this sheet',
	'job.origin.here': 'What you draw at 0,0 burns here. The sheet moves along.',
	'job.origin.off': 'The work burns where you drew it.',
	'job.origin.set': 'Set zero point here',
	'job.origin.reset': 'Set again here',
	'job.notResponding': 'The machine is not connected. Switch it on and connect it first.',
	'job.estimating': 'Calculating the time…',
	'job.estimateSlow':
		'Calculating the time takes a while for a big design. You can start without it.',
	'job.queueAhead': {
		one: 'There is 1 job in the queue. This one comes after it.',
		other: 'There are {n} jobs in the queue. This one comes after them.'
	},
	'job.risky': {
		one: '1 layer has settings that are not tested. Try it on scrap first.',
		other: '{n} layers have settings that are not tested. Try them on scrap first.'
	},	'job.nothing.body': 'Draw or add something, and put it in a layer that is on.',
	'job.startJob': 'Prepare job',
	'job.starting': 'Working…',
	'job.stepSize': 'Step size',
	'job.startNow': 'Start now',
	'job.changedSince':
		'The work on the bed has changed since you pressed Prepare job. Look at it and prepare it again.',
	'job.steps': '{done} / {total} steps',
	'job.pass': 'pass {n} of {total}',
	'job.elapsed': '{time} elapsed',
	'job.progressEstimated':
		'This percentage is an estimate based on time. The machine does not report how far it is.',
	'job.clearQueue': 'Clear queue ({n})',
	'job.queueEmpty': 'The queue is already empty',
	'job.machineControls': 'Control the machine',
	'job.machineControls.notNow': 'not during a job',
	'job.jog.z': 'Head {step} mm {direction}',
	'job.jog.zUp': 'up',
	'job.jog.zDown': 'down',
	'job.toOrigin.title': 'Move the head to 0,0 of the bed',
	'job.toSpot.title': 'Go to {x}, {y} mm',
	'job.forgetSpotAria': 'Remove {name}',
	'job.noPosition.keep': 'This machine does not report its position, so you cannot save it',
	'job.noPosition.origin': 'This machine does not report its position, so you cannot set this',
	'job.keepSpot.title': 'Save {x}, {y} mm under a name',
	'job.origin.setTitle': 'Sets the zero point at the head: {x}, {y} mm',
	'job.origin.goTitle': 'Move the head to the zero point',
	'job.adjust.asDesigned': 'same as the layer',
	'job.adjust.more': 'More {what}',
	'job.adjust.less': 'Less {what}',
	'job.adjust.hint': 'This only changes the running job. The layer keeps its own setting.',
	'job.zAxis.noCommand':
		'OpenKerf cannot move the head of this machine up or down. Set the focus by hand.',
	'job.lastKnown': 'Last known state: {phase}, {percent}%.',
	'job.lastKnown.noProgress': 'Last known state: {phase}.',
	'job.lastKnown.ago': 'The machine last reported {ago}.',
	'job.pause.keepGoing': 'Go on where the head stopped',
	'job.pause.stopHead': 'Stops the head; you can resume the job later',
	'job.stop.now': 'Stop the job right away',
	'job.blocked.noServer': 'No connection to OpenKerf, so this will not arrive',
	'job.blocked.token': 'Enter the right access code first',
	'job.blocked.noServerMove': 'No connection to OpenKerf, so the head will not move',
	'job.blocked.duringJob': 'Not possible while a job is running',
	'job.adjust.power': 'Power',
	'job.adjust.speed': 'Speed',
	'preset.source.measured': 'tested',
	'preset.source.changed': 'changed since the test',
	'preset.source.unmeasured': 'not tested',
	'preset.source.extrapolated': 'calculated, not tested',
	'preset.source.manual': 'entered by you',
	'preset.source.someoneElse': 'from someone else\'s machine',
	'preset.source.otherMaterial': 'other material',
	'preset.source.otherThickness': 'other thickness',
	'preset.source.otherKind': 'other kind of layer',
	'preset.source.otherMachine': 'other machine',

	// ── Queue ─────────────────────────────────────────────────────────────────────
	'queue.messages': 'Messages from the machine',
	'queue.messages.none': 'No messages yet.',
	'queue.elapsed': 'Elapsed',
	'queue.remaining': 'remaining',
	'queue.title': 'Queue',
	'queue.total': 'Total',
	'queue.passes': 'Passes',
	'queue.unknown':
		'Without a connection OpenKerf cannot see the queue. This is the last state it knew.',
	'queue.noQueue':
		'This machine does not report a queue. You can start, but you will not see the progress.',
	'queue.after': {
		one: 'One more job after this one.',
		other: '{n} more jobs after this one, in this order.'
	},
	'queue.messages.hint': 'Technical messages. You only need them to find a fault.',

	// ── Job preview ───────────────────────────────────────────────────────────────
	'preview.onSheet': 'on {name}, {width} by {height} millimetres',
	'preview.countOutsideBed': '{n} outside the bed',
	'preview.countOutsideSheet': '{n} outside the sheet',
	'preview.countNoLayer': '{n} in no layer',
	'preview.countLayerOff': '{n} in a layer that is off',
	'preview.sheetFallback': 'the sheet',
	'preview.whatBurns': 'What burns',
	'preview.bigger': 'View larger',
	'preview.outsideBed.title': 'Outside the bed.',
	'preview.work': 'work',
	'preview.nothingOnSheet': 'Nothing is on the sheet.',
	'preview.shapesBurn': {
		one: '1 shape burns',
		other: '{n} shapes burn'
	},
	'preview.viewLargerAria': '{description} View larger.',
	'preview.outsideBed.body': {
		one: 'One shape is outside the reach of the machine{reach}. Move it or make it smaller.',
		other: '{n} shapes are outside the reach of the machine{reach}. Move them or make them smaller.'
	},
	'preview.reach': ', which is {width} × {height} mm',
	'preview.outsideSheet': {
		one: 'One shape is outside {sheet}. There is no material there, so it burns into the honeycomb or your bench.',
		other: '{n} shapes are outside {sheet}. There is no material there, so they burn into the honeycomb or your bench.'
	},
	'preview.silent': {
		one: 'One shape is in no layer that burns, so the machine skips it. It is dashed grey above.',
		other: '{n} shapes are in no layer that burns, so the machine skips them. They are dashed grey above.'
	},
	'preview.silentOff': {
		one: 'One shape is in a layer that is off ({layers}), so the machine skips it. It is dashed grey above.',
		other: '{n} shapes are in a layer that is off ({layers}), so the machine skips them. They are dashed grey above.'
	},

	// ── The cut path (gap S1 / L1) ────────────────────────────────────────────────
	'cutpath.title': 'Cut path',
	'cutpath.show': 'Show cut path',
	'cutpath.show.title': 'See the order of burning and where the head moves without burning',
	'cutpath.unreachable': 'There is no connection to OpenKerf, so the path cannot be shown.',
	'cutpath.building': 'Calculating the path…',
	'cutpath.building.slow': 'This takes a while for a big design. You can already start the job.',
	'cutpath.empty': 'Nothing will burn, so there is no path.',
	'cutpath.busy': 'The path waits while OpenKerf prepares the job. It comes back by itself.',
	'cutpath.tooBig':
		'This design is too big to show its path: {n} segments, and the limit is {limit}.',
	'cutpath.tooBig.hint': 'Switch off a layer or spread the work over more sheets to see the rest.',
	'cutpath.failed': 'The path cannot be shown. Technical message: {message}',
	'cutpath.limited': 'This path has {n} steps. This window can draw {limit} at most.',
	'cutpath.limited.totals':
		'The totals are for the whole job: {time} and {travel} mm without burning.',
	'cutpath.aria': 'The cut path on the bed: {n} steps in {total}.',
	'cutpath.status.ready': 'The path is ready: {n} steps in {total}.',
	'cutpath.play': 'Play',
	'cutpath.pause': 'Pause',
	'cutpath.scrub': 'Move through the job',
	// At a job of about twenty seconds the rate rounds to 1, and "runs 1 times faster"
	// was on screen. One is not a multiplier, it is the machine's own pace.
	'cutpath.rate': {
		one: 'The replay runs at about the speed of the machine.',
		other: 'The replay runs {n} times faster than the machine.'
	},
	'cutpath.sum.time': 'Time',
	'cutpath.sum.burning': 'Burning',
	'cutpath.sum.travelling': 'Moving',
	'cutpath.sum.contours': 'Contours',
	'cutpath.tooManyNumbers':
		'{n} contours are too many to number in the drawing. Play the path to see the order.',
	'cutpath.cluster':
		'“7+3” means contour 7 and three more that start in the same place. The list below names them all.',
	'cutpath.order.title': 'The order as a list ({n} contours)',
	'cutpath.order.item': '{n}: {layer}, {w} × {h} mm, starts at {x}, {y}.',
	'cutpath.order.itemPasses': '{n}: {layer}, {w} × {h} mm, starts at {x}, {y}, {passes} passes.',
	'cutpath.order.noLayer': 'no layer',
	'cutpath.legend.travel': 'Moving without burning',
	'cutpath.honest.title': 'How exact is this?',
	'cutpath.honest.body':
		'The order and the movements are exactly what the machine gets. The time is calculated; your machine can be slower, for example in corners.',
	'cutpath.honest.slower':
		'The start button can show a shorter time, because it calculates more roughly.',
	'cutpath.honest.here': 'For this design this window says {here} and the start button {there}.',

	// ── Tile run ──────────────────────────────────────────────────────────────────
	'tiles.mark': 'mark {n}',
	'tiles.layPlate':
		'Lay the sheet so that the head can reach its top left corner. Move the head there and press Here.',
	'tiles.shift': 'Shift the sheet {mm} mm {direction}, until the head can reach both marks.',
	'tiles.shiftUnknown': 'Shift the sheet until the head can reach both marks.',
	'tiles.jogTo': 'Move the head to {mark} and press Here.',
	'tiles.hereCorner': 'Here · corner of sheet',
	'tiles.hereMark': 'Here · {mark} of {total}',
	'tiles.aria': 'Burning in tiles',
	'tiles.progressAria': 'Progress',
	'tiles.next': 'Tile is done, next',
	'tiles.burnAgain': 'Burn it again',
	'tiles.burnThis': 'Burn this tile',
	'tiles.stop': 'Stop these tiles',
	'tiles.current': 'Tile {n} of {total}',
	'tiles.originIgnored': 'The zero point does not count here. The marks decide where it burns.',
	'tiles.refreshWarning':
		'If you reload this page, you have to point out the marks again. The marks on the material stay.',
	'tiles.aligned': 'Aligned',
	'tiles.skew': 'turned {degrees}°',
	'tiles.distanceError': '{mm} mm off',
	'tiles.up': 'up',
	'tiles.left': 'left',
	'tiles.noPosition': 'This machine does not report where its head is, so Here cannot work.',

	// ── Job started ───────────────────────────────────────────────────────────────
	'jobStart.title': 'Job started',

	// ── Design panel ──────────────────────────────────────────────────────────────
	'panel.selection': 'Selection',
	'panel.elements': {
		one: '1 shape',
		other: '{n} shapes'
	},
	'panel.empty.title': 'Nothing to edit yet',
	'panel.empty': 'Add a design from a file, or draw one with the tools on the left.',
	'panel.shapes': '{n} shapes',
	'panel.noLayer': 'in no layer',
	'panel.noLayer.title': 'This shape is not burned',
	'panel.layerChip.off': 'Layer {n} · {label} is off, so this shape is not burned',
	'panel.clear': 'Deselect',
	'panel.widthShort': 'W',
	'panel.heightShort': 'H',
	'panel.width': 'Width',
	'panel.height': 'Height',
	'panel.positionX': 'Position X',
	'panel.positionY': 'Position Y',
	'panel.inMillimetres': '{what} in millimetres',
	'panel.ratio.locked': 'Width and height scale together',
	'panel.ratio.free': 'Width and height scale separately',
	'panel.ratio.lockedShort': 'Ratio locked',
	'panel.ratio.freeShort': 'Ratio free',
	'panel.angle': 'Angle in degrees',
	'panel.angle.mixed': 'These shapes have different angles. Use the steps to rotate them.',
	'panel.angle.title': 'The current angle. Type a number to rotate to it.',
	'panel.angle.mixedNote':
		'These shapes have different angles. The steps rotate them together; a typed angle would make them all equal.',
	'panel.anchor.since': 'Since you selected it: {what}',
	'panel.anchor.mirrored': 'Mirrored compared with the original',
	'panel.anchor.back': 'Put back',
	'panel.anchor.backTitle': 'Back to how it was when you selected it',
	'panel.inEffect': 'Part of the effect {label}',
	'panel.bridges': 'Bridges',
	'panel.bridges.on': 'Leave bridges in the cut',
	'panel.bridges.count': 'Number',
	'panel.bridges.length': 'Length per bridge',
	// One noun for the whole block — bridges, not gaps — and this is the sentence that says
	// once what one is, because it is the one you read before you have any.
	'panel.bridges.off': {
		one: 'Without bridges this shape comes loose when it is cut.',
		other: 'Without bridges these {n} shapes come loose when they are cut.'
	},
	'panel.bridges.explain':
		'{count} bridges of {length} mm on an outline of {total} mm. That leaves {cut} mm to cut.',
	'panel.bridges.explainTightest':
		'{n} shapes, each with {count} bridges of {length} mm. The shortest outline is {total} mm; {cut} mm of it is cut.',
	'panel.bridges.places': 'At {places} percent of the outline, each {length} mm long.',
	'panel.bridges.notSupported':
		'Bridges work on a rectangle, ellipse, polyline or path. Not on a line, text or image.',
	'panel.bridges.mixed':
		'These shapes have different bridges. A number here gives them all the same.',
	'panel.bridges.notCut': {
		one: 'This shape is not in a cut layer. Bridges only work when cutting.',
		other: 'These {n} shapes are not in a cut layer. Bridges only work when cutting.'
	},
	'panel.splittable': {
		one: 'This shape has {pieces} separate pieces. Split it to select them one by one.',
		other: 'These {n} shapes have {pieces} separate pieces. Split them to select the pieces one by one.'
	},
	'panel.dragHint': 'Drag to move, or a corner to scale. Arrow keys: 0.1 mm, with Shift 1 mm.',
	'panel.needsToken': 'Enter the access code to edit.',
	'panel.nothingSelected':
		'Nothing is selected. Click a shape on the bed, or drag a box around several.',
	// The table of layers, and the edit area under it.
	'panel.material.line': '{material}, {thickness}',
	'panel.material.change': 'Change',
	'panel.material.changeTitle': 'Change the material of this sheet',
	'panel.col.on': 'On',
	'panel.row.empty': 'empty',
	'panel.row.emptyKind': '{kind}, empty',
	'panel.row.off': '{kind}, off',
	'panel.row.hidden': '{kind}, hidden',
	'panel.row.passes': '{kind}, {n}×',
	'panel.row.passesHidden': '{kind}, {n}×, hidden',
	'panel.row.speed': 'Speed of {label}: {value} mm/s',
	'panel.row.power': 'Power of {label}: {value} %',
	'panel.row.passesOf': 'Passes of {label}: {value}',
	'panel.row.holdsAll': 'Holds the selection',
	'panel.row.holdsSome': 'Holds part of the selection',
	'panel.order.wrong': 'Cutting comes before engraving.',
	'panel.said.moved': '{label} is now number {n} of {total}.',
	'panel.put.partly': {
		one: '1 shape stayed where it was, because this layer cannot burn it.',
		other: '{n} shapes stayed where they were, because this layer cannot burn them.'
	},
	'panel.known.values': '{speed} mm/s, {power} %',
	'panel.known.valuesPasses': '{speed} mm/s, {power} %, {passes}×',
	'panel.known.valuesDpi': '{values}, {n} dpi',
	'panel.known.tested': 'Tested on this material: {values}',
	'panel.known.own': 'Your setting for this material: {values}',
	'panel.known.starting': 'Starting value, not tested here: {values}',
	'panel.known.use': 'Use',
	'panel.known.inUse': 'This layer already has these values',
	'panel.more': 'More settings',
	'panel.more.dpi': '{n} dpi',
	'panel.more.zStep': '{step} mm per pass',
	'panel.list.title': 'Actions for all layers',
	'panel.list.sort': 'Sort by burn order',
	'panel.list.sort.explain': 'Areas first, then lines and dots, cutting last',
	'panel.list.sort.already': 'The layers are already in burn order',
	'panel.list.prune': 'Remove empty layers',
	'panel.list.pruneCount': {
		one: 'Remove 1 empty layer',
		other: 'Remove {n} empty layers'
	},
	'panel.list.prune.explain': 'Your shapes and the other layers stay',
	'panel.list.prune.none': 'There are no empty layers',
	'panel.list.dropAll': 'Remove all layers…',
	'panel.dropAll.ask': 'Remove all {n} layers and their settings?',
	'panel.dropAll.oneShape': 'The shape stays on the bed, but is in no layer and will not burn.',
	'panel.dropAll.shapes': 'The {n} shapes stay on the bed, but are in no layer and will not burn.',
	'panel.dropAll.noShapes': 'There are no shapes on the bed.',
	'panel.dropAll.gridsStay': 'Test grids stay.',
	'panel.dropAll.confirm': 'Remove all layers',
	'panel.noLayers': 'Nothing burns until you add a layer',
	'panel.layer.dragAria': 'Order of {label}. Drag, or use the arrow keys.',
	'panel.layer.dragTitle': 'Burns as number {n}. Drag to change the order.',
	// How a layer is named where it does not stand in its own row: the library's
	// "Apply to", the Layer submenu, the palette's tooltip and the chip's title. Two
	// layers called "Engrave" are told apart by that number and by nothing else.
	'layer.named': 'Layer {n} · {label}',
	'layer.grid.labels': 'Test grid labels',
	'layer.grid.code': 'Test grid code',
	'layer.grid.cutout': 'Test grid cut-out',
	'panel.layer.chipAria': 'Colour of layer {label}',
	'panel.layer.count': { one: '1 shape', other: '{n} shapes' },
	'panel.layer.burnsOn': 'This layer burns. Click to switch it off.',
	'panel.layer.burnsOff': 'This layer does not burn. Click to switch it on.',
	'panel.layer.burnsAria': 'Burn {label}',
	'panel.layer.moreAria': 'More for {label}',
	'panel.layer.speedAria': 'Speed of {label} in mm per second',
	'panel.layer.powerAria': 'Power of {label} in percent',
	'panel.layer.passesAria': 'Number of passes of {label}',
	'panel.tag.doesNotBurn': 'not burned',
	'panel.tag.off': 'switched off',
	'panel.tag.air': 'air',
	'panel.colourAria': 'Colour of {label}',
	'panel.swatch': 'Layer colour {colour}',
	'panel.name': 'Name',
	'panel.kindOf': 'Kind of layer {label}',
	'panel.value.speed': 'Speed',
	'panel.value.power': 'Power',
	'panel.value.passes': 'Passes',
	'panel.airDuring': 'Air assist for this layer',
	'panel.kind.cut': 'Cut',
	'panel.kind.engrave': 'Engrave lines',
	'panel.kind.raster': 'Engrave area',
	'panel.kind.dots': 'Dots',
	// Four kinds beside each other in 300 px, and the kind at the front of a row's second
	// line when something else has to stand behind it.
	'panel.kind.engraveShort': 'Lines',
	'panel.kind.rasterShort': 'Area',
	'panel.kind.layerNoun': 'Layer',
	'panel.kind.off.image': 'This layer has an image. An image can only be burned as an area.',
	'panel.kind.off.text': 'This layer has text. Text can only be burned as an area.',
	'panel.kind.off.points': 'This layer has points. Points can only be burned as dots.',
	'panel.kind.off.shapes': 'This layer has shapes. A Dots layer burns only separate points.',
	'panel.zStep': 'Lower the head per pass',
	'panel.zStep.off': 'Every pass is at the same height.',
	'panel.zStep.onePass': 'This only works with two or more passes.',
	'panel.zStep.explain':
		'{passes} passes, each {step} mm {direction}. Afterwards the head goes back to its starting height.',
	'panel.zStep.lower': 'lower',
	'panel.zStep.higher': 'higher',
	'panel.overscan': 'Overscan',
	'panel.bidirectional': 'Engrave back and forth',
	'panel.drop.ask': 'Remove “{label}”? The shapes stay, the settings do not.',
	'panel.drop.confirm': 'Remove layer',
	'panel.drop.askShapes': {
		one: 'Remove “{label}”? Move its shape to another layer first, so that it still burns.',
		other: 'Remove “{label}”? Move its {n} shapes to another layer first, so that they still burn.'
	},
	'panel.drop.into': 'Move to',
	'panel.drop.loose': {
		one: 'If you only remove the layer, one shape will not burn.',
		other: 'If you only remove the layer, {n} shapes will not burn.'
	},
	'panel.drop.merge': 'Move and remove',
	'panel.drop.removeAnyway': 'Remove layer only',
	'panel.grid.title': 'Test grid {id}',
	'panel.grid.cells': {
		one: '1 square',
		other: '{n} squares'
	},
	'panel.grid.someCells': '{on} of {n} squares',
	'panel.grid.cellSaid': 'Row {row}, column {column}: {speed} mm/s, {power} %',
	'panel.grid.remove': 'Remove test grid',
	'panel.addLayer': 'Add layer',
	'panel.moved.rotated': 'rotated to {angle}°',
	'panel.moved.mirrored': 'mirrored',
	'panel.moved.arranged': 'arranged',
	'panel.moved.scaled': 'scaled',
	'panel.moved.moved': 'moved',
	'panel.moved.changed': 'changed',

	// ── Notifications ─────────────────────────────────────────────────────────────
	'notify.permission.unsupported': 'This browser cannot show notifications.',
	'notify.permission.default': 'You have not given permission yet.',
	'notify.permission.granted': 'This browser may show notifications.',
	'notify.permission.denied': 'This browser blocks notifications from OpenKerf.',
	'notify.refused':
		'The browser did not show the notification. Closing OpenKerf and opening it again often helps.',
	'notify.test.title': 'Test notification',
	'notify.test.body': 'This is what a notification looks like.',
	'notify.ask.title': 'Get a message when this job is done?',
	'notify.ask.body':
		'Also when something goes wrong or the progress stops. OpenKerf never stops the machine by itself.',
	'notify.ask.notNow': 'Not now',
	'notify.ask.turnOn': 'Turn on notifications',
	'notify.ask.after':
		'Your browser then asks for permission. You can change this later under Notifications.',
	'notify.switch.title': 'Notify when a job is done or gets stuck',
	'notify.switch.body': 'Also when this tab is in the background.',
	'notify.askPermission': 'Give permission',
	'notify.blocked.howto':
		'Click the icon to the left of the address, allow notifications and reload this page. On a phone, look in the browser’s site settings.',
	'notify.sendTest': 'Send test notification',
	'notify.last': 'Last notification {time}: “{title}”',
	'notify.last.notShown': '(not shown, because the screen was on or notifications are off)',
	'notify.limits':
		'OpenKerf cannot see fire or smoke and does not stop the machine. Stay near a running job.',
	'notify.job.unnamed': 'The job',
	'notify.job.done': 'Job is done',
	'notify.job.doneBody': '{name} is done, {time} of burning.',
	'notify.job.endedBody': '{name} is done.',
	// A job on a Ruida's line that ended in failure; the line's sentence is the evidence.
	'notify.job.failed': 'The job did not finish',
	'notify.job.failedBody': '{name} stopped before it was done.',
	'notify.job.failedAdvice':
		'Look at the material before you burn again: part of the job may already be on it.',
	'notify.lost.title': 'Connection lost during a job',
	'notify.lost.body':
		'The machine is probably still burning. You can only stop it on the machine itself now.',
	'notify.stalled.title': 'The job is not moving on',
	'notify.stalled.body': 'The progress has been at {percent}% for {minutes} minutes.',
	'notify.stalled.advice':
		'Check whether the machine is still moving. OpenKerf only sees that the progress does not change.',
	'fault.noConnection': 'No connection to the machine',
	'fault.usb.none': 'There was no USB connection to the machine.',
	'fault.usb.none.advice':
		'Check the machine, the material, the cable and the power before you try again.',
	'fault.usb.failed': 'OpenKerf could not connect to the machine.',
	'fault.usb.failed.advice':
		'Check the machine and the material. Plug the cable in again and check the power before you try again.',
	'fault.usb.notFound': 'No laser was found on the USB port.',
	'fault.usb.notFound.advice':
		'Check that the machine is on and the cable is plugged into this computer.',
	'fault.usb.noDriver': 'This computer lacks software for the USB connection to your laser.',
	'fault.usb.noDriver.advice': 'Install LibUSB. Without it OpenKerf cannot control this machine.',
	'fault.usb.noPermission': 'OpenKerf has no permission to use the USB port.',
	'fault.usb.noPermission.advice': 'Give OpenKerf access to the USB port in your operating system.',
	'fault.usb.busy': 'Another program is using the USB port of the machine.',
	'fault.usb.busy.advice':
		'Close other laser software, such as LightBurn or RDWorks. Check the machine and the material before you try again.',
	'fault.usb.serial': 'The machine asks for confirmation of its serial number.',
	'fault.usb.serial.advice': 'Confirm the serial number in the settings of MeerK40t.',

	// ── Material library ──────────────────────────────────────────────────────────
	'count.materials': { one: '1 material', other: '{n} materials' },
	'count.presets': { one: '1 setting', other: '{n} settings' },
	'count.machines': { one: '1 machine profile', other: '{n} machine profiles' },
	'count.testGrids': { one: '1 test grid', other: '{n} test grids' },
	'count.photos': { one: '1 photo', other: '{n} photos' },
	'count.burns': { one: '1 burn', other: '{n} burns' },
	'count.rows': { one: '1 row', other: '{n} rows' },
	'count.recipes': {
		one: '1 recipe',
		other: '{n} recipes'
	},
	'import.title': 'This will happen',
	'import.exportedAt': 'exported {when}',
	'import.yoursNow': 'Your library now: {materials} · {presets} · {grids}',
	'import.merge': 'Merge',
	'import.merge.explain': 'What you have stays. What is new is added.',
	'import.replace': 'Replace',
	'import.replace.explain': 'This file takes the place of your current library.',
	'import.newMaterials': { one: '1 new material', other: '{n} new materials' },
	'import.recognised': {
		one: '1 material you already have',
		other: '{n} materials you already have'
	},
	'import.addedPresets': { one: '1 setting added', other: '{n} settings added' },
	'import.identical': {
		one: '1 setting is the same and stays as it is',
		other: '{n} settings are the same and stay as they are'
	},
	'import.addedGrids': { one: '1 test grid added', other: '{n} test grids added' },
	'import.withPhotos': 'with their photos',
	'import.addedMachines': { one: '1 machine profile added', other: '{n} machine profiles added' },
	'import.nothingNew': 'Nothing is added: you already have everything in this file.',
	'import.sameBoard': 'Same material, other name?',
	'import.sameBoard.body':
		'These materials look like ones you already have. Merge them, or you will have both.',
	'import.mergeWith': 'Merge {name} with {match}',
	'import.conflicts': {
		one: '1 setting has other values',
		other: '{n} settings have other values'
	},
	'import.conflicts.body':
		'Choose which values to keep. Your own values are from your own machine.',
	'import.keepMine': 'Keep your own values',
	'import.takeTheirs': 'Use the values from the file',
	'import.mine': 'Your own',
	'import.theirs': 'From the file',
	'import.strongerEvidence':
		'The values in the file were tested on a test grid; yours are {source}.',
	'import.wipe.title': 'You lose your current library',
	'import.wipe.body':
		'{materials}, {presets} and {grids} are removed, with their photos. You cannot undo this.',
	'import.wipe.backup': 'Export your library first if you want to keep it.',
	'import.wipe.export': 'Export first',
	'import.wipe.confirm': 'Yes, replace the library with this file',
	'import.doReplace': 'Replace library',
	'import.done.replaced': 'Library replaced',
	'import.done.merged': 'Library merged',
	'import.done.updated': '{n} changed',
	'import.done.skipped': '{n} not changed',
	'import.done.hidden':
		'Some settings are for another machine. Switch off “Only settings for {machine}” to see them.',
	'library.evidence.lost': 'This setting is marked as tested, but its test grid is missing, for example after an import.',
	'library.evidence.none': 'There is no test grid: these values were entered, not measured.',
	'library.makeGrid': 'Make a test grid',
	'library.thickness': 'Thickness',
	'library.note.placeholder': 'for example clean underside, no scorch marks',
	'library.machineProfile': 'Machine profile',
	'library.search': 'Search by material, thickness or kind',
	'library.searchAria': 'Search the library',
	'library.newMaterial': 'New material',
	'library.onlyMaterial': 'Only settings for {material}',
	'library.onlyMaterial.why': 'This is the material of this sheet.',
	'library.onlyMachine': 'Only settings for {machine}',
	'library.applyTo': 'Use for',
	'library.noLayer': 'There is no layer yet to use a setting for. Add one on the Layers tab first.',
	'library.material.placeholder': 'for example birch plywood',
	'library.welcome.title': 'No materials yet',
	'library.welcome.body':
		'Keep the speed and power that work for each material and thickness. Next time you pick them with one tap.',
	'library.welcome.first': 'Add your first material',
	'library.welcome.presetariat': 'Or press “Show starting values” above: settings that other people share.',
	'library.nothingFound': 'Nothing found for “{query}”',
	'library.nothingFound.body':
		'The library has {materials}. Search for the name only: “birch” finds more than “birch 3mm cut”.',
	'library.clearSearch': 'Clear search',
	'library.materials': 'Materials',
	'library.recent': 'Recently used',
	'library.onlyThis': 'Show only this material',
	'library.onSheet': 'on the sheet',
	'library.onSheet.title': 'The material of this sheet',
	'library.pickMaterial': 'Choose a material on the left to see its settings.',
	'library.allThicknesses': 'All thicknesses',
	'library.noThickness': 'no thickness',
	'library.noPresets':
		'No settings for {material} yet. Burn a test grid and keep the best square as a setting.',
	'library.noneForThickness':
		'No setting for {thickness} mm. Choose another thickness, or burn a test grid for it.',
	'library.manual': 'Enter a setting yourself',
	'library.material': 'Material',
	'library.pickMaterialOption': 'Choose a material',
	'library.filteredMaterial': 'Material in the filter',
	'library.operation': 'Kind of layer',
	'library.manual.note': 'Values you enter yourself are not measured. The setting shows that.',
	'library.manual.needsNumbers': 'Enter a speed and a power first',
	'library.profiles': 'Machine profiles ({n})',
	'library.profiles.why': 'A setting is only right on the laser it was made on. That is why each setting belongs to a machine profile.',
	// Two states, not one. A machine that is not here may come back when you plug it in;
	// a profile that points at no machine at all is one somebody typed or one this
	// library let go of when its slot went to another laser, and its way out is a merge.
	'library.profile.deviceGone': 'machine not here',
	'library.profile.deviceGone.title': 'No machine in OpenKerf belongs to this profile now',
	'library.profile.noDevice': 'no machine',
	'library.profile.noDevice.title': 'This profile has no machine. Merge it with the right one.',
	'library.profile.tidy': 'Remove',
	// Still the placeholder in the wizard's name step, where naming a machine is the
	// whole point. It is no longer offered here: a form in this window that could create
	// a profile with a tube power and no machine behind it is exactly how a phantom
	// called `5030 CO2` — the app's own example — came to hold twenty-seven settings.
	'library.machine.placeholder': 'for example 5030 CO2',
	'library.profile.mergeInto': 'Merge into {machine}',
	'library.profile.mergeInto.why':
		'Moves the settings and test grids to {machine} and removes this profile',
	'library.exchange': 'Import and export the library',
	'library.exchange.body':
		'One file with your materials, settings, machine profiles and photos, as a backup or for another computer.',
	'library.export': 'Export library',
	'library.export.nothing': 'There is nothing to export yet',
	'library.import': 'Import library…',
	'library.mismatch.title': 'This setting is for: {operation}. Layer {n} is another kind: {layerKind}.',
	'library.mismatch.tag': 'other kind',
	'library.speed': 'Speed',
	'library.power': 'Power',
	'library.passes': 'Passes',
	'library.interval': 'Line spacing',
	'library.photoAria': 'Photo of the test grid',
	'library.photo.circled': 'The test grid, with row {row}, column {column} circled',
	'library.photo.title': 'Photo of the test grid these settings come from',
	'library.apply.title': 'Use this speed and power for layer {n}',
	'library.apply.mismatch': 'This setting is for: {operation}. Layer {n} is another kind.',
	'library.more.aria': 'More for this setting',
	'library.more.title': 'More. You can also right-click the row.',
	'library.drop.ask': 'Remove {thickness}{operation} of {material}?',
	'library.drop.measured': 'It was measured on a test grid.',
	'library.drop.keep': 'Keep',
	'library.source': 'Source',
	'library.sourceLine': '{badge}. {means}',
	'library.machine': 'Machine',
	'library.machine.unknown': 'Unknown, no machine profile',
	'library.grid': 'Test grid',
	'library.grid.burned': 'burned {when}',
	'library.grid.cell': 'square at row {row}, column {column}',
	'library.note': 'Note',
	'library.air': 'Air assist',
	'library.on': 'on',
	'library.off': 'off',
	'library.lastUsed': 'Last used',
	'library.photo.alt': 'Photo of test grid {id}',
	'library.photo.altCircled': 'Photo of test grid {id}, with row {row}, column {column} circled',
	'library.caption.cell': 'These values come from the marked square: row {row}, column {column}.',
	'library.caption.approximate':
		'The mark is approximate, because this photo is not aligned. Align it for an exact mark.',
	'library.caption.grid': 'These values come from this test grid.',
	'library.caption.noPhoto': 'There is no photo of this test grid yet.',
	'library.startingPoints': 'Find starting values',
	'library.boardPhoto': 'Read a photo of a test grid',
	'library.readBoard': 'Read a photo',
	'library.readBoard.how': 'The code on the test grid tells OpenKerf which one it is.',
	'library.addPhoto': 'Add a photo',
	'library.menu.applyTo': 'Use for layer {n}',
	'library.menu.apply': 'Use',
	'library.menu.needsLayer': 'Add a layer on the Layers tab first',
	'library.menu.provenance': 'Source and photo',
	'library.menu.provenance.explain': 'Where these values come from',
	'library.menu.adjust': 'Change the values',
	'library.menu.makeGrid': 'Make a test grid for {material}',
	'library.menu.share': 'Share in the catalogue',
	'library.menu.remove': 'Remove setting',
	'library.share.failed': 'Sharing failed.',
	// ── Offering one of your own ──────────────────────────────────────────────────
	//
	// Sharing was one press and a GitHub tab, and what went in that tab was refused by
	// the catalogue's own CI: `by` and `tier` are required over there and neither was
	// ever written. Both are answers only the reader has — a GitHub handle, and what
	// came out of the material — so the press opens a panel that says what would go out
	// and under which of the two labels, and asks for what is missing.
	'library.share.tier.measured': 'This is shared as measured, from test grid {board}.',
	'library.share.tier.startingPoint': 'This is shared as a starting value, not as measured.',
	'library.share.why.notMeasured': 'These values do not come from a test grid.',
	'library.share.why.derived': 'These values come from the catalogue itself, from {id}.',
	'library.share.why.boardGone':
		'The test grid behind this setting is gone, so nobody can check the measurement.',
	'library.share.why.otherMachine': 'The test grid of this setting was burned on another laser.',
	'library.share.why.noOutcome':
		'The result is not written down yet, so others cannot judge these values.',
	'library.share.charring': 'The edge',
	'library.share.charring.pick': '— choose how the edge looks —',
	'library.share.charring.none': 'Clean, not charred',
	'library.share.charring.light': 'Lightly charred',
	'library.share.charring.heavy': 'Heavily charred',
	'library.share.cutThrough': 'Cut through',
	'library.share.cutThrough.unsure': 'Not sure',
	'library.share.cutThrough.yes': 'Yes, the piece came free',
	'library.share.cutThrough.no': 'No, it stayed attached',
	'library.share.kerf': 'Kerf',
	'library.share.outcome.why':
		'Fill this in to share it as measured. You only do this once per setting.',
	'library.share.handle': 'Your GitHub name',
	'library.share.handle.placeholder': 'for example yourname',
	'library.share.handle.why':
		'The catalogue is shared under CC BY 4.0, so everyone who uses it must be able to name who made it. OpenKerf asks this once and keeps it on this computer.',
	'library.share.by': 'Shared as {by}.',
	'library.share.handle.change': 'Use another name',
	'library.share.open': 'Open proposal on GitHub',
	'library.share.open.why':
		'This opens a filled-in proposal in a new tab. Nothing is shared until you send it.',
	'library.share.close': 'Close',
	// ── What you can do to a material ─────────────────────────────────────────────
	//
	// Adding a material was the only thing possible here, which is why this library
	// holds both `Multiplex berken` and `Berkentriplex` for one board, and why a reader
	// concluded that removing a material could not be done: the route existed and
	// nothing ever called it. All three verbs sit behind the same ⋯ the settings have.
	'library.material.more.aria': 'More for {material}',
	'library.material.menu.rename': 'Rename material…',
	'library.material.menu.merge': 'Merge with another material…',
	'library.material.menu.remove': 'Remove material',
	'library.material.name': 'Name of this material',
	'library.material.synonyms': 'Other names',
	'library.material.synonyms.placeholder': 'for example birch ply, plywood birch',
	'library.material.synonyms.why':
		'Other names for this material, separated by commas. An import that uses one of them ends up here.',
	'library.material.merge.needsTwo': 'There is only one material to merge',
	'library.material.merge.body':
		'All settings, test grids, recipes and photos of {material} move along. Its name is kept as another name.',
	'library.material.merge.pick': 'Merge with',
	'library.material.merge.choose': '— choose a material —',
	'library.material.merge.confirm': 'Merge',
	'library.material.remove.carries':
		'{material} has {what}. You lose all of that, including the photos.',
	'library.material.remove.empty': '{material} has no settings or test grids, so you lose no work.',
	'library.material.remove.sheet': {
		one: 'One sheet uses this material. The sheet stays, but without a material.',
		other: '{n} sheets use this material. The sheets stay, but without a material.'
	},
	'library.material.remove.keep': 'Cancel',
	'library.material.remove.confirmAll': 'Remove material and everything in it',
	'library.filteredOut':
		'{material} has settings, but none match “{query}”. Clear the search to see them.',
	// ── Where an imported setting comes from ──────────────────────────────────────
	//
	// The catalogue these come from is CC BY, so the credit is a condition of the copy
	// and belongs wherever the row is read. And the batch is the way back out: an import
	// you can undo is not a dump.
	'library.origin': 'Measured on',
	'library.origin.laser': '{kind}, {watt} W',
	'library.origin.unknown':
		'Unknown. This setting was imported without saying which laser it was measured on.',
	'library.credit': 'Made by',
	'library.batch.undo': 'Undo this import',
	'library.batch.undo.why':
		'Removes the settings from this import, and the materials from it that nothing else uses.',
	'library.batch.undone': {
		one: 'One setting removed, with the materials from the same import.',
		other: '{n} settings removed, with the materials from the same import.'
	},
	'library.batch.kept': {
		one: 'One material stays, because it is still in use.',
		other: '{n} materials stay, because they are still in use.'
	},
	// ── Settings that belong to no machine ────────────────────────────────────────
	'library.strays': {
		one: 'One setting belongs to no machine, so it shows up for every machine.',
		other: '{n} settings belong to no machine, so they show up for every machine.'
	},
	'library.strays.grids': {
		one: 'One test grid belongs to no machine either.',
		other: '{n} test grids belong to no machine either.'
	},
	'library.strays.why': 'Only do this if they were measured on {machine}.',
	'library.strays.adopt': 'Add to {machine}',

	// ── Test grid ─────────────────────────────────────────────────────────────────
	'grid.passes.unit': '× per square',
	'grid.rowsDown': 'Rows, from top to bottom',
	'grid.columnsRight': 'Columns, from left to right',
	'grid.fixedAxis': '{axis} (same for all squares)',
	'grid.axisRange': '{axis} ({unit})',
	'grid.from': 'from',
	'grid.to': 'to',
	'grid.fromAria': '{axis} from',
	'grid.toAria': '{axis} to',
	'grid.stepsAria': 'Number of steps for {axis}',
	'grid.stepsLabel': 'Steps',
	'grid.stepsUnit.rows': 'rows',
	'grid.stepsUnit.columns': 'columns',
	'grid.gap': 'Space between',
	'grid.measureFrom': 'Measure the position from',
	'grid.anchor.corner': 'The top left corner of the test grid',
	'grid.anchor.center': 'The centre of the test grid',
	'grid.centerX': 'Centre X',
	'grid.centerY': 'Centre Y',
	'grid.startX': 'Start X',
	'grid.startY': 'Start Y',
	'grid.extras': 'Also on the test grid',
	'grid.extras.text': 'Engrave the caption and the values',
	'grid.extras.border': 'Border around the test grid',
	'grid.extras.noText': 'Without a caption and values you cannot read later what you burned.',
	'grid.extras.bothOn': 'The border goes around everything and helps to align the photo.',
	'grid.extras.borderOnly': 'The border helps to align the photo.',
	// The board's own name on the plank, and the tile cut loose from the sheet. Both are
	// values you set and read back, so they are on the test-grid form; see the placement
	// rule in CLAUDE.md.
	'grid.extras.code': 'Add a QR code with the name',
	'grid.extras.cutout': 'Cut the test grid out of the sheet',
	'grid.code.why':
		'Two test grids on the same material look alike. With the code, OpenKerf knows from the photo which one it is.',
	'grid.code.name': 'This test grid is called {name}. The caption shows the name too.',
	'grid.code.size': 'Size of the code',
	'grid.code.cost':
		'The code takes a strip of {strip} below the squares and about {time}. Its dots are {module}.',
	'grid.cutout.setting':
		'Cut at {speed} mm/s and {power}%, {passes}×: the setting from your library for this material and thickness.',
	'grid.cutout.how': {
		one: 'The cut runs {margin} outside the rest. One bridge of {tab} keeps the test grid in the sheet.',
		other: 'The cut runs {margin} outside the rest. {n} bridges of {tab} keep the test grid in the sheet.'
	},
	'grid.cutout.cost': 'Cutting it out takes about {time} extra.',
	'grid.cutout.tile': 'The cut-out test grid is {size}.',
	'grid.extras.untried':
		'The code and the cut-out have never been burned. These sizes and times are calculated, not measured.',
	'grid.label.speed': '{layer}: speed',
	'grid.label.power': '{layer}: power',
	'grid.caption': 'Caption',
	'grid.caption.placeholder': 'for example test back side',
	'grid.caption.hint':
		'Is engraved on the test grid, with the material, thickness and date after it.',
	'grid.preview': 'Preview of the test grid',
	'grid.preview.lastValid': 'Below you see the last test grid that was possible.',
	'grid.preview.overlap':
		'This lies on top of test grid #{id}, which is still on the sheet. Move the {anchor}.',
	'grid.anchor.centreWord': 'centre',
	'grid.anchor.startWord': 'start point',
	'grid.cells': '{n} squares',
	'grid.passesPerCell': '{n}× per square',
	'grid.ofWhich': 'The squares take {size}; the rest is {extras}.',
	'grid.extras.both': 'caption and border',
	'grid.extras.captionOnly': 'caption',
	'grid.extras.borderOnly2': 'border',
	'grid.extras.codeOnly': 'code',
	'grid.extras.captionAndCode': 'caption and code',
	'grid.extras.borderAndCode': 'border and code',
	'grid.extras.allThree': 'caption, border and code',
	'grid.burnTime': 'Burning takes about {time}, without the captions.',
	'grid.cellTitle': '{row} by {column}',
	'grid.tooFar': 'The test grid starts at {position}. That is outside the bed.',
	'grid.tooFar.labels': 'The labels of the rows need about {mm} mm on the left.',
	'grid.tooFar.move': 'Move the {anchor} to the right or down{orText}.',
	'grid.tooFar.orText': ', or switch off the caption',
	'grid.tooFar.cut': 'The cut runs {margin} outside the test grid.',
	'grid.legend.rows': 'Rows: {axis} in {unit}.',
	'grid.legend.columns': 'Columns: {axis}.',
	'grid.legend.fixed': '{axis} is always {value}.',
	'grid.legend.darker': 'Darker burns more.',
	'grid.legend.deepest': 'Darker burns more; {corner} burns deepest.',
	'grid.suggested': {
		one: 'Suggested range, based on 1 setting in your library.',
		other: 'Suggested range, based on {n} settings in your library.'
	},
	'grid.suggested.none': 'There are no settings for this yet, so the range is wide.',
	'grid.done.title': 'Test grid #{id} is on the bed',
	'grid.done.body': '{cells} squares, as one group. After burning, come back for step 3.',
	'grid.done.safety': 'Close the lid, switch the extraction on and show the outline first.',
	'grid.frameRunning': 'Showing outline…',
	'grid.starting': 'Starting…',
	'grid.frameDone': 'The head is tracing the outline. Is your sheet in the right place?',
	'grid.startDone': 'The job is in the queue. Stay with the machine until it is done.',
	'grid.watchOut': 'Note: {what}',
	'grid.suggestRange': 'Suggest range',
	'grid.another': 'Set up another one',
	'grid.draw': 'Draw test grid',
	'grid.drawAnyway': 'Draw without a material',
	'grid.drawWith': 'Draw {cells} squares, {size}',
	'grid.error.refused': 'Drawing failed ({status}).',
	'grid.labelLayer.caption': 'Caption',
	'grid.labelLayer.border': 'Border',
	'grid.labelLayer.code': 'Code',
	'grid.corner.left': 'left',
	'grid.corner.right': 'right',
	'grid.corner.top': 'top',
	'grid.corner.bottom': 'bottom',
	'grid.corner': '{vertical} {horizontal}',
	'grid.time.seconds': '{n} s',
	'grid.time.minutes': '{minutes} min {seconds} s',
	'grid.time.hours': '{hours} h {minutes} min',
	'grid.block.outsideBed': {
		one: 'One shape lies outside the bed. Set Start X or Start Y higher and draw the test grid again.',
		other: '{n} shapes lie outside the bed. Set Start X or Start Y higher and draw the test grid again.'
	},
	'grid.watch.outsideSheet': {
		one: 'One shape lies outside the sheet. There is no material there.',
		other: '{n} shapes lie outside the sheet. There is no material there.'
	},
	'grid.steps': 'Steps for the test grid',
	'grid.step.setUp': 'Set up',
	'grid.step.burn': 'Burn',
	'grid.step.photograph': 'Take a photo',
	'grid.step.bestCell': 'Keep the best square',
	'grid.needsToken': 'Enter the access code to make a test grid.',
	'grid.lead':
		'You burn squares with different settings: {columns}, {rows}. Then you take a photo and tap the best one.',
	'grid.lead.right': 'more {axis} to the right',
	'grid.lead.down': 'more {axis} downwards',
	'grid.recipe': 'Recipe',
	'grid.recipe.none': '— no saved recipes yet —',
	'grid.recipe.pick': '— choose a saved recipe —',
	'grid.recipe.allMaterials': 'all materials',
	'grid.recipe.dontSave': 'Do not save',
	'grid.recipe.save': 'Save recipe…',
	'grid.recipe.namePlaceholder': 'Name, for example birch 3 mm cut',
	'grid.recipe.nameAria': 'Name of this recipe',
	'grid.recipe.saveFailed': 'Saving failed ({status}).',
	'grid.recipe.deleteFailed': 'Removing failed ({status}).',
	'grid.recipe.hint': 'Saves everything here except the caption.',
	'grid.recipe.hint.noMaterial': 'Without a material this recipe is for all materials.',
	'grid.recipe.hint.material': 'For the chosen material. A recipe with the same name is replaced.',
	'grid.none': '— none —',
	'grid.newMaterial.placeholder': 'New material, for example birch plywood',
	'grid.newMaterial.aria': 'Name of a new material',
	'grid.newMaterial.create': 'Add and choose',
	'grid.noRaster.body':
		'OpenKerf cannot burn area layers here, so a test grid of areas stays blank. Choose Engrave lines or Cut.',
	'grid.carriedOver':
		'These are the settings of your last test grid for this material ({date}, #{grid}). You can change them.',
	'grid.cell': 'Square',

	// ── Generators ────────────────────────────────────────────────────────────────
	'gen.withLid': 'With a lid',
	'gen.makePanels': 'Make panels{tail}',
	'gen.underneath': 'Along the underside',
	'gen.barcode.invalid': 'This text does not fit this barcode. Check characters and length.',
	'gen.barcode.type': 'Kind',
	'genPreview.panels': '{n} panels',
	'genPreview.panelsSheets': '{n} panels · sheet 1 of {sheets}',
	'genPreview.pieces': '{n} pieces',
	'genPreview.modules': '{n} modules',
	'genPreview.bars': '{n} bars',
	'genPreview.lastValid': 'Below you see the last shape that was possible.',
	'genPreview.aria': 'Preview, {width} by {height} millimetres',
	'genPreview.sketchAria': 'Sketch of the result',
	'genPreview.calculatingAria': 'Calculating the preview',
	'genPreview.space': 'space',
	'genPreview.offSheet': 'This is outside the sheet.',
	'gen.dimensions': 'Size',
	'gen.fabrication': 'Material and cutting',
	'gen.output': 'Result',
	'gen.box.help': 'The kerf is the width that the laser burns away. Try the fit on scrap first.',
	'gen.help': 'Making it fit',
	'gen.grid.seriesActive': 'Names from a series (on)',
	'gen.grid.series': 'Use names from a series',
	'gen.arc.pathResult': 'The result is a path, so you cannot change the text afterwards.',
	'gen.barcode.numeric': '{type}: enter {digits} digits. OpenKerf adds the check digit.',
	'gen.hinge.help': 'Direction and strength',
	'gen.hinge.mechanics':
		'The sheet bends along the slits. Rotate the group 90° for the other direction. Test it on scrap first.',
	'gen.title': 'Generators',
	'gen.tab.grid': 'Repeat',
	'gen.tab.radial': 'In a circle',
	'gen.tab.polygon': 'Polygon',
	'gen.tab.box': 'Box',
	'gen.tab.qrcode': 'QR code',
	'gen.tab.barcode': 'Barcode',
	'gen.tab.arctext': 'Text on arc',
	'gen.tab.hinge': 'Living hinge',
	'gen.tab.focus': 'Focus test',
	'gen.cannotDraw': 'OpenKerf cannot draw this',
	'gen.incomplete': 'Fill in the empty fields first',
	'gen.needsSelection': 'First select what you want to repeat.',
	'gen.grid.lead': 'Repeats the selection in rows and columns.',
	'gen.columns': 'Columns',
	'gen.rows': 'Rows',
	'gen.gapX': 'Space between columns',
	'gen.grid.go': 'Make {n} copies{tail}',
	// The gap this closes: `grid` copies with a plain `copy(node)` and knows nothing
	// about a list, so a repeated {name} gave the same name as many times as you asked
	// for. The reason it is greyed out is the API's own sentence, `api.gen.noList` —
	// one fact, one sentence, whether you read it here or get it back from the server.
	'gen.followList': 'Each copy gets the next name from the list',
	'gen.radial.lead': 'Repeats the selection around a centre.',
	'gen.count': 'Count',
	'gen.radius': 'Radius',
	'gen.rotateAlong': 'Rotate the copies along',
	'gen.radial.go': 'Place in circle{tail}',
	'gen.polygon.lead': 'Draws a polygon or a star.',
	'gen.corners': 'Corners',
	'gen.innerRadius': 'Inner radius, for a star',
	'gen.centreX': 'Centre X',
	'gen.centreY': 'Centre Y',
	'gen.draw': 'Draw{tail}',
	'gen.box.lead': 'Makes the panels of a box that slot together. Enter the outside size.',
	'gen.width': 'Width',
	'gen.depth': 'Depth',
	'gen.height': 'Height',
	'gen.materialThickness': 'Material thickness',
	'gen.finger': 'Finger width',
	'gen.kerf': 'Kerf',
	'gen.spreadSheets': 'Use more sheets if it does not fit',
	'gen.qr.lead': 'Makes a QR code of a text or a link.',
	'gen.content': 'Content',
	'gen.size': 'Size',
	'gen.barcode.lead': 'Makes a barcode of a text or a number.',
	'gen.arc.lead': 'Places text along an arc.',
	'gen.text': 'Text',
	'gen.letterHeight': 'Letter height',
	'gen.font': 'Font',
	'gen.font.default': 'Default',
	'gen.place': 'Place{tail}',
	'gen.preview.sketch': 'Sketch, not to scale',
	'gen.preview.typeSomething': 'Type something to see it here',
	'gen.preview.calculating': 'Calculating…',
	'gen.tail.sheets': '{parts} on this sheet, {sheets} sheets',
	'gen.tail.fits': '{parts} pieces, fits on this sheet',
	'gen.tail.size': '{width} × {height} mm',
	'gen.hinge.lead': 'Cuts slits that make the sheet bend from top to bottom.',
	'gen.hinge.pattern': 'Pattern',
	'gen.hinge.straight': 'Straight slits',
	'gen.hinge.staggered': 'Staggered rows',
	'gen.hinge.wavy': 'Wavy slits',
	'gen.hinge.slit': 'Slit length',
	'gen.hinge.gap': 'Space in a row',
	'gen.hinge.rows': 'Space between rows',
	'gen.hinge.material':
		'Between two slits {gap} of material stays, and between two rows {row}. Too little breaks when it bends.',
	'gen.hinge.fromSelection': 'Fill the area of the selected shape',
	'gen.hinge.noSelection': 'Select a shape first to fill its area',
	'gen.hinge.left': 'Left',
	'gen.hinge.top': 'Top',
	'gen.hinge.go': 'Make living hinge{tail}',
	'gen.focus.help': 'How to read the result',
	'gen.focus.reading':
		'Find the thinnest, darkest mark and use the height beside it. Afterwards the head goes back to its starting height.',
	'alarm.details': 'Technical details',
	'gen.focus.lead': 'Burns marks at different heights, so you can see where the laser is sharpest.',
	'gen.focus.from': 'Lowest value',
	'gen.focus.to': 'Highest value',
	'gen.focus.marks': 'Marks',
	'gen.focus.mark': 'Length of a mark',
	'gen.focus.gap': 'Space between marks',
	'gen.focus.text': 'Burn the height under each mark',
	'gen.focus.direction': 'From the starting height: + lowers the head, − raises it.',
	'gen.focus.go': 'Make focus test{tail}',
	'genPreview.marks': '{n} marks, {step} apart in height',
	'genPreview.slits': '{n} slits in {rows} rows',

	// ── Edit notices ──────────────────────────────────────────────────────────────
	'notice.corners.skipped': {
		one: 'One corner was skipped: a side is too short, or an arc meets there.',
		other: '{n} corners were skipped: a side is too short, or an arc meets there.'
	},
	'notice.split.done': '{n} separate shapes made.',
	'notice.split.nothing': 'This shape is one piece, so there is nothing to split.',
	'notice.import.added': {
		one: '1 shape added and selected. Drag it into place.',
		other: '{n} shapes added and selected. Drag them into place.'
	},
	'notice.import.textsMissing': {
		one: '1 text from the file could not be converted and is missing from the sheet: {texts}.',
		other: '{n} texts from the file could not be converted and are missing from the sheet: {texts}.'
	},
	'notice.fill.filled': {
		one: '1 shape filled. An area layer now burns the whole area.',
		other: '{n} shapes filled. An area layer now burns the whole area.'
	},
	'notice.fill.cleared': {
		one: 'Fill removed from 1 shape.',
		other: 'Fill removed from {n} shapes.'
	},
	'notice.bridges.done': {
		one: 'One shape got {count} bridges of {length} mm.',
		other: '{n} shapes got {count} bridges of {length} mm.'
	},
	'notice.bridges.doneSkipped': {
		one: 'One shape got {count} bridges of {length} mm. One was skipped, because it cannot have bridges.',
		other: '{n} shapes got {count} bridges of {length} mm. {skipped} were skipped, because they cannot have bridges.'
	},
	'notice.bridges.cleared': {
		one: 'Bridges removed from one shape.',
		other: 'Bridges removed from {n} shapes.'
	},
	'notice.fill.skipped': {
		one: 'One was skipped: a line has no inside.',
		other: '{n} were skipped: a line has no inside.'
	},
	'notice.layer.assigned': {
		one: '1 shape into {layer}{removed}.',
		other: '{n} shapes into {layer}{removed}.'
	},
	'notice.layer.newLayer': 'a new layer “{name}”',
	'notice.layer.existing': 'layer “{name}”',
	'notice.layer.removedFrom': {
		one: ', taken out of 1 assignment',
		other: ', taken out of {n} assignments'
	},
	'notice.prune.done': {
		one: '1 empty layer removed.',
		other: '{n} empty layers removed.'
	},
	'notice.prune.none': 'There are no empty layers.',
	'notice.failed': 'That did not work.',
	'notice.sheets.spread':
		'This does not fit on one sheet, so it is now on {n}. You see them above the bed.',

	// ── Setup ─────────────────────────────────────────────────────────────────────
	'setup.head.type': 'Machine type · OpenKerf',
	'setup.whichKind': 'Which {kind}?',
	'setup.whichModel': 'Which model?',
	'setup.catalogue.from': 'This list comes from MeerK40t.',
	'setup.catalogue.other': 'Other machines',
	'model.newly': 'Older CO2 laser that works with NewlyDraw',
	'model.grbl': 'Laser with a GRBL controller',
	'model.fluidnc': 'Laser with an ESP32 controller that runs FluidNC',
	'model.k40mks': 'K40 laser with a Makerbase MKS DLC32, bed 405 × 285 mm',
	'model.k40grbl': 'K40 laser with a GRBL controller',
	'model.ortur': 'Diode laser from Ortur',
	'model.longer': 'Diode laser from Longer, 5, 10 or 20 W. Check the size of your bed.',
	'model.galvo': 'Galvo laser with a JCZ controller, as used with EZCad2',
	'model.galvo.mopa': 'Galvo laser with a JCZ controller and MOPA',
	'model.galvo.co2': 'Galvo laser with a JCZ controller and a CO2 source',
	'model.galvo.uv': 'Galvo laser with a JCZ controller and a UV source',
	'model.m2nano': 'The usual controller of a K40: small and mostly green',
	'model.m3nano': 'A newer controller for the K40, mostly purple',
	'model.moshi': 'Red controller with two large black heat sinks, from around 2013',
	'setup.catalogue.filtered': 'You only see models of the kind you chose.',
	'setup.catalogue.showAllLink': 'Show all',
	'setup.catalogue.unsure': 'Not sure of the brand? Choose the kind that matches your controller.',
	'setup.catalogue.later': 'You can change the settings later.',
	'setup.searchTypes': 'Search by brand or model…',
	'setup.loadingCatalogue': 'Loading the models…',
	'setup.nothingFound': 'Nothing found for “{query}”.',
	'setup.nothingFound.within': 'Nothing found for “{query}” in this kind.',
	'setup.kindEmpty': 'There are no models of this kind.',
	'setup.catalogue.empty': 'There are no models to show. Check whether OpenKerf is running.',
	'setup.showAllModels': 'Show all models',
	'setup.head.name': 'Name · OpenKerf',
	'setup.noType': 'No model chosen yet',
	'setup.noType.body': 'Choose a model first.',
	'setup.toTypeChoice': 'Choose a model',
	'setup.nameIt': 'Give the machine a name',
	'setup.nameIt.body': 'You see this name at the top of the screen.',
	'setup.nameIt.bodyModel': 'You see this name at the top of the screen. The model is {model}.',
	'setup.found': 'Found: {what}. OpenKerf fills in the connection in the next step.',
	'setup.nameClash':
		'There is already a machine called “{name}”. You would not be able to tell them apart.',
	'setup.nameClash.fix': 'Use “{name}”',
	'setup.create': 'Add machine',
	'setup.head.kind': 'Kind of machine · OpenKerf',
	'setup.whatKind': 'What kind of machine do you have?',
	'setup.whatKind.body':
		'Switch the laser on and connect it to this computer or network. OpenKerf then finds it. Or choose it below.',
	'setup.scan.title': 'Let OpenKerf find it',
	'setup.scan.again': 'Search again',
	'setup.scan.start': 'Search for machines',
	'setup.scan.running': 'Searching… {seconds} s',
	'setup.scan.what':
		'OpenKerf looks at the USB and serial ports and at your network. That takes a few seconds.',
	'setup.scan.slow': 'This takes longer than usual. You can stop and choose the machine below.',
	'setup.scan.stop': 'Stop searching',
	'setup.scan.promise': 'Searching changes nothing and moves nothing.',
	'setup.scan.found': {
		one: 'One machine found',
		other: '{n} machines found'
	},
	'setup.transport.usb': 'USB',
	'setup.transport.serial': 'Serial',
	'setup.transport.network': 'Network',
	'setup.certainty.answered': 'Found',
	'setup.certainty.answered.why': 'This machine answered',
	'setup.certainty.probable': 'Probably',
	'setup.certainty.probable.why': 'The control chip is known, but the machine did not answer',
	'setup.certainty.guess': 'Not sure',
	'setup.certainty.guess.why': 'More kinds of machine use this chip. Check the model yourself.',
	'setup.whichModel.short': 'Which model?',
	'setup.model': 'Model',
	'setup.suggestion': 'Suggestion: {label}',
	'setup.addThis': 'Add this machine',
	'setup.noModel':
		'A machine is connected, but OpenKerf does not know which model it is. Choose it below.',
	'setup.nothing': 'Nothing found',
	'setup.nothing.body': 'Check that the machine is on and connected, or choose it below.',
	'setup.searchedIn': 'Searched in {where} · {seconds}s',
	'setup.searchedIn.nothing': 'nothing',
	'setup.orPick': 'Or choose it yourself',
	'setup.orPick.body': 'In the next step you choose the model.',
	'setup.models': {
		one: '1 model',
		other: '{n} models'
	},
	'setup.models.none': 'no models',
	'setup.notListed': 'Is your machine not in the list?',
	'setup.head.workarea': 'Work area · OpenKerf',
	'setup.noMachine': 'No machine chosen',
	'setup.noMachine.body': 'Choose or add a machine first.',
	'setup.toOverview': 'To your machines',
	'setup.connection.filled': 'The connection that was found is filled in.',
	'setup.connection.unknown': 'These settings do not fit this machine. Nothing has changed.',
	'setup.connection.notYet': 'OpenKerf is not connected to the machine yet.',
	'setup.connection.word.interface': 'Connection',
	'setup.connection.word.address': 'Address',
	'setup.connection.word.port': 'Port',
	'setup.connection.value.udp': 'network (UDP)',
	'setup.connection.value.usb': 'USB',
	'setup.bedSize': 'How big is the bed?',
	'setup.noBedSize': 'The size of the bed is not known.',
	'setup.whereIsZero': 'Where is 0,0?',
	'setup.corner.auto': 'As set in the machine',
	'setup.corner.topLeft': 'Top left',
	'setup.corner.topRight': 'Top right',
	'setup.corner.bottomLeft': 'Bottom left',
	'setup.corner.bottomRight': 'Bottom right',
	'setup.corner.centre': 'Centre',
	'setup.corner.hint':
		'The corner the head goes to with Home. If you do not know, choose “As set in the machine”.',
	'setup.bedAria': 'The bed is {width} by {height} millimetres',
	'setup.zeroOnDot': '0,0 is at the dot.',
	'setup.zeroByMachine': 'The machine decides where 0,0 is.',
	// ── The laser itself ──────────────────────────────────────────────────────────
	//
	// The kind of laser and the tube power. Both are asked once, in the wizard, because
	// they are facts about the machine and not about a drawing — and because without
	// them nothing can tell which of somebody else's settings would suit this laser.
	// MeerK40t's registry carries no wattage anywhere, so the power has to be asked;
	// the kind is derived from the catalogue line the machine was made from and shown
	// prefilled, because a reader should not have to translate a driver name.
	'setup.laser': 'The laser',
	'setup.laser.kind': 'Kind of laser',
	'setup.laser.watt': 'Tube power',
	'setup.laser.watt.why':
		'You find it on the tube or the invoice. It decides which settings can fit: the same percentage on twice the power burns too deep.',
	'setup.laser.watt.where': 'Where to find this',
	'setup.laser.wattUnknown': 'Power not known',
	'setup.laser.wattUnknown.then': 'Without the power OpenKerf only searches by kind of laser.',
	'setup.laser.lens': 'Lens',
	// The six kinds. Values of `catalogue_schema.LASER_KINDS`, so a preset from the
	// shared catalogue and a machine of ours speak of the same thing.
	'laser.kind.co2Glass': 'CO2 with a glass tube',
	'laser.kind.co2Rf': 'CO2 with an RF metal tube',
	'laser.kind.diode': 'Diode',
	'laser.kind.fiber': 'Fiber',
	'laser.kind.uv': 'UV',
	'laser.kind.unknown': 'Not known',
	'setup.capabilities': 'What does this machine have?',
	'setup.hasZ': 'Z axis (the bed or the head moves up and down)',
	'setup.hasAutofocus': 'Autofocus',
	'setup.more': 'More settings for this machine',
	'setup.more.what': 'such as mirroring and connection',
	'setup.more.whatRuida': 'such as the network address and mirroring',
	'setup.address.here': 'First enter the network address of the Ruida below: numbers only, for example 192.168.1.100.',
	'setup.address.missing': 'First enter the network address of the Ruida. OpenKerf cannot connect without it.',
	'setup.address.enter': 'Enter address',
	'setup.more.warning':
		'These settings come from MeerK40t, in English. You mostly need them only if your machine works mirrored or rotated.',
	'setup.showHidden': 'Show all settings',
	'setup.skip': 'Skip',
	'setup.saving': 'Saving…',
	'setup.saveAndFinish': 'Save and finish',
	'setup.head.done': 'Done · OpenKerf',
	'setup.gone': 'This machine is not here any more',
	'setup.gone.path': 'There is no machine called “{path}”.',
	'setup.gone.noPath': 'No machine was chosen.',
	'setup.gone.bookmark': 'You may have used an old bookmark.',
	'setup.firstJob': 'Press Show outline before your first job. The head moves without burning, so you see if it goes right.',
	'setup.sheetFits': 'Make your sheet as large as this bed?',
	'setup.sheetFits.body': 'Your sheet is {sheet}, the bed of {machine} is {bed}.',
	'setup.sheetFits.thisMachine': 'this machine',
	'setup.sheetFits.offcut':
		'The sheet is the material you put in the machine. If you use a piece {width} mm wide, leave it as it is.',
	'setup.firstCut': 'To your first cut',
	'setup.anotherMachine': 'Add another machine',
	'setup.toWorkArea': 'To the design',
	'setup.backToWorkArea': 'Back to the design',
	'setup.progress': 'Progress',
	'setup.stepOf': 'Step {n} of {total}',
	'setup.done.draw.title': 'Draw something or add a design',
	'setup.done.draw.body': 'Draw with the tools on the left, or add a file.',
	'setup.done.layer.title': 'Choose a layer',
	'setup.done.layer.body': 'A layer sets speed and power. Unsure? Burn a test grid first.',
	'setup.done.frame.body': 'The head moves around your work, so you see if it fits.',
	'setup.done.start.body': 'Close the lid, switch the extraction on and stay with it.',
	'setup.ready': '{machine} is ready',
	'setup.added': '{machine} is added',
	'setup.ready.plain': 'The machine is ready',
	'setup.sheetToBed': 'Resize sheet',
	'setup.sheetLeave': 'Keep sheet',
	'setup.sheetNow': '{sheet} is now {size}.',
	// ── The offer of starting points ──────────────────────────────────────────────
	//
	// One card, two surfaces: the top of the material library and the last step of
	// setup. It exists for one moment — a machine has just been defined and there is
	// not one setting for it — and everything in it is measured on the author's own
	// library, where the active laser had three settings of its own and a phantom
	// profile beside it carried twenty-six.
	'starter.region': 'Settings for this machine',
	'starter.title.nothing': 'This machine has no settings yet.',
	'starter.title.unburned': 'Nothing has been tested on this machine yet.',
	'starter.title.askMachine': 'What kind of laser is this?',
	// Two headings for one state, because it has two causes. The wizard fills the kind
	// in from the entry the machine was made from, so on most machines the wattage is
	// the only thing missing — and heading that card "What kind of laser is this?" asks
	// a question the two lines below it already answer.
	'starter.title.askWatt': 'How much power does this laser have?',
	'starter.away': 'Stop asking',
	'starter.away.why': 'Hides this for good for this machine',
	'starter.machine.none': 'There is no active machine to find settings for.',
	// One word for both values, because a machine that has not said what kind of laser
	// it is and one that has not said how strong it is are the same silence.
	'starter.unrecorded': 'not known',
	'starter.has.emptyLibrary': 'The library has no materials yet either.',
	'starter.has.none': {
		one: 'The one material in the library has no setting for it.',
		other: 'None of the {n} materials in the library has a setting for it.'
	},
	'starter.has.some': {
		one: 'One of the {known} materials in the library has a setting for it.',
		other: '{n} of the {known} materials in the library have a setting for it.'
	},
	'starter.has.unburned': {
		one: 'Its one setting comes from a catalogue and was never burned here.',
		other: 'Its {n} settings come from a catalogue and were never burned here.'
	},
	'starter.ask.body':
		'OpenKerf needs both to find settings that fit. A CO2 setting does not work on a diode laser, and the same percentage on twice the power burns too deep.',
	'starter.ask.record': 'Save and search',
	'starter.ask.kindFirst': 'Choose the kind of laser first',
	'starter.unburned.body':
		'Settings from a catalogue come from other people’s lasers. Burn a test grid to know what works on yours.',
	'starter.unburned.grid': 'Burn a test grid',
	'starter.hide': 'Hide list',
	'starter.looking': 'Searching…',
	'starter.look': 'Show starting values',
	'starter.look.hint': 'OpenKerf only searches when you press the button.',
	'starter.from.seed': 'These starting values come with OpenKerf.',
	'starter.from.seedOffline':
		'The shared catalogue cannot be reached. These starting values come with OpenKerf.',
	'starter.from.shared': 'From the shared catalogue, downloaded on {when}.',
	'starter.from.sharedUndated': 'From the shared catalogue, date unknown.',
	'starter.from.old': 'This copy is more than a month old.',
	'starter.refresh': 'Download again',
	// CC BY is not decoration: a row copied without its credit cannot lawfully be
	// passed on again, so the credit is on screen at the moment of copying.
	'starter.licence': 'Shared by {who} under {license}.',
	'starter.powerUnknown.note':
		'The power of this laser is not known, so these only match the kind of laser.',
	'starter.skipped': {
		one: 'One entry in this catalogue could not be read and is left out.',
		other: '{n} entries in this catalogue could not be read and are left out.'
	},
	'starter.rows.count': {
		one: 'Starting values for one material.',
		other: 'Starting values for {n} materials.'
	},
	'starter.allStartingPoints':
		'Someone typed these values; they were not measured on a test grid. Burn a test grid before you trust them.',
	'starter.take': 'Add',
	'starter.take.why': 'Adds the settings for {material} to the library, for this machine',
	'starter.tier.measured': 'tested',
	'starter.tier.startingPoint': 'starting value',
	'starter.row.values': '{speed} mm/s at {power}%',
	'starter.row.unmatched': 'power not compared',
	'starter.rows.none': 'The catalogue has no starting values for this laser yet.',
	'starter.took': {
		one: 'One setting added for {material}.',
		other: '{n} settings added for {material}.'
	},
	'starter.undo': 'Undo',
	// The door for when there is nothing to offer: a machine with settings of its own,
	// or one whose reader waved the offer away. Without it the shared catalogue has no
	// way in at all, which is measured — on the author's own library the active laser
	// carries three settings it measured itself, so the card never appears.
	'starter.door': 'Search the shared catalogue',
	'starter.door.body': 'See what others measured on a laser like {machine}, per material.',
	'setup.step.kind': 'Kind',
	'setup.step.model': 'Model',
	'setup.step.name': 'Name',
	'setup.step.settings': 'Set up',
	'setup.step.done': 'Done',
	'setup.imported':
		'{label} is added. Check the address and the bed size before you burn anything.',
	'setup.imported.skipped': {
		one: '{label} is added, without 1 setting that OpenKerf does not know. Check the address and bed size before you burn anything.',
		other: '{label} is added, without {n} settings that OpenKerf does not know. Check the address and bed size before you burn anything.'
	},
	'setup.head.machines': 'Machines · OpenKerf',
	'setup.yourMachines': 'Your machines',
	'setup.none.title': 'No machine yet',
	'setup.none.body':
		'Add your laser. OpenKerf then knows how big the bed is and what the machine can do.',
	'setup.inUse': 'In use',
	'setup.use': 'Use',
	'setup.settings': 'Settings',
	'setup.exportProfile': 'Export profile',
	'setup.addMachine': 'Add machine',
	'setup.importProfile': 'Import profile…',
	'setup.field.bedwidth': 'Bed width',
	'setup.field.bedheight': 'Bed height',
	'setup.field.interface': 'Connection',
	'setup.field.address': 'Address',
	'setup.field.serialPort': 'Serial port',
	'setup.field.port': 'Port',
	'setup.import.failed': 'Reading the file failed ({status}).',
	'setup.create.failed': 'Adding the machine failed ({status}).',
	'setup.profile.title': 'Profile {label}',
	'setup.profile.known': '{name}, {n} settings.',
	'setup.profile.unknown':
		'OpenKerf does not know this type of machine ({type}), so adding it will fail. Update MeerK40t first.',
	'setup.profile.local': 'These belong to the original machine, so check them for yours: {values}.',
	'setup.profile.create': 'Add machine',
	'setup.profile.cancel': 'Cancel',
	'setup.placeholder.title': 'Example machine',
	'setup.placeholder.body':
		'MeerK40t added this machine ({label}) itself. The bed size and the connection are a guess, so check them before you burn anything.',
	'setup.placeholder.yours':
		'Do you have exactly this machine? Give it a name and the right bed size, and it becomes yours.',
	'setup.placeholder.adopt': 'Check and use',

	// ── Errors from our own layer ────────────────────────────────────────────────
	'shape.textNamed': 'Text “{text}”',
	'shape.rect': 'Rectangle',
	'shape.ellipse': 'Ellipse',
	'shape.circle': 'Circle',
	'shape.line': 'Line',
	'shape.polyline': 'Polyline',
	'shape.path': 'Path',
	'shape.point': 'Point',
	'shape.text': 'Text',
	'shape.image': 'Image',
	'shape.group': 'Group',
	'shape.groupOf': 'Group of {n} shapes',
	'error.searchFailed': 'Searching failed.',
	'error.insertFailed': 'Adding it failed.',
	'error.importFailed': 'Importing it failed.',
	'error.materialFailed': 'Creating the material failed.',
	'error.photoFailed': 'Saving the photo failed.',
	'error.presetFailed': 'Making the setting failed.',
	'error.noToken': 'The access code is missing or wrong, so you cannot edit.',
	'error.network': 'Network error: {message}',
	'error.editRefused': 'OpenKerf could not make this change ({status}).',
	'error.noNetwork':
		'This device has no network. The machine carries on. You see it here again once you are connected.',
	'error.serverGone':
		'OpenKerf is not responding, so this did not arrive. Check whether OpenKerf is still running.',
	'error.tokenRefused':
		'This access code is not right. You find the right one in the window OpenKerf runs in.',
	'error.tokenNeeded':
		'Others on the network can reach this OpenKerf. Enter the access code before you go on.',
	'error.machineRefused': 'The machine refused this (error code {status}).',
	'error.engineRefused': 'OpenKerf could not do this ({status}).',
	'error.libraryRefused': 'The material library could not do this ({status}).',
	'error.noMachine': 'No connection to the machine. Try again.',
	'operation.mark': 'Mark',
	'source.verified': 'Tested',
	'source.verified.means': 'Burned and judged on a test grid.',
	'source.changed': 'Changed since the test',
	'source.changed.means': 'Comes from a test grid, but the values were changed afterwards.',
	'source.changed.advice': 'Try it on scrap first.',
	'source.manual': 'Entered by you',
	'source.manual.means': 'These values were not measured.',
	'source.extrapolated': 'Calculated',
	'source.extrapolated.means': 'Calculated from another thickness, never burned.',
	'source.extrapolated.advice': 'Try it on scrap first, with less power.',
	'source.imported': 'Imported',
	'source.imported.means': 'From someone else’s machine.',
	'source.imported.advice': 'Every laser is different, so see this as a starting value.',
	'kind.co2Ruida': 'CO2 with Ruida or Newly',
	'kind.co2Ruida.blurb':
		'Large machine with a glass tube, water cooling and usually a Z axis. K50, K60 and larger.',
	'kind.k40': 'K40 CO2',
	'kind.k40.blurb': 'The blue 40 W machine, with an M2 or M3 Nano controller.',
	'kind.diode': 'Diode laser with GRBL',
	'kind.diode.blurb':
		'Open machine without cooling, such as Ortur, Longer, Sculpfun or home-built.',
	'kind.galvo': 'Galvo, fiber or UV',
	'kind.galvo.blurb': 'Laser head on a stand that marks metal, with a Balor controller.',

	// ── Welcome ───────────────────────────────────────────────────────────────────
	'welcome.title': 'Set up your machine',
	'welcome.lead': 'OpenKerf then knows how big your bed is. Five steps, about a minute. You can change everything later.',
	'welcome.asks.kind': 'Four kinds to choose from',
	'welcome.asks.model': 'The models of that kind',
	'welcome.asks.name': 'You see it at the top of the screen',
	'welcome.asks.workarea': 'Work area',
	'welcome.asks.workarea.body': 'Width, height and where 0,0 is',
	'welcome.after': 'Then:',
	'welcome.after.design': 'Design',
	'welcome.after.cut': 'Cut',
	'welcome.lookAround': 'Continue without a machine',
	'welcome.lookAround.body': 'You can draw, but not burn. The bed size you see is then an example.',

	// ── Connection ────────────────────────────────────────────────────────────────
	'connection.minutes': '{n} min',
	'connection.lost.body':
		'What you draw or set now does not arrive. The values you see are the last known ones.',
	'connection.lost.bodyFor':
		'No response for {duration}. What you draw or set now does not arrive; the values are the last known ones.',
	'connection.stillBurning':
		'The machine carries on. Now you can only stop it with the button on the machine.',
	'connection.retryNow': 'Try again now',
	'connection.autoIn': 'automatically in {seconds} s',
	'connection.connecting': 'connecting…',

	// ── Test-grid result ──────────────────────────────────────────────────────────
	'result.title': 'Steps 3 and 4: photo and setting',
	'result.cell': 'Row {row}, column {column}: {values}',
	'result.pickGrid': 'Choose a test grid',
	'result.pickGrid.option': 'Choose a test grid…',
	'result.noMaterial': 'no material',
	'result.withPhoto': '· with photo',
	'result.waitingPhoto': '· no photo yet',
	// Step 3 starts with the photograph: the code on the plank names its own board, so
	// the reader does not have to find it in a list. The four ways this can fail each send
	// the reader somewhere else, so the server's own sentence stands and this only adds the
	// way out that is on screen anyway.
	'result.read.how':
		'Take a photo straight from above, with the code in view. OpenKerf then finds the right test grid.',
	'result.read.busy': 'Reading the code…',
	'result.read.found': 'This is test grid {name}. The photo is saved with it.',
	'result.read.failed': 'Reading this photo failed.',
	'result.read.orPick': 'Choose the test grid from the list instead.',
	'result.sift': 'Search by name, material or thickness',
	'result.sift.none': 'No test grid matches {what}.',
	'result.noGrids': 'No test grids yet. Draw and burn one above, then take its photo here.',
	'result.saved': {
		one: '1 setting saved with {material}, in the material library.',
		other: '{n} settings saved with {material}, in the material library.'
	},
	'result.thisMaterial': 'this material',
	'result.burnFirst': 'Burn this test grid and take a photo of it.',
	'result.burnFirst.how':
		'Straight from above, with everything in view. You align the corners afterwards.',
	'result.photoAlt': 'Photo of the burned test grid',
	'result.corner.drag': 'Drag corner {corner}',
	'result.corner.topLeft': 'top left',
	'result.corner.topRight': 'top right',
	'result.corner.bottomRight': 'bottom right',
	'result.corner.bottomLeft': 'bottom left',
	'result.dragCorners': 'Drag the four corners to those of the test grid',
	'result.rowColumn': 'row {row}, column {column} · {values}',
	'result.tapBest': 'Tap the best square',
	'result.alignDone': 'Alignment is done',
	'result.align': 'Align photo',
	'result.otherPhoto': 'Another photo',
	'result.undoChoice': 'Row {row}, column {column}, {values}: remove from choice',
	'result.chip': 'row {row}, col {column}: {values}',
	'result.noneChosen': 'No square chosen yet',
	'result.makePresets': {
		one: 'Save as setting',
		other: 'Save as {n} settings'
	},
	'result.makePreset': 'Save as setting',
	'result.becamePreset': 'Saved as setting:',
	'result.pointHighlights': 'Point at one to see its square on the photo.',
	'result.gridNoMaterial': 'This test grid has no material, so it cannot become a setting',
	'result.align.failed': 'The alignment was not saved.',
	'result.align.failedOffline': 'The alignment was not saved: there is no connection.',

	// ── Sheet material ────────────────────────────────────────────────────────────
	'sheetMat.applies': 'For {sheet}, {size}. Every sheet has its own material.',
	'sheetMat.notFilled': 'Not entered',
	'sheetMat.add': 'Add',
	'sheetMat.notListed': 'Add another material',
	'sheetMat.thickness': 'Thickness in millimetres',
	'sheetMat.other': 'other',
	'sheetMat.otherAria': 'Another thickness in millimetres',
	'sheetMat.noMaterial':
		'Without a material the library shows everything, and OpenKerf cannot check whether settings fit this sheet.',
	'sheetMat.noPresets': 'No settings for this material yet. You make them with a test grid.',
	'sheetMat.presets': {
		one: 'The library has 1 setting for this material.',
		other: 'The library has {n} settings for this material.'
	},
	'sheetMat.presetsAround': {
		one: 'The library has 1 setting for this material around {thickness} mm.',
		other: 'The library has {n} settings for this material around {thickness} mm.'
	},

	// ── Sheet tabs ────────────────────────────────────────────────────────────────
	'sheets.elements': {
		one: '1 shape',
		other: '{n} shapes'
	},
	'sheets.materialNotFilled': 'not entered',
	'sheets.tiling.head': 'Larger than the bed',
	'sheets.tiling.why':
		'A sheet larger than the bed is burned in tiles. The tiles overlap, and marks in the overlap line them up. These values decide how much room that takes.',
	'sheets.tiling.margin': 'Margin (mm)',
	'sheets.tiling.overlap': 'Overlap (mm)',
	'sheets.tiling.marker': 'Mark (mm)',
	'sheets.removeSheet': 'Remove sheet',
	'sheets.needsOne': 'A project needs at least one sheet',
	'sheets.removeAsk': 'Remove {sheet} with {what}? You cannot undo this.',
	'sheets.removeConfirm': 'Remove sheet and {what}',

	// ── Camera calibration & fonts ────────────────────────────────────────────────
	'calibrate.title': 'Align the camera',
	'calibrate.lead':
		'Drag the four points to the corners of the bed. Start top left and go clockwise.',
	'calibrate.which': 'Camera',
	'calibrate.stageAria': 'Camera view with four corner points you can drag',
	'calibrate.rawAlt': 'Unprocessed camera image',
	'font.label': 'Font ({n} available)',
	'font.label.current': 'Font ({n} available), now {current}',
	'font.search': 'Search fonts…',
	'font.listAria': 'Font',
	'font.default': 'Default',
	'font.sample': 'Handmade 123',
	'font.more': '{n} more. Type to search.',
	'font.import.close': 'Close',
	'font.import.open': 'Add a font',
	'font.import.why':
		'OpenKerf can only use .ttf fonts. For these fonts on your computer it makes a copy that works.',
	'font.import.search': 'Search in {n} fonts…',
	'font.import.nothing': 'No other fonts found.',

	// ── Clipart ───────────────────────────────────────────────────────────────────
	'clipart.title': 'Search clipart',
	'clipart.lead':
		'Searches public collections. The licence beside each result says whether you may sell what you make with it.',
	'clipart.placeholder': 'for example heart, star, bird',
	'clipart.width': 'Width (mm)',
	'clipart.searching': 'Searching…',
	'clipart.search': 'Search',
	'clipart.unavailable': '{reason} You do see the other results.',
	'clipart.insert': 'Add it, {width} mm wide',
	'clipart.licenceUnknown': 'licence unknown',
	'clipart.source': 'source',
	'clipart.nothing': 'Nothing found. English words often give more results.',
	'clipart.typeWord': 'Type a word and press Enter.',
	'clipart.shown': { one: '{n} result', other: '{n} results' },
	'clipart.fetching': 'Adding…',
	'clipart.more': 'More results',

	// ── Corners & offset ──────────────────────────────────────────────────────────
	'corners.title': 'Corners',
	'corners.styleAria': 'Corner style',
	'corners.round': 'Round',
	'corners.chamfer': 'Chamfer',
	'corners.size': 'Size',
	'corners.chamferWarning':
		'The shape becomes a path: you can then no longer change width and height separately. You can undo this.',
	'corners.roundKeeps': 'It stays a rectangle, so you can change the radius later.',
	'corners.doRound': 'Round corners',
	'corners.doChamfer': 'Chamfer corners',
	'corners.shapes': {
		one: '1 shape',
		other: '{n} shapes'
	},
	'corners.button': '{shapes}: {what}',
	'corners.buttonSize': '{shapes}: {what}, {size} mm',
	'offset.title': 'Offset',
	'offset.distance': 'Distance',
	'offset.outward': 'outward',
	'offset.inward': 'inward',
	'offset.reading': '{mm} mm {direction}',
	'offset.fillIn': 'Enter a distance. A negative one goes inward.',
	'offset.explain': 'A new path appears beside the shape. The shape itself stays.',
	'offset.make': 'Make offset',
	'offset.button': '{shapes}: {mm} mm {direction}',

	// ── Leftovers found by looking ────────────────────────────────────────────────
	'alarm.seen': 'Seen',
	'calibrate.corner': 'Corner {corner}',
	'calibrate.clear': 'Remove camera alignment',
	'clipart.thatIsAll': 'these are all results',
	'panel.image': 'Image',
	'panel.image.on': '{n} on',
	'panel.image.clearAll': 'Remove all effects',
	'panel.image.kind': 'kind',
	'sheets.addSheet': 'Add a sheet',
	'sheets.unnamed': 'Sheet {n}',
	'text.height': 'Height (mm)',
	'text.update': 'Update',
	'text.place': 'Place',
	'text.title': 'Place text',
	'text.label': 'Text',
	'text.placeholder': 'for example Stellendam',
	'text.tracking': 'Letter spacing',
	'text.alignment': 'Alignment',
	'text.left': 'Left',
	'text.centred': 'Centred',
	'text.right': 'Right',
	'layout.lookingForMachine': 'Looking for your machine…',

	// ── The rotary: burning on a cylinder ─────────────────────────────────────
	//
	// Machine-wide, so it lives with the machine settings. The sentences here say what
	// the numbers *do*, because a factor of 1.036 means nothing on its own — and because
	// the one thing that goes wrong on a rotary (a job that silently comes out stretched)
	// costs the workpiece and there is only one of those.
	'rotary.head': 'Rotary · OpenKerf',
	'rotary.title': 'Rotary',
	'rotary.intro': 'A rotary turns a round object under the head. What you draw 30 mm tall is 30 mm tall on it.',
	'rotary.forMachine': 'These settings are for {machine}.',
	'rotary.needsMachine': 'Choose a machine first. The settings of a rotary belong to one machine.',
	'rotary.backToMachines': 'Back to machines',
	'rotary.engineOwn':
		'This machine uses the rotary settings of MeerK40t. Change them in the settings of the machine.',
	'rotary.use': 'Burn on a round object',
	'rotary.use.hint': 'Switch this on when the rotary is in place and the object turns freely.',
	'rotary.kind': 'Kind of rotary',
	'rotary.kind.chuck': 'Chuck, by diameter',
	'rotary.kind.roller': 'Rollers, by circumference',
	'rotary.diameter': 'Diameter of the object',
	'rotary.diameter.hint':
		'Measure it where the design goes. A mug is not the same width everywhere.',
	'rotary.circumference': 'Circumference of the object',
	'rotary.circumference.hint':
		'Draw a line, roll the object round once and measure the distance. That is more exact than the diameter.',
	'rotary.circumference.is': 'Once round is {mm} mm.',
	'rotary.scale': 'Y scale',
	'rotary.scale.explain':
		'The scale corrects a rotary that turns too far or not far enough. Leave it at 1 if the controller already converts Y to rotation, or it is corrected twice.',
	'rotary.scale.source.none': 'No correction, the controller converts it',
	'rotary.scale.source.manual': 'Enter a factor',
	'rotary.scale.source.steps': 'Calculated from the two motors',
	'rotary.scale.factor': 'Factor',
	'rotary.scale.flatSteps': 'Steps per mm of the flat bed',
	'rotary.scale.rotarySteps': 'Steps per mm of the rotary',
	'rotary.scale.now': 'Y is sent to the machine multiplied by {factor}.',
	'rotary.scale.example': 'A shape of {drawn} mm tall becomes {burned} mm around the object.',
	'rotary.scale.range': 'Use a factor between {min} and {max}. The machine refuses anything else.',
	'rotary.calibrate.title': 'Calculate the factor from a burned line',
	'rotary.calibrate.body':
		'Burn a line of a known length around the object, measure it and enter both. Repeat to refine it.',
	'rotary.calibrate.commanded': 'Length you drew',
	'rotary.calibrate.measured': 'Length you measured',
	'rotary.calibrate.preview': 'This gives a factor of {factor}.',
	'rotary.calibrate.apply': 'Use this factor',
	'rotary.calibrate.last':
		'Last time: {commanded} mm drawn, {measured} mm measured, factor {factor}.',
	'rotary.save': 'Save rotary',
	'rotary.saved': 'Saved. The next job uses these settings.',
	'rotary.overlap':
		'The work is {work} mm tall, but the object is {circumference} mm around. The end will burn over the beginning.',
	'rotary.failed': 'The machine refused this rotary setting ({status}).',
	'rotary.safety.frame': 'Show outline moves the head over the width of the work and turns the object for the height.',
	'rotary.safety.preflight':
		'The check before the start says that the rotary is on and how Y is scaled.',
	'rotary.safety.position':
		'Put your work at the top of the sheet, and burn the calibration line in the same place.',
	'rotary.checklist.title': 'The first time at the machine',
	'rotary.checklist.intro':
		'OpenKerf has not been tested with a real rotary yet. Follow these steps and compare what you see.',
	'rotary.checklist.1':
		'Fit the rotary with a straight glass, switch the laser off by key, and push the head above the middle.',
	'rotary.checklist.2': 'Set the pulses per turn and the diameter on the panel of the Ruida.',
	'rotary.checklist.3':
		'Switch the rotary on here, enter the diameter, and leave the scale at no correction.',
	'rotary.checklist.4': 'Press Home. OpenKerf asks if the bed is clear: choose Do not home. If it does not ask, stop here.',
	'rotary.checklist.5':
		'Draw a rectangle of 10 × 100 mm in a cut layer with low power. The check must show the rotary, factor 1.',
	'rotary.checklist.6': 'Burn it, and measure around the object how long the line is.',
	'rotary.checklist.7':
		'Enter 100 and what you measured above. For example, 96.5 mm gives a factor of 1.0363.',
	'rotary.checklist.8':
		'Burn it again and measure. It must be within half a millimetre of 100 mm; if not, enter it once more.',
	'rotary.checklist.9':
		'Burn a rectangle as tall as the circumference. If the end does not meet the beginning, the diameter is wrong.',
	'rotary.checklist.10': 'Write down the factor. It only holds for this rotary with this object.',
	'setup.rotary': 'Rotary',
	'job.rotary.chuck': 'The rotary is on: a chuck of {diameter} mm, Y scaled by {factor}.',
	'job.rotary.roller': 'The rotary is on: {circumference} mm around, Y scaled by {factor}.',
	'job.rotary.frame': 'Show outline moves the head sideways and turns the object.',
	'job.home.rotary.title': 'Home with the rotary in place?',
	'job.home.rotary.body':
		'The head moves across the bed and can hit the rotary. Go on only if its way is free.',
	'job.home.rotary.confirm': 'Home, bed is clear',
	'job.home.rotary.cancel': 'Do not home',
	// ── Series: one design, burned once per row of a list ─────────────────────────
	//
	// The interface never says "wordlist": that is the engine's word for it, not a
	// reader's. Here it is a list, and what it makes is burns. The window's own title
	// stays the fixed key 'series.title' so that a page can name it; the file it is
	// reading is a line inside the body.
	'series.burns.aria': 'The burns of this list',
	'series.search': 'Search in the names',
	'series.searchAria': 'Search what is engraved',
	'series.summary': '{rows} in this list, {burns} in total.',
	'series.step': 'This design uses {n} rows for each burn.',
	'series.from.file': 'These rows come from {file}.',
	'series.from.numbers': 'These are the numbers {first} to {last}.',
	// What one burn puts on the material. Several values in one line go through
	// i18n.list(), because in Dutch the comma is the decimal mark.
	'series.onBed': 'On the bed',
	'series.onBed.title': 'This one is on the bed and burns next',
	'series.done': 'Burned',
	'series.done.title': 'This one is done and will be skipped',
	'series.burn.blank': 'This one is empty; nothing burns.',
	'series.burn.short': {
		one: 'One place on this sheet stays empty, because the list has ended.',
		other: '{n} places on this sheet stay empty, because the list has ended.'
	},
	'series.rowMenu': 'More for this burn',
	'series.menu.show': 'Show this one on the bed',
	'series.menu.again': 'Burn this one again',
	'series.menu.again.needsRun': 'Start the series first',
	'series.nothingReads': 'No text on the bed uses this list. Put a column in a text, for example {example}.',
	'series.putColumn': 'First put a column in a text, for example {example}.',
	'series.nothingFound': 'No burn has {query}.',
	'series.clearSearch': 'Show all',
	// Where the rows come from. Two doors and one list: numbers are not a second kind
	// of series, only another way of filling the rows in.
	'series.source': 'Get the rows from',
	'series.source.file': 'A file',
	'series.source.numbers': 'Numbers',
	'series.pick': 'Choose a file',
	'series.pick.again': 'Choose another file',
	'series.pick.hint':
		'A CSV file from your spreadsheet, with a column for each thing that changes.',
	'series.chosen': 'Reading {file}…',
	'series.read': 'File: {file}',
	'series.numbers.first': 'First number',
	'series.numbers.last': 'Last number',
	'series.numbers.step': 'Step',
	'series.numbers.padding': 'Digits',
	'series.numbers.column': 'Column name',
	'series.numbers.hint': 'With 3 digits, 1 becomes 001. Put {example} in a text to use the number.',
	'series.unfinished': 'Fill in the numbers to see the rows below.',
	// What this app decided about somebody's file. A decision taken silently is one
	// they cannot overrule, so each one is on screen and the header is a control.
	'series.firstRows': 'The first rows of the list',
	'series.header': 'The first row',
	'series.header.names': 'Column names',
	'series.header.data': 'Data',
	'series.header.guess.names':
		'OpenKerf read the first row as column names. Change this if it is data.',
	'series.header.guess.data':
		'OpenKerf read the first row as data. Change this if it holds the column names.',
	'series.delimiter': 'Separated by',
	'series.delimiter.comma': 'Commas',
	'series.delimiter.semicolon': 'Semicolons',
	'series.delimiter.tab': 'Tabs',
	'series.delimiter.bar': 'Vertical bars',
	'series.encoding': 'Character set',
	'series.moreRows': {
		one: 'and one more row',
		other: 'and {n} more rows'
	},
	'series.columns': 'Columns in this list',
	'series.column': 'Column',
	'series.column.placeholder': 'In a text',
	'series.column.blanks': 'Empty',
	'series.column.used': 'In use',
	'series.column.used.title': 'A text on the bed uses this column',
	'series.column.reserved.short': 'Name not allowed',
	'series.column.reserved': 'OpenKerf cannot use this name. Rename the column and import again.',
	// A text asking for a column the list has not got. It burns nothing and cannot be
	// clicked either, so it is listed here rather than marked on the bed.
	'series.ghosts': 'Texts that use a column this list does not have',
	'series.ghosts.why':
		'These texts do not burn and you cannot click them on the bed. Add the column or remove them.',
	'series.ghost.missing': 'Missing: {columns}.',
	'series.ghost.delete': 'Remove text',
	'series.skipBlank': 'Skip rows with an empty cell',
	'series.skipBlank.cannot': 'Not possible here: one burn uses {n} rows that follow each other',
	// Filling the plate: one piece per row, as many as the material holds. The numbers
	// are the reader's, so they go through Intl; the sizes are millimetres and go
	// through i18n.mm for the same reason.
	'series.plate': 'On one sheet',
	'series.plate.sheet': '{name} measures {size} mm',
	'series.plate.materialThick': '{thickness} mm {name}',
	'series.plate.width': 'Sheet width',
	'series.plate.height': 'Sheet height',
	'series.plate.material.change': 'Change material',
	'series.plate.size': '{w} × {h}',
	'series.plate.fits': {
		one: '{places} piece of {piece} mm fits.',
		other: '{places} pieces of {piece} mm fit: {across} side by side and {down} below each other.'
	},
	'series.plate.more': {
		one: 'The list needs {burns} of these sheets; the last one holds {last} piece.',
		other: 'The list needs {burns} of these sheets; the last one holds {last} pieces.'
	},
	'series.plate.done': {
		one: 'This sheet has {pieces} piece, one for each row.',
		other: 'This sheet has {pieces} pieces, one for each row.'
	},
	'series.plate.gap': 'Space between the pieces',
	'series.plate.margin': 'Space at the edge',
	'series.plate.fill': 'Place {n} pieces',
	'series.plate.fillPlain': 'Place the pieces',
	'series.plate.already': 'The pieces are already on this sheet',
	'series.startAt': 'Start at row',
	'series.startAt.hint': 'The first burn uses this row; the rest follow in order.',
	'series.attach': 'Use list',
	'series.attach.instead': 'Use this list instead',
	'series.detach': 'Remove list',
	'series.running': 'Stop the series on the Burn tab before you change the list',
	// The two verbs outside the window. "Insert a column" opens the submenu of columns;
	// with one column the row is the action itself and names it, because one option is
	// not a choice.
	'series.insert': 'Insert column',
	'series.insert.named': 'Insert {column}',
	'series.show': 'Set up series',
	'series.show.title': 'Give every copy its own text from a list',
	// The read-back line under the text in the panel. The quotation marks are there so
	// that a column with nothing in it reads as nothing rather than as a missing word.
	'series.panelValue': 'On the bed now: “{text}”.',
	// The run itself, read standing at the machine with a plate in your hand. The
	// wordings deliberately differ from the tile run's: the two runs rhyme, and one
	// sentence shared between them would be one of the two saying something it does
	// not quite mean — "Stop the run" says nothing about which run.
	// Before the first plate. The panel orders itself by the phase of the process, so
	// "nothing has been burned yet" is a state of its own and not an empty version of
	// the running one.
	'series.ready.aria': 'The series that is ready',
	'series.ready': '{burns} burns are ready. Nothing has been burned yet.',
	'series.ready.first': 'The first one engraves {what}.',
	'series.begin': 'Start series',
	'series.begin.title': 'Nothing burns yet. You start every burn yourself.',
	'series.run.aria': 'The series that is running',
	'series.current': 'Burn {n} of {total}',
	'series.engraves': 'This one engraves {what}.',
	'series.progress': '{done} of {total} burns done.',
	'series.progressAria': 'Progress of this series',
	'series.burnThis': 'Burn this one',
	'series.next': 'Burned, next one',
	'series.next.title': 'Nothing burns. The next one appears on the bed.',
	'series.stop': 'Stop series',
	'series.stop.title': 'The list stays; OpenKerf forgets what has been burned',
	'series.sent': 'Burn {n} has been sent to the machine.',
	'series.finished': 'Everything in this list has been burned. The series is done.',
	// A run goes stale in two ways and the server tells them apart, because the
	// punishment differs: shapes that have moved mean the plates already made belong
	// to another drawing, while a changed number of places on a sheet means the rows
	// fall into different burns than the ones ticked off.
	'series.stale.geometry': 'The drawing has changed since this series started',
	'series.stale.places': 'The number of pieces on a sheet changed since this series started',
	'series.stale.how':
		'Stop the series and start again to use the drawing as it is now. What is burned stays burned.',

	// ── Refusals the API can name ─────────────────────────────────────────────────
	//
	// The engine layer sends a code in `X-OpenKerf-Error` beside its English
	// sentence, so a refusal that is part of a normal flow can be read in the
	// reader's own language. What the sentence needs besides the code — a count of
	// ours, a column name, a row number — rides in `X-OpenKerf-Error-Values` and
	// arrives here as a placeholder of the same name, so the translated sentence
	// keeps every number and every name the English one had. A refusal that bakes a
	// number into its sentence and sends no values has no entry here: half a sentence
	// with the number missing is worse than the English one with it.
	// The stencil's refusals. Four of the six carry numbers, and those numbers are ours —
	// the width somebody typed and a constant of this app — so they travel in
	// `X-OpenKerf-Error-Values` and the sentence can be said in the reader's language. A
	// refusal whose numbers are *measured* on the shape keeps its English sentence, which is
	// why `tooMuchBridge` names its own contour length rather than a rule.
	'api.stencil.needsBridge': 'A stencil needs at least one bridge per island, or the island falls out.',
	'api.stencil.bridgeTooThin': 'A bridge of {mm} mm burns away with the cut, and the island falls out. Use at least {min} mm.',
	'api.stencil.nothingToDo': 'No stencil can be made of these shapes. Choose a closed shape, or text in an outline font.',
	'api.stencil.singleStroke': {
		one: '1 of these outlines is an open line, so nothing can fall out of it. Choose closed shapes, or text in an outline font.',
		other: '{n} of these outlines are open lines, so nothing can fall out of them. Choose closed shapes, or text in an outline font.'
	},
	'api.stencil.noIslands': 'Nothing falls out of this shape, so it needs no bridges.',
	'api.stencil.tooMuchBridge': {
		one: 'One bridge of {width} mm takes {taken} mm of an outline of {length} mm. At most half may be bridge, so use fewer or narrower bridges.',
		other: '{n} bridges of {width} mm take {taken} mm of an outline of {length} mm. At most half may be bridge, so use fewer or narrower bridges.'
	},
	'api.bridges.notSupported': 'Bridges only fit on a rectangle, an ellipse, a polyline or a path. Select one of those.',
	'api.bridges.needsCount': 'Choose at least one bridge, or remove the bridges.',
	'api.bridges.needsLength': 'A bridge needs a length greater than zero.',
	// The one refusal here whose sentence carries a number: it is a constant of ours, not
	// a measurement, so it travels beside the code in `X-OpenKerf-Error-Values` and
	// `MAX_COUNT` in `bridges.py` stays the only place it is written down.
	'api.bridges.tooMany': 'That is too many bridges for one outline. Use at most {max}.',
	'api.bridges.percentRange': 'The place of a bridge is between 0 and 100 percent of the outline.',
	'api.bridges.tooMuch': {
		one: 'An outline of {length} mm is too short for 1 bridge of {size} mm: at most half may be bridge. Use fewer or shorter bridges.',
		other: 'An outline of {length} mm is too short for {n} bridges of {size} mm: at most half may be bridge. Use fewer or shorter bridges.'
	},
	'api.bridges.tooMuchOfSome': 'These bridges fit on {fine} of {total} shapes. The outline at X {x}, Y {y} is too short ({length} mm). Use fewer or shorter bridges.',
	'api.corners.none': 'No corner can be changed: there are no straight sides, or the size is too big for them. Choose a smaller size.',
	'api.corners.needsSize': 'A corner needs a size greater than zero.',
	'api.draw.backwardsPlaceholder': 'A column in a text cannot count back. Use the current row or a later one.',
	'api.draw.badAlign': 'Text aligns to the left, the middle or the right.',
	'api.draw.badFontName': 'A font name cannot hold a quotation mark. Choose the font from the list.',
	'api.draw.booleanEmpty': 'Combining left nothing over, so nothing was changed. Do the shapes overlap?',
	'api.draw.bracesInText': 'Curly brackets can only stand around a column name, once each. They cannot be burned as text.',
	'api.draw.emptyText': 'There is no text yet. Type something first.',
	'api.draw.noFonts': 'OpenKerf cannot draw text on this computer: the support for fonts is missing.',
	'api.draw.noLayer': 'OpenKerf could not make a layer. Try again.',
	'api.draw.noOffset': 'No outline is left at this distance. Try a smaller one.',
	'api.draw.notALine': 'This shape is not a line.',
	'api.draw.notInGroup': 'These shapes are not in a group.',
	'api.draw.notText': 'This shape is not a text you can edit.',
	'api.draw.quotesInText': 'Straight quotation marks (") cannot be used in a text. Use curly ones (“ ”) instead.',
	'api.draw.needsTwoPoints': 'A path needs at least two points.',
	'api.draw.radiusTooBig': 'A corner radius of {size} mm does not fit in a rectangle of {width} × {height} mm. Use at most {max} mm.',
	'api.draw.needsTwo': 'Select at least two shapes for this.',
	'api.draw.needsTwoToCombine': 'Select at least two shapes to combine.',
	'api.draw.offsetZero': 'An offset of zero changes nothing. Fill in a distance.',
	'api.edit.mixedAngle': 'These shapes have no single angle to turn from. Use the steps of 1° or 90°.',
	'api.edit.needsElement': 'Select at least one shape first.',
	'api.edit.staleElement': 'That shape is no longer there. Select the shapes again.',
	'api.edit.clipboardEmpty': 'There is nothing to paste. Copy or cut a shape first.',
	'api.edit.anglesDiffer': 'These shapes stand at different angles. Turn them with the steps, or make their angles equal first.',
	'api.edit.locked': {
		one: '1 shape in the selection is locked, so nothing was changed. Unlock first, then try again.',
		other: '{n} of the {picked} selected shapes are locked, so nothing was changed. Unlock first, then try again.'
	},
	'api.gen.needsSelection': 'Select what has to be repeated first.',
	'api.gen.hingeEmpty': 'No slit fits inside this area. Make the area bigger or the slits shorter.',
	'api.gen.hingeNeedsSelection': 'Select the shape that has to be filled with slits first.',
	// The two refusals of "each copy takes the next name from the list". `gen.noList`
	// is also what the greyed checkbox says, so the reason before the press and the
	// answer after it are one sentence.
	'api.gen.noList': 'There is no list yet. Import one in the Series window first.',
	'api.gen.nothingToFollow': 'No text in these shapes uses a column, so the copies would all be the same. Put a column in a text first.',
	'api.gen.noBarcodeLib': 'This computer misses the software for barcodes (python-barcode). Install it, then start OpenKerf again.',
	'api.gen.noFont': 'There is no usable font on this computer. Add one in the font list.',
	'api.gen.noQrLib': 'This computer misses the software for QR codes (segno). Install it, then start OpenKerf again.',
	'api.gen.noShape': 'This font cannot draw this text. Choose another font or another text.',
	'api.gen.qrTooLong': 'This text is too long for a readable QR code. Make it shorter.',
	'api.gen.tooThick': 'The material is too thick for these outside sizes: the walls would touch. Make the box bigger.',
	'api.gen.fingerTooWide': 'The fingers are too wide: three of them have to fit on every edge. Make them narrower.',
	'api.gen.arcTooLong': 'This text runs over itself at this radius. Use a bigger radius or smaller letters.',
	'api.gen.gridTooSmall': 'One row of one column repeats nothing. Fill in more rows or columns.',
	'api.gen.badGap': 'With a gap below zero the shapes overlap. Use zero or more.',
	'api.gen.needsTwoCopies': 'A circle needs at least two copies.',
	'api.gen.needsThreeCorners': 'A polygon needs at least three corners.',
	'api.gen.innerRadius': 'The inner radius has to be smaller than the radius.',
	'api.gen.boxTooBig': 'This box needs {sheets} sheets of {width} × {height} mm. Let it spread over sheets, or choose smaller sizes.',
	'api.gen.fontFailed': 'This font cannot be drawn. Choose another one.',
	'api.gen.selectionNoSize': 'The selected shapes have no size. Select another shape.',
	'api.gen.slitTooLong': 'A slit of {slit} mm cuts an area of {width} mm wide in two. Make the slit shorter.',
	'api.gen.hingeTooLow': 'Two rows of slits do not fit in {height} mm with {row} mm between the rows. Make the area taller or the rows closer.',
	'api.gen.tooManySlits': 'This would be about {slits} slits, and {max} is the most. Use a bigger gap, longer slits or fewer rows.',
	'api.gen.emptyBarcode': 'Fill in what the barcode has to say.',
	'api.gen.badBarcode': '“{text}” does not fit this kind of barcode. Check the characters and the length.',
	'api.gen.emptyQr': 'Fill in what the QR code has to say.',
	'api.gen.kerfRange': 'The kerf has to be between 0 and 2 mm.',
	'api.gen.fingerTooNarrow': 'A finger narrower than the thickness of the material snaps off. Make it at least {min} mm.',
	'api.gen.panelTooWide': 'The widest panel is {panel} mm, and the sheet is {width} mm wide. Choose smaller outside sizes.',
	'api.gen.countNotWhole': '“{field}” has to be a whole number.',
	'api.gen.countRange': '“{field}” has to be between 1 and 500.',
	'api.gen.nothingDrawn': 'These values give no shape. Try others.',
	'api.layer.gridCell': 'This layer is one square of a test grid, so its kind is part of the test and stays as it is.',
	'api.layer.takesOnly': 'This layer cannot hold these shapes, so nothing was changed. Dots takes only points; Cut and Line engrave take no images. Choose another layer.',
	'api.layer.intervalRange': 'A layer cannot burn a line spacing of {interval} mm. Change it in this setting to a value between 0.013 and 2.5 mm.',
	'api.layer.noAirAssist': 'OpenKerf cannot switch the air assist of this machine. Choose in the machine settings first how it is switched.',
	'api.layer.noZAxis': 'OpenKerf cannot move a Z axis on this machine. Switch on the Z axis in the machine settings, or leave this field empty.',
	'api.layer.mergeSelf': 'A layer cannot be merged with itself. Choose another layer.',
	'api.layer.mergeGridCell': 'This layer is one square of a test grid. Its shapes and values are the test, so it cannot be merged.',
	'api.layer.mergeWontHold': {
		one: 'One shape does not go into “{label}”: that layer takes only points. Choose another layer.',
		other: '{n} shapes do not go into “{label}”: that layer takes only points. Choose another layer.'
	},
	'api.layer.powerRange': 'Power must be above 0 and at most 100 percent.',
	'api.layer.moveOutside': 'The list of layers has changed since you started dragging. Try again.',
	'api.layer.typeWontHold': {
		one: '1 shape in this layer is not a point, and a Dots layer takes only points. Move everything else to another layer first.',
		other: '{n} shapes in this layer are not points, and a Dots layer takes only points. Move everything else to another layer first.'
	},
	'api.layer.gridCellValues': 'This layer is one square of a test grid, so its values are the test. You can only switch it on or off.',
	'api.layer.needsName': 'A layer needs a name.',
	'api.layer.zStepRange': 'That is too far for one pass. Fill in at most {max} mm, up or down.',
	'api.layer.dpiRange': 'The DPI has to be between 10 and 2000.',
	'api.layer.overscanRange': 'Overscan has to be between 0 and 50 mm.',
	'api.layer.noneToRemove': 'There are no layers to remove.',
	'api.layer.gone': 'This layer is no longer there. Choose another one.',
	// The refusals around starting points. Only the ones whose sentence carries no
	// number measured per call: "{machine} already has 3 settings of its own" keeps its
	// English, because the numbers do not travel in a header and a translated sentence
	// without them says less than the English one with them.
	'api.library.machine.wattRange': 'The tube power has to be between {min} and {max} watt.',
	'api.library.starter.needsKind': 'OpenKerf does not know what kind of laser {machine} is, and a CO2 setting does not suit a diode. Fill in the kind first.',
	'api.library.starter.needsWatt': 'OpenKerf does not know how powerful {machine} is, so it cannot choose settings. Fill in the tube power, or say that you are not sure.',
	'api.library.starter.noMachine': 'There is no active machine to fetch settings for. Choose a machine first.',
	'api.library.starter.dismissNoMachine': 'There is no active machine, so there is no offer to close.',
	'api.library.starter.alreadyHere': '{machine} already has the settings you picked.',
	'api.library.starter.nothingSuits': 'The shared catalogue has no settings for {machine} yet. Burn a test grid to find your own.',
	'api.library.starter.notEmpty': '{machine} already has settings of its own. Starting values are only for a machine without any.',
	// The refusals the material library's own verbs can produce. Every one of these is
	// the answer to a button a reader just pressed, so it has to be in the language the
	// button was in. `nameTaken` was once left English on the grounds that it carries a
	// name and the name is in the field one line above — but the name travels in
	// `values` now, so the sentence says it in either language and that reasoning went
	// with the code it described.
	'api.library.material.nameTaken': 'There is already a material called “{name}”. Merge the two, or choose another name.',
	'api.library.material.mergeSelf': 'A material cannot be merged with itself. Choose another one.',
	'api.library.material.needsName': 'A material needs a name.',
	'api.library.material.inUse': '“{name}” still has settings ({settings}), test grids ({grids}) and saved forms ({forms}). Move those first, or remove the material with everything in it.',
	'api.library.material.unknown': 'This material is no longer in the library. Choose another one.',
	'api.library.material.exists': 'There is already a material called “{name}”. Choose another name.',
	'api.library.grid.cutoutNeedsMaterial': 'Cutting the test grid loose needs a material, so OpenKerf can look up how to cut it. Choose a material first.',
	'api.library.grid.codeTooSmall': 'A code of {asked_mm} mm cannot be read back from a photo. Make it at least {min_mm} mm.',
	'api.library.grid.tooFewSteps': 'One step compares nothing. Use at least 2 rows and 2 columns.',
	'api.library.grid.stepsNotWhole': 'The number of rows and columns has to be a whole number.',
	'api.library.grid.passesNotWhole': 'The number of passes has to be a whole number, 1 or more.',
	'api.library.grid.toBelowFrom': 'The range from {from} to {to} runs backwards. Fill in the lowest value first.',
	'api.library.grid.powerRange': 'The power in a test grid cannot be higher than 100 percent.',
	'api.library.grid.intervalRange': 'With more than 5 mm between the lines nothing is engraved. Use a smaller line spacing.',
	'api.library.grid.needsFixed': 'Fill in one fixed value at “{field}”: it does not change over this test grid.',
	'api.library.grid.sameAxes': 'The rows and the columns change the same thing. Choose something else for one of the two.',
	'api.library.grid.intervalNeedsRaster': 'Line spacing only changes something when engraving areas. Choose another value for the rows or columns.',
	'api.library.grid.tooManyCells': '{rows} × {columns} squares are too many. Use at most {max}.',
	'api.library.grid.badGap': 'The gap between the squares cannot be below zero.',
	'api.library.grid.labelPowerRange': 'The power for the text of a test grid cannot be higher than 100 percent.',
	'api.library.grid.codeNoRoom': 'A code of {code_mm} mm does not fit beside {board_mm} mm of test grid. Use bigger or more squares, or a smaller code.',
	'api.library.grid.cutoutNeedsPreset': 'For {thickness_mm} mm of this material there is no cut setting, only for {known_mm} mm. Add one in the library, or switch off cutting loose.',
	'api.library.grid.offBed': 'The test grid is {width} × {height} mm and does not fit on the bed of {bed_width} × {bed_height} mm from this place. Move it or make it smaller.',
	'api.library.grid.codeNeedsRasteriser': 'This computer misses the software to burn a code (Pillow). Switch the code off, or install it.',
	'api.library.grid.cutoutNoSetting': 'There is no cut setting for cutting this test grid loose. Open the test grid again and choose the material.',
	'api.library.grid.cutoutTabsTooBig': 'This test grid is too small to cut loose with {tabs} bridges of {size} mm. Make it bigger, or switch off cutting loose.',
	'api.library.grid.noMaterial': 'This test grid belongs to no material. Link a material to it first.',
	'api.library.grid.pickSquares': 'No square has been picked. Pick at least one.',
	'api.library.grid.unknown': 'This test grid is no longer in the library. Choose another one.',
	'api.library.grid.cornerOutside': 'A corner lies outside the photo. Drag it onto the photo.',
	'api.library.grid.cutoutNoPreset': 'There is no cut setting for this material. Add one in the library, or switch off cutting loose.',
	'api.library.machine.mergeSelf': 'A machine cannot be merged with itself. Choose another one.',
	'api.library.machine.mergeActive': 'This is the machine you are working on, so it stays. Merge the other one into this one instead.',
	'api.library.machine.mergeTwoReal': 'Both of these machines exist, so merging would mix up their measurements. Merge only with a machine that is gone.',
	'api.library.machine.removeActive': 'This is the machine you are working on, so it stays. Make another machine active first.',
	'api.library.machine.needsName': 'A machine needs a name.',
	'api.library.machine.noneActive': 'There is no active machine for this in the library. Choose a machine first.',
	'api.library.machine.unknown': 'This machine is no longer in the library. Open the library again.',
	'api.library.machine.inUse': '“{name}” still has material settings ({settings}) and test grids ({grids}). Move or remove those first.',
	'api.library.preset.kerfRange': 'The shared catalogue takes a kerf between 0 and {max} mm, and this one is {kerf} mm.',
	'api.library.preset.powerRange': 'The power of a setting cannot be higher than {max} percent.',
	'api.library.preset.needsMaterial': 'A setting belongs to a material. Choose a material first.',
	'api.library.preset.unknown': 'This setting is no longer in the library. Choose another one.',
	'api.library.preset.unknownMaterial': 'The material of this setting is no longer in the library. Choose another one.',
	'api.library.adopt.noMachine': 'There is no active machine to put these settings with. Choose a machine first.',
	'api.library.photo.noDecoder': 'This computer misses the software to read a code from a photo (opencv-python-headless). Choose the test grid from the list.',
	'api.library.photo.noCode': 'There is no code in this photo. Choose the test grid from the list, or take the photo straight from above.',
	'api.library.photo.unknownBoard': 'The code in this photo says {found}, and this library has no test grid of that name. Choose the test grid from the list.',
	'api.library.photo.manyBoards': 'This photo holds the codes of {n} test grids ({found}). Take a photo of one test grid at a time.',
	'api.library.photo.codeMismatch': 'The code in this photo says {found}, and you picked {picked}. Choose {found} and add the photo there.',
	'api.library.photo.empty': 'This photo is empty. Choose another one.',
	'api.library.photo.unknownFormat': 'This photo has a format OpenKerf does not know. Use a JPG, PNG or WebP.',
	'api.library.recipe.unknown': 'This saved test grid form is no longer there. Choose another one.',
	'api.library.recipe.needsName': 'Give this test grid form a name first.',
	'api.library.recipe.nameTooLong': 'This name is too long. Use at most {max} characters.',
	'api.library.value.required': '“{field}” is still empty. Fill it in.',
	'api.library.value.notANumber': '“{field}” is not a number yet. Fill in a number.',
	'api.library.value.notPositive': '“{field}” is zero or less. Fill in a number above zero.',
	'api.library.import.unknownBatch': 'This import is no longer in the library, so there is nothing to take back.',
	'api.library.bundle.missingFile': 'This library file is no longer there. Choose it again.',
	'api.library.bundle.notALibrary': 'This is not a library of OpenKerf. Choose a file that ends in {suffix}.',
	'api.library.bundle.wrongFormat': 'This file did not come from the library of OpenKerf. Choose another one.',
	'api.library.bundle.tooNew': 'This library comes from a newer version of OpenKerf. Update OpenKerf first.',
	'api.library.bundle.noIndex': 'There is no library in this file. Choose another one.',
	'api.library.bundle.damaged': 'The library in this file is damaged. Export it again on the other computer.',
	'api.presetariat.share.noWatt': 'The tube power of the machine is not known, so nobody can tell whether this setting suits their laser. Fill it in first.',
	'api.presetariat.share.noKind': 'The kind of laser of this machine is not known, and a CO2 setting does not suit a diode. Fill in the kind first.',
	'api.presetariat.share.badHandle': 'A GitHub name has only letters, digits and single hyphens, with none at the start or end. Check yours.',
	'api.presetariat.share.materialNameTooShort': 'The material name “{material}” is too short for the shared catalogue. Give the material a name of at least two characters.',
	'api.presetariat.share.outOfRange': 'The shared catalogue takes “{field}” from {low} to {high}, and this setting has {value}. Change the setting first.',
	'api.presetariat.share.needsCharring': 'Without the outcome nobody can judge this setting. Choose how the edge came out.',
	'api.presetariat.share.handleNotKept': 'Your GitHub name could not be saved on this computer, so you will have to fill it in again.',
	'api.presetariat.badShape': 'The shared catalogue cannot be read. Try again later.',
	'api.presetariat.tooNew': 'The shared catalogue is made for a newer version of OpenKerf. Update OpenKerf first.',
	'api.presetariat.unreachable': 'The shared catalogue could not be fetched, and there is no earlier copy on this computer. Check the internet connection.',
	'api.presetariat.pickOne': 'No setting has been ticked. Tick at least one.',
	'api.presetariat.noSuchMachine': 'The machine of this setting is no longer in the library. Choose another machine.',
	'api.nest.needsTwo': 'Select at least two shapes to nest.',
	'api.nest.badMargin': 'With a margin below zero the shapes overlap. Use zero or more.',
	'api.nodes.notEditable': 'The nodes of this shape cannot be edited.',
	'api.nodes.noSuchNode': 'That node is no longer there. Select the shape again.',
	'api.nodes.noSuchSegment': 'That part of the line is no longer there. Select the shape again.',
	'api.nodes.closedNeedsThree': 'A closed shape needs at least three nodes, so this one stays.',
	'api.nodes.openNeedsTwo': 'A line needs at least two nodes, so this one stays.',
	'api.nodes.noHandle': 'A straight piece has no handle. Make it a curve first.',
	'api.nodes.noSegments': 'There is no line in this shape to put a node on.',
	'api.nodes.noGeometry': 'OpenKerf cannot read the outline of this shape, so its nodes cannot be edited.',
	'api.project.noDesign': 'There is no design in this project.',
	'api.project.notOurs': 'This is not an OpenKerf project.',
	'api.rotary.needsDiameter': 'A chuck needs the diameter of the object. Measure it with calipers and fill it in.',
	'api.rotary.needsCircumference': 'Rollers need the circumference of the object. Mark a line, roll it round once, measure, and fill it in.',
	'api.rotary.needsSteps': 'The Y scale needs two numbers: the steps per mm of the flat bed and of the rotary. Fill in both.',
	'api.rotary.unknownKind': 'A rotary is either a chuck or a roller.',
	'api.rotary.unknownScaleSource': 'The Y scale comes from the two motors, from a number you fill in, or nowhere at all.',
	'api.rotary.needsMeasurement': 'Fill in both lengths: what was asked, and what you measured.',
	'api.rotary.noMachine': 'There is no active machine, so no rotary can be set up. Choose a machine first.',
	'api.rotary.homeWhileActive': 'The rotary is switched on, and homing drives the head into it. Take the rotary out first, or confirm that the way is clear.',
	'api.rotary.scaleRange': 'A Y scale of {scale} is not possible. Check the numbers; the scale has to be between {min} and {max}.',
	'api.rotary.badMeasurement': '{commanded} mm asked and {measured} mm measured differ too much. Check whether you measured the right line, and whether the rotary is set in the controller too.',
	// A series, in the order the reader meets them: reading a file, counting a range,
	// attaching a list, and the run itself.
	//
	// One of its codes is deliberately absent: the two stale refusals have their code
	// built in an expression, so the test that keeps these honest cannot find it — and
	// the run block says both sentences itself (`series.stale.*`) with the button
	// already off, so that refusal is unreachable from the interface.
	// Filling a plate with one piece per row. The two with numbers in them carry the
	// numbers the layer measured, through the values header.
	'api.plate.alreadyFilled': 'This sheet has already been filled. Undo that first, or start again from one piece.',
	'api.plate.badGap': 'With a gap below zero the pieces overlap. Use zero or more.',
	'api.plate.badMargin': 'With a margin below zero the work falls off the sheet. Use zero or more.',
	'api.plate.fixedRow': 'This piece uses one fixed row, so all copies would be the same. Take the row number out of the column in the text.',
	'api.plate.noList': 'There is no list, so all copies would be the same. Import a list in the Series window, or use Repeat for plain copies.',
	'api.plate.noSize': 'These shapes have no size, so nothing can be laid out. Check whether a text uses a column that is not in the list.',
	'api.plate.nothing': 'There is nothing on the sheet to lay out. Draw one piece first.',
	'api.plate.nothingReads': 'Nothing in this piece uses the list, so the copies would all be the same. Put a column in a text first.',
	'api.plate.onlyOne': 'Only one of these fits on the sheet, so there is nothing to lay out. The series burns them sheet by sheet.',
	'api.plate.tooBig': 'This piece is {piece_w} × {piece_h} mm, and the sheet has {room_w} × {room_h} mm inside its margin. Use a smaller piece, a smaller margin or a bigger sheet.',
	'api.plate.tooMany': '{places} pieces are too many for one sheet. Use a bigger gap or a smaller sheet, for at most {max}.',
	'api.series.badColumnName': 'A column name cannot hold a curly bracket. Rename the column in your file and import it again.',
	'api.series.needsColumnName': 'A numbered list needs a name for its column. Fill one in.',
	'api.series.unreadable': 'This file is not a list OpenKerf can read. Save it in your spreadsheet as CSV UTF-8 and try again.',
	'api.series.emptyFile': 'This file is empty. Save your list from the spreadsheet again and choose it once more.',
	'api.series.headerOnly': 'This file has column names but no rows below them. Add rows and import it again.',
	'api.series.reservedColumn': 'A column cannot be called date, time or version, or start with op_. Rename it in your file and import it again.',
	'api.series.braceInCell': 'Row {row} has a curly bracket in the column “{column}”, and that cannot be burned. Take it out of the file and import it again.',
	'api.series.tooManyRows': 'This list has {rows} rows, and a series takes at most {max}. Split the list.',
	'api.series.noFileChosen': 'No file has been chosen. Choose a file, or fill in the numbers to count from.',
	'api.series.uploadGone': 'That list is no longer there. Choose the file again.',
	'api.series.fileTooBig': 'This file is bigger than {max_mb} MB, too big for a list of names. Check that it is the right file.',
	// The four ends of a counted range. One code each, because the sentence names which
	// end it is about and an English word wedged into a Dutch sentence would be the only
	// English left in it. The `which` the layer sends travels for a client without a
	// catalogue; here the code has already said it.
	'api.series.notAWholeNumber.first': 'The first number has to be a whole number.',
	'api.series.notAWholeNumber.last': 'The last number has to be a whole number.',
	'api.series.notAWholeNumber.step': 'The step has to be a whole number.',
	'api.series.notAWholeNumber.padding': 'The number of digits has to be a whole number.',
	'api.series.numberStepZero': 'With a step of zero the counting never ends. Use 1, or another step.',
	'api.series.badPadding': 'A number of {padding} digits is not possible. Use 0 for no zeros in front, or at most {max}.',
	'api.series.emptyRange': 'Counting from {first} to {last} in steps of {step} gives no rows. Turn the step around, or swap the first and last number.',
	'api.series.noRows': 'This list has no rows, so there is nothing to burn. Import another list.',
	'api.series.everyRowBlank': 'The column “{column}” is empty in every row, so there is nothing to burn. Fill the column in and import the list again.',
	'api.series.unknownColumn': 'There is no column “{column}” in the list, so this text would burn nothing. Change the text, or import a list that has the column.',
	'api.series.noList': 'A text uses a column, but there is no list. Import a list in the Series window, or change the text.',
	'api.series.nothingAttached': 'There is no list, so there is no row to burn. Import a list in the Series window first.',
	'api.series.bundleUnreadable': 'The list in this project cannot be read, so the project was opened without it. Import the list again.',
	'api.series.badRow': 'Rows are counted from 1. Fill in a whole number.',
	'api.series.startPastEnd': 'This list has {rows} rows, so it cannot start at row {row}. Choose an earlier row.',
	'api.series.blankRow': 'Row {row} is empty and empty rows are skipped, so nothing burns here. Choose another row, or do not skip empty rows.',
	'api.series.nothingVariable': 'No text on the bed uses the list, so every burn would be the same. Put a column in a text first.',
	'api.series.noBurns': 'Every row misses a value and empty rows are skipped, so nothing burns. Fill in the list, or do not skip empty rows.',
	'api.series.alreadyStarted': 'A series is already going. Starting again would lose which sheets have been burned, so stop it first.',
	'api.series.runGoing': 'A series is going. Press “Burn this one”, or stop the series.',
	'api.series.runGoingTiles': 'A series is going, and tiles cannot run at the same time. Finish or stop the series first.',
	'api.series.otherRunGoing': 'A tile run is going, and a series cannot run at the same time. Finish or stop the tile run first.',
	'api.series.runGoingProject': 'A series is going, and it belongs to the design you have open. Stop the series before you open another design.',
	'api.series.listLocked': 'A series is going, so the list stays as it is. Stop the series before you change the list.',
	'api.series.noRun': 'There is no series going. Start one first.',
	'api.series.alreadyBurned': 'This one is already burned. Burning again goes over the same work: only do that when the last attempt failed. Confirm to go on.',
	'api.series.noSuchBurn': 'There is no burn for row {row} in this series. Choose another row.',
	'api.series.noRunner': 'This series has no way to reach the machine.',
	'api.series.stalePlaces': 'The number of places on the sheet has changed, so the next burn no longer fits the list. Stop the series and start it again.',
	'api.series.staleGeometry': 'The design has changed, so the next burn would not match the ones before. Stop the series and start it again.',
	'api.sheet.needsName': 'A sheet needs a name.',
	'api.sheet.needsOne': 'The last sheet stays: a project has at least one.',
	'api.sheet.nothingSelected': 'Select first what has to go to the other sheet.',
	'api.sheet.sameSheet': 'These shapes are already on this sheet. Choose another sheet.',
	'api.sheet.tooThick': 'A sheet cannot be thicker than 500 mm.',
	// Sending the job to the machine's own memory (`ruida_upload.py`). Every refusal on
	// that route is one a reader can act on standing at the machine, so all of them are
	// here — including the one it shares with starting a job.
	'api.job.nothingToBurn': 'There is nothing to burn. Draw or load something, and put it in a layer that burns: a layer that is switched off is skipped.',
	'api.upload.needsName': 'Give the file a name of up to eight letters or digits. That name appears on the panel of the machine.',
	// The other direction of `upload.whileBurning`: a move, a burn, a pause or a resume
	// while a file is going out. One sentence for all of them — which button was pressed
	// is already in front of the reader, and the remedy is the same everywhere.
	'api.machine.movingWhileBurning': 'A job is running, and moving the head now would ruin it. Stop the job first.',
	'api.machine.motorsWhileBurning': 'A job is running, and releasing the motors now would ruin it. Stop the job first.',
	'api.machine.sendingAFile': 'A file is on its way to the machine, and this would end up in the middle of it. Wait until the file is there.',
	// Burning on a Ruida (phase 5): `CommandRunner.start_job` hands the RD file to our own
	// line. A job still on it is refused before the build; `{detail}` in the second is
	// the line's own sentence, in English, as with `ruidaConnectFailed` below.
	'api.job.alreadyOnTheMachine': 'A job is already on this machine, so nothing was sent. Wait until it is done, or stop it.',
	'api.job.notStarted': 'The machine did not take the job, and nothing was burned. Check the connection, then start again.',
	'api.job.commandTooLong': 'One command in this job is too long for this machine, so nothing was sent. Starting again does not help.',
	'api.job.noQueue': 'This machine has no queue: it holds one job at a time. Press Stop to end that job.',
	'api.job.whileReading': 'The controller is being read, so the job was not started. Try again when that is done.',
	'api.job.whileMoving': 'The head is moving, so the job was not started. Try again when it stands still.',
	// A phase 4 verb (move, home, frame, focus, lock, pause, resume) that the line to the
	// machine did not carry (`link.on_the_line`): a lost or refusing line, or no
	// acknowledgement in time. Stop has its own sentence, because "try again" is the
	// wrong advice for a stop.
	'api.machine.notConnected': 'There is no connection to the machine, so nothing was sent. Connect first, then try again.',
	'api.machine.unconfirmed': 'The machine did not confirm this in time, so it may or may not have arrived. Look at the machine before you try again.',
	'api.machine.stopUnconfirmed': 'The machine did not confirm the stop. Press the stop button on the machine itself.',
	// `{detail}` is the line's own sentence — which address stayed silent, or why it was
	// refused — and comes in English: it is measured per attempt, not a constant of ours.
	'api.machine.ruidaConnectFailed': 'The Ruida at {address} does not answer. Is the machine on, and is the address in the machine settings right?',
	'api.machine.ruidaSilent': 'The connection to the Ruida failed. Is the machine on, and is the address in the machine settings right?',
	'api.machine.ruidaStillOpen': 'Disconnecting from the Ruida failed: the connection is still open. Look at the machine before you try again.',
	'api.machine.connectsItself': 'This machine has no separate connection to open or close: that happens by itself when work goes to it.',
	'api.machine.connectFailed': 'The connection to the machine did not change as asked. Is the machine on, and is the address in the machine settings right?',
	'api.machine.cannotDoThis': 'This machine cannot do this from OpenKerf. Use the buttons on the machine itself.',
	'api.machine.nothingToOutline': 'There is nothing on the bed to show the outline of. Draw or load something first.',
	'api.machine.outlineOffBed': 'The outline is {width} × {height} mm and falls outside the bed of {bed_width} × {bed_height} mm. The head was not moved. Move the work first.',
	'api.machine.moveNothing': 'A distance of zero moves nothing. Choose a distance.',
	'api.machine.focusTooFar': 'More than 100 mm at once is too far for the focus. Use smaller steps.',
	'api.machine.noneActive': 'There is no active machine. Choose one in the machine settings.',
	'api.machine.positionNeedsName': 'A saved position needs a name.',
	'api.machine.tooManyPositions': 'There are already {max} saved positions. Remove one first.',
	'api.machine.originOffBed': 'The point {x}, {y} mm lies outside the bed of {bed_width} × {bed_height} mm. Choose a zero point on the bed.',
	'api.machine.noPositionToSave': 'This machine does not report where its head is, so there is no position to save.',
	'api.machine.noPositionForOrigin': 'This machine does not report where its head is, so no zero point can be set here.',
	'api.machine.noAdjusting': 'The speed and power of this machine cannot be changed during a job. Stop the job, change the layer and start again.',
	'api.machine.adjustRange': '{factor}% is not possible during a job. Choose between {min}% and {max}%.',
	'api.machine.unknown': 'That machine is no longer there. Choose another one.',
	'api.machine.unknownKind': 'This kind of machine is not known in this version of OpenKerf. Choose another one from the list.',
	'api.machine.removeActive': 'This is the active machine, so it cannot be removed. Make another machine active first.',
	'api.machine.profileNoKind': 'OpenKerf does not know what kind this machine is, so its profile would not work anywhere else.',
	'api.machine.profileNotOurs': 'This is not a machine profile of OpenKerf. Choose a file that ends in {suffix}.',
	'api.machine.profileTooNew': 'This profile comes from a newer version of OpenKerf. Update OpenKerf first.',
	'api.machine.profileIncomplete': 'This profile does not say what kind of machine it is for. Export it again from the other computer.',
	'api.machine.profileGone': 'That file is no longer there. Choose it again.',
	'api.machine.badValue': '“{value}” does not fit this setting. Fill in a number.',
	'api.machine.profileUnreadable': 'This machine profile cannot be read. The file may be damaged; export it again.',
	'api.machine.ruidaAddress': '“{address}” is not an address of a Ruida. Fill in four numbers with dots in the machine settings, such as 192.168.1.100.',
	'api.machine.readingController': 'The controller is being read, so the head was not moved. Try again when that is done.',
	'api.machine.noPositionYet': 'The machine has not yet reported where its head is, so the head was not moved. Try again in a moment.',
	'api.machine.movementStopped': 'You pressed Stop, so the rest was not sent. The head still finishes its current move. Only the stop button on the machine ends that.',
	'api.machine.noMotorLock': 'OpenKerf cannot lock or release the motors of a Ruida. Use the panel of the machine.',
	'api.upload.noMachine': 'There is no active machine to send the file to. Choose a machine first.',
	'api.upload.notConnected': 'There is no connection to the machine, so the file was not sent. Connect first.',
	'api.upload.notRuida': 'This machine cannot keep files in its memory. Only a Ruida can.',
	// "or waiting in the queue to start" because that is what the check counts: a job
	// that has been spooled and not yet picked up reports `is_running()` false, and it
	// is about to be written down the very line the file would use.
	'api.upload.whileBurning': 'There is a job on this machine, burning or waiting, so the file was not sent. Wait until it is done, or stop it.',
	'api.upload.busy': 'A file is already being sent to this machine, so this one was not sent. Wait until that is done, then try again.',
	'api.upload.lineInUse': 'The connection to this machine is in use, so the file was not sent. Try again in a moment.',
	'api.upload.emptyFile': 'The job is empty, so nothing was sent. Put something in a layer that burns first.',
	'api.upload.commandTooLong': 'One command in this job is {block} bytes, and the machine takes at most {limit}. It would burn incomplete, so nothing was sent.',
	// `{what}` is one of the four `upload.left.*` sentences below, chosen in `core.ts`
	// from the flag the refusal carries — never from the two numbers in front of it.
	'api.upload.stalled': 'The machine stopped taking the file after {sent} of {chunks} blocks. {what}',
	'api.upload.interrupted': 'The machine stopped answering after {sent} of {chunks} blocks. {what}',
	// What is left on the machine, which is the part you act on. The first two are both
	// "0 of 6 blocks" and they ask for opposite things.
	'upload.left.none': 'Nothing was sent, so there is nothing to clean up. Send it again.',
	'upload.left.named':
		'Only the name was sent, nothing of the job. If the panel shows an empty file, remove it there.',
	'upload.left.partial':
		'The file on the panel is incomplete. Remove it there before you burn anything.',
	'upload.left.whole':
		'The end of the file is not confirmed and may be missing. Check the panel; if unsure, send it again.',
	// Reading a Ruida controller (`controller.py`). Read-only: these are the refusals of a
	// read, word for word the API's sentences, which `i18n.test.ts` holds them to.
	'api.controller.noMachine': 'There is no active machine, so there is no controller to read. Choose a machine first.',
	'api.controller.notRuida': 'This machine is not a Ruida, and only the controller of a Ruida can be read.',
	'api.controller.notConnected': 'There is no connection to the machine, so its controller cannot be read. Connect first.',
	'api.controller.busyBurning': 'The machine is burning, so the controller was not read. Try again when the job is done or stopped.',
	'api.controller.busyUploading': 'A file is being sent to the machine, so the controller was not read. Try again when it is there.',
	'api.controller.busyMoving': 'The head is moving, so the controller was not read. Try again when it stands still.',
	'api.controller.busyReading': 'The controller is already being read. Wait until that is done.',
	'api.controller.interrupted': 'The connection failed while the controller was being read. Nothing on the machine was changed. Try again when the connection is steady.',
	// ── What the controller holds (`controller.ts`) ────────────────────────────────
	// Read-only, Ruida only. The window "On the machine" lists the stored files; the
	// machine-setup page shows the values. Nothing here starts, deletes or writes.
	'controller.files.title': 'Files on the machine',
	'controller.files.short': 'On the machine',
	'controller.files.explain': 'The files in the memory of your Ruida',
	'controller.files.summary': {
		one: 'The machine has 1 file.',
		other: 'The machine has {n} files.'
	},
	'controller.files.countMissing': 'The machine did not say how many files it has.',
	'controller.readAt': 'Read at {time}.',
	'controller.files.help': 'You start these files on the panel of the machine.',
	'controller.files.why.label': 'Why not start or remove them here?',
	'controller.files.why':
		'OpenKerf cannot check a stored file or estimate its time, so you start it at the machine. Removing is not possible yet: the command for it is not certain, and your files are at stake.',
	'controller.files.empty.title': 'There are no files on the machine',
	'controller.files.empty.text': 'Use “Send to the machine” on the Burn tab to put one there.',
	'controller.files.column.number': 'No.',
	'controller.files.column.runTime': 'Duration',
	'controller.files.truncated': 'The machine has {count} files. You see the first {cap}.',
	'controller.files.runTime.unit':
		'This number is probably in milliseconds, but that has not been measured',
	'controller.reading': 'Reading from the machine…',
	'controller.readAgain': 'Read again',
	'controller.unreachable': 'OpenKerf did not respond, so nothing was read. Try again.',
	'controller.unitNotMeasured': 'Unit not measured',
	'controller.unitCandidates':
		'The number as stored, possibly in {units}. That has not been measured.',
	'controller.notVerified': 'Not confirmed',
	'controller.notVerified.why': 'Not yet checked on a machine that this is the right value',
	'controller.missing.unanswered': 'No answer',
	'controller.missing.skipped': 'Not asked',
	'controller.missing.deadline': 'Too late',
	'controller.missing.unreadable': 'Not readable',
	'controller.missing.unanswered.why': 'The machine received the question but did not answer.',
	'controller.missing.skipped.why': 'Not asked, because the machine no longer answered.',
	'controller.missing.deadline.why': 'Not asked, because reading took too long.',
	'controller.missing.unreadable.why': 'The machine answered, but OpenKerf cannot read the answer.',
	'controller.warning.secondClient':
		'Another program seems to use this laser: {unanswered} of {asked} questions got no answer. Close it and read again.',
	'reason.controller.notRuida': 'This only works with a Ruida controller',
	'reason.controller.notConnected': 'Connect to the laser first',
	'controller.settings.title': 'Settings in the controller',
	'controller.settings.help': 'These values are stored in the machine. OpenKerf only reads them.',
	'controller.settings.read': 'Read settings',
	'controller.settings.why':
		'OpenKerf reads only when you press the button, and not during a job, an upload or a move. Nothing on the machine moves or changes.',
	'controller.settings.markers':
		'“Unit not measured”: the unit has not been checked yet. “Not confirmed”: nobody has checked that the value is right.',
	'controller.settings.backup': 'Make a backup',
	'controller.settings.backup.help':
		'Reads everything again and saves it as a file on this computer',
	'controller.settings.backup.done': 'The backup is saved as {name}.',
	'controller.identity.title': 'Controller',
	'controller.identity.model': 'Model',
	'controller.identity.unknownModel': 'OpenKerf does not know this model',
	'controller.group.workArea': 'Work area',
	'controller.group.axisX': 'X axis',
	'controller.group.axisY': 'Y axis',
	'controller.group.axisZ': 'Z axis',
	'controller.group.axisU': 'U axis',
	'controller.group.laser1': 'Laser 1',
	'controller.group.laser2': 'Laser 2',
	'controller.group.motion': 'Moving without the laser',
	'controller.group.user': 'Panel and user settings',
	'controller.group.rotary': 'Rotary on the controller',
	'controller.group.counters': 'Counters',
	'controller.param.cardId': 'Card ID',
	'controller.param.firmware': 'Mainboard version',
	'controller.param.work.xRange': 'X range',
	'controller.param.work.yRange': 'Y range',
	'controller.param.work.zRange': 'Z range',
	'controller.param.work.uRange': 'U range',
	'controller.param.x.control': 'X control bits',
	'controller.param.x.stepLength': 'X step length',
	'controller.param.x.maxSpeed': 'X max speed',
	'controller.param.x.startSpeed': 'X start speed',
	'controller.param.x.maxAcceleration': 'X max acceleration',
	'controller.param.x.jogStartSpeed': 'X key start speed',
	'controller.param.x.jogAcceleration': 'X key acceleration',
	'controller.param.x.emergencyDeceleration': 'X emergency deceleration',
	'controller.param.x.homeOffset': 'X home offset',
	'controller.param.x.backlash': 'X backlash',
	'controller.param.y.control': 'Y control bits',
	'controller.param.y.stepLength': 'Y step length',
	'controller.param.y.maxSpeed': 'Y max speed',
	'controller.param.y.startSpeed': 'Y start speed',
	'controller.param.y.maxAcceleration': 'Y max acceleration',
	'controller.param.y.jogStartSpeed': 'Y key start speed',
	'controller.param.y.jogAcceleration': 'Y key acceleration',
	'controller.param.y.emergencyDeceleration': 'Y emergency deceleration',
	'controller.param.y.homeOffset': 'Y home offset',
	'controller.param.y.backlash': 'Y backlash',
	'controller.param.z.control': 'Z control bits',
	'controller.param.z.stepLength': 'Z step length',
	'controller.param.z.maxSpeed': 'Z max speed',
	'controller.param.z.startSpeed': 'Z start speed',
	'controller.param.z.maxAcceleration': 'Z max acceleration',
	'controller.param.z.jogStartSpeed': 'Z key start speed',
	'controller.param.z.jogAcceleration': 'Z key acceleration',
	'controller.param.z.emergencyDeceleration': 'Z emergency deceleration',
	'controller.param.z.homeOffset': 'Z home offset',
	'controller.param.z.backlash': 'Z backlash',
	'controller.param.u.control': 'U control bits',
	'controller.param.u.stepLength': 'U step length',
	'controller.param.u.maxSpeed': 'U max speed',
	'controller.param.u.startSpeed': 'U start speed',
	'controller.param.u.maxAcceleration': 'U max acceleration',
	'controller.param.u.jogStartSpeed': 'U key start speed',
	'controller.param.u.jogAcceleration': 'U key acceleration',
	'controller.param.u.emergencyDeceleration': 'U emergency deceleration',
	'controller.param.u.homeOffset': 'U home offset',
	'controller.param.u.backlash': 'U backlash',
	'controller.param.laser1.pwmFrequency': 'Laser 1 PWM frequency',
	'controller.param.laser1.minPower': 'Laser 1 min power',
	'controller.param.laser1.maxPower': 'Laser 1 max power',
	'controller.param.laser2.pwmFrequency': 'Laser 2 PWM frequency',
	'controller.param.laser2.minPower': 'Laser 2 min power',
	'controller.param.laser2.maxPower': 'Laser 2 max power',
	'controller.param.motion.idleSpeed': 'Idle (G0) speed',
	'controller.param.motion.homeSpeed': 'Homing speed',
	'controller.param.motion.idleAcceleration': 'Idle (G0) acceleration',
	'controller.param.user.focusDepth': 'Focus depth',
	'controller.param.user.jogDistance': 'Move distance',
	'controller.param.user.panelFastSpeed': 'Moving from the panel, fast',
	'controller.param.user.panelSlowSpeed': 'Moving from the panel, slow',
	'controller.param.user.systemSettings': 'System settings bits',
	'controller.param.rotary.enabled': 'Rotary switched on',
	'controller.param.rotary.pulses': 'Pulses per revolution',
	'controller.param.rotary.diameter': 'Roller diameter',
	'controller.param.count.openTime': 'Total power-on time',
	'controller.param.count.workTime': 'Total work time',
	'controller.param.count.workCount': 'Jobs run',
	'controller.param.count.previousWorkTime': 'Previous job time',
	'controller.param.count.laserTime': 'Total laser time',
	'controller.param.count.xTravel': 'X total travel',
	'controller.param.count.yTravel': 'Y total travel',
	'api.sheet.marginTooBig': 'A margin of more than 100 mm leaves no room on the bed. Make it smaller.',
	'api.sheet.unknown': 'That sheet is no longer there. Choose one from the sheets above the bed.',
	'api.sheet.tooMany': 'A project holds at most {max} sheets. Remove one first, or start a new project.',
	'api.sheet.sideRange': 'The width and height of a sheet have to be between 5 and 5000 mm.',
	'api.sheet.overlapTooSmall': 'A mark of {mark} mm does not fit in an overlap of {overlap} mm. Make the overlap at least {min} mm.',
	'api.duplicates.stuck': {
		one: 'One of the {total} duplicates could not be removed. Look at the design and try again.',
		other: '{n} of the {total} duplicates could not be removed. Look at the design and try again.'
	},
	'api.value.notANumber': '“{field}” has to be a number.',
	'api.value.notPositive': '“{field}” has to be greater than zero.',
	'api.camera.noSupport': 'This computer misses the software for a camera (opencv-python-headless). Install it, then start OpenKerf again.',
	'api.camera.notRunning': 'There is no camera image. Start the camera first.',
	'api.camera.needsFourCorners': 'Point out all four corners of the bed.',
	'api.camera.cornersCoincide': 'Two corners lie on the same spot. Move them to the corners of the bed.',
	'api.camera.none': 'This computer sees no camera. Check that it is plugged in and switched on. In Docker, also pass the camera to the container.',
	'api.camera.notAllowed': 'The camera gives no image. Allow Terminal to use it under Privacy & Security › Camera. Not in that list? See “Messages from the machine”.',
	'api.camera.noPicture': 'The camera gives no image. Another program may be using it, or the camera number is wrong.',
	'api.clipart.needsTwoLetters': 'Type at least two letters to search.',
	'api.clipart.badPage': 'There are no more results to fetch. Search for another word.',
	'api.clipart.widthRange': 'The width has to be between 1 and 2000 mm.',
	'api.clipart.fetchFailed': 'The drawing could not be fetched. Check the internet connection of the computer that runs OpenKerf, and try again.',
	'api.clipart.tooLarge': 'This drawing is too large. Choose another one.',
	'api.clipart.nothingToDraw': 'There are no lines in this drawing that a laser can burn. Choose another one.',
	'api.font.gone': 'This font file is no longer on the computer. Choose another one from the list.',
	'api.font.tooLarge': 'This font file is too large. Choose another one.',
	'api.font.exists': '“{name}” has already been added. Choose it from the list of fonts.',
	'api.font.noConverter': 'This computer misses the software to convert this font (fonttools). Install it, or choose a .ttf font.',
	'api.font.unreadable': 'This font file cannot be read. Choose another one.',
	'api.font.convertFailed': 'This font could not be converted. Choose another one.',
	'api.image.notAnImage': 'This shape is not an image.',
	'api.image.empty': 'There is nothing to see in this image. Remove it and add it again.',
	'api.image.cropNoSize': 'The crop box has no width or no height. Drag it bigger.',
	'api.image.cropOutside': 'The crop box lies outside the image. Drag it over the image.',
	'api.load.noShapes': '“{name}” holds no shapes. Look in the drawing program whether everything stands on a hidden layer.',
	'api.load.unreadable': '“{name}” cannot be read. Check that it is an SVG, DXF, PNG, JPG or RD file and that it is not damaged.',
	'api.load.unsupported': 'OpenKerf cannot open “{name}”. Use an SVG, DXF, PNG, JPG or RD file.',
	'api.focus.notANumber': 'Fill in a number at “{field}”.',
	'api.focus.marksNotWhole': 'The number of marks has to be a whole number.',
	'api.focus.notPositive': 'Fill in a number above zero at “{field}”.',
	'api.focus.tooFewMarks': 'One mark compares nothing. Use at least {min} marks.',
	'api.focus.tooManyMarks': '{n} marks are too many to read back. Use at most {max}.',
	'api.focus.noSweep': 'The test starts and ends at the same height, so all marks would be the same. Fill in two different heights.',
	'api.focus.spanTooBig': '{span} mm of height is too much to search for the focus. Use at most {max} mm.',
	'api.focus.stepTooSmall': 'The marks are only {step} mm apart in height, too little to see. Use fewer marks or a bigger difference in height.',
	'api.focus.noGap': 'The marks need room between them, otherwise they burn into each other. Use a bigger gap.',
	'api.focus.powerTooHigh': 'The power cannot be higher than 100 percent.',
	'api.focus.labelPowerTooHigh': 'The power for the numbers cannot be higher than 100 percent.',
	'api.focus.offBed': 'The focus test is {width} × {height} mm and does not fit on the bed of {bed_width} × {bed_height} mm from this place. Move it or make it smaller.',
	'api.focus.noZAxis': 'OpenKerf cannot move the height of this machine, so all marks would be the same. Set the focus by hand.',
	'api.printcut.noBounds': 'This shape has no size, so it cannot be a mark. Select another one.',
	'api.printcut.needsTwoMarks': 'Select exactly two shapes: the two marks that are also on the material.',
	'api.printcut.sameMark': 'This is the same shape twice. Select two different marks.',
	'api.printcut.marksTooClose': 'These marks are only {gap} mm apart, too close to measure how the sheet lies. Choose two marks far apart.',
	'api.printcut.noMarks': 'Select the two marks in your drawing first.',
	'api.printcut.distance': 'The distance between the two points differs {off_by} mm from the drawing, so one of them is not the right mark. Drive to both again.',
	'api.printcut.askew': 'The sheet would lie {angle}° askew, so the marks were probably swapped. Lay the sheet straight and drive to both marks again.',
	'api.printcut.noPosition': 'The machine does not report where its head is. Connect the machine, then try again.',
	'api.printcut.samePoint': 'Both marks were taken at the same place. Drive to the other mark and take it again.',
	'api.tiles.noSheet': 'There is no active sheet. Choose one above the bed.',
	'api.tiles.noMarks': 'There are no marks for this tile. Press “Stop these tiles” and start again.',
	'api.tiles.noBedSize': 'This machine does not report how big its bed is. Fill in the bed size in the machine settings.',
	'api.tiles.switchedOff': 'This sheet is not divided into tiles. Switch on tiles at the size of the sheet.',
	'api.tiles.noRun': 'There is no tile run going. Start one first.',
	'api.tiles.notAligned': 'This tile has not been aligned, so OpenKerf does not know where the sheet lies. Take the two marks first.',
	'api.tiles.alreadyBurned': 'This tile is already burned. Burning again goes over the same work: only do that when the last attempt failed. Confirm to go on.',
	'api.tiles.offBed': 'As the sheet lies now, this tile falls {outside} mm outside the bed. Lay the sheet straighter or further in, and take the marks again.',
	'api.tiles.imageOnSeam': '“{name}” lies across two tiles, and an image cannot be cut in two. Move it into one tile, or make the overlap bigger.',
	'api.tiles.noRoomForMarks': 'Between tile {left} and {right} there is no room for the two marks. Make the overlap bigger, or move a shape away from there.',
	'api.tiles.marginTooBig': 'The margin leaves no room on the bed. Make the margin smaller.',
	'api.tiles.overlapTooBig': 'The overlap of {overlap} mm covers a whole tile: {usable} mm of the bed can be used. Make the overlap or the margin smaller.',
	'api.tiles.twoDirections': 'This sheet is bigger than the bed in both directions, and tiles go only one way. Cut it to the height of the bed first.',
	'api.tiles.samePoint': 'Both marks were taken at one spot. Move the head to the other mark and take it again.',
	'api.tiles.distance': 'The distance between the two marks differs {off_by} mm from what was burned. Check that these are the right marks, and take them again.',
	'api.tiles.askew': 'The sheet would lie {angle}° askew, so probably the wrong mark was taken. Lay the sheet straight and take the marks again.',
	'api.tiles.noPosition': 'This machine does not report where its head is, so Here has no place to take.',
	'api.tiles.sheetGone': 'The sheet of this tile run is gone or no longer active. Choose that sheet again, or stop the run.',
	'api.tiles.stale': 'The design or sheet changed after this tile run started. Undo that change. Otherwise press “Stop these tiles” and start again on new material.',
	'api.file.notChosen': 'No file has been chosen. Choose a file first.',
	'api.access.needed': 'This OpenKerf is protected, and the access code is missing or wrong. Fill in the access code and try again.',
	'api.internal': 'Something went wrong in OpenKerf. Check whether this was done. The technical text is on the Burn tab, under “Messages from the machine”.',
	// What the API says in an answer that is not a refusal (`refusals.note`): a warning, or
	// what was left out.
	'api.machine.scan.noUsb': 'USB was not searched: this computer misses the software for it (pyusb).',
	'api.machine.scan.usbDenied': 'USB was not searched: this computer gave no access to it ({error}).',
	'api.machine.scan.noSerial': 'The serial ports were not searched: this computer misses the software for them (pyserial).',
	'api.machine.scan.serialFailed': 'The serial ports could not be searched ({error}).',
	'api.machine.scan.noNetwork': 'The network was not searched: this computer is not on a local network.',
	'api.machine.scan.noRuida': 'The network was not searched: this version of MeerK40t cannot look for a Ruida.',
	'api.machine.scan.portTaken': 'The network was not searched: port {port} is in use. Another program is probably connected to a Ruida.',
	'api.machine.scan.noAnswer': 'No Ruida answered on {subnet}. Check that the machine is on and on the same network.',
	'api.machine.searched.usb': 'USB',
	'api.machine.searched.serial': 'serial ports',
	'api.machine.searched.network': 'network {subnet}',
	'api.machine.found.k40': 'K40 controller (CH341)',
	'api.machine.found.newly': 'Newly controller',
	'api.machine.found.galvo': 'Galvo controller (BJJCZ / Balor)',
	'api.machine.found.arduino': 'Arduino',
	'api.machine.found.serialPort': 'Serial port ({chip})',
	'api.machine.found.ruida': 'Ruida controller on the network',
	'api.machine.why.k40': 'This chip (CH341) is in the M2 and M3 Nano controllers of a K40.',
	'api.machine.why.newly': 'This USB device identifies itself as a Newly controller.',
	'api.machine.why.galvo': 'The controller of a fiber or UV galvo identifies itself like this.',
	'api.machine.why.ftdi': 'This chip is in some GRBL lasers, and in many other devices.',
	'api.machine.why.ch340': 'This chip is in nearly every diode laser with GRBL, and in many other devices.',
	'api.machine.why.ch9102': 'This chip is in newer GRBL controllers.',
	'api.machine.why.cp2102': 'This chip is in ESP32 controllers, such as those with FluidNC.',
	'api.machine.why.arduino': 'GRBL often runs on an Arduino Uno.',
	'api.machine.why.ruida': 'This address answered the way a Ruida does.',
	'api.machine.outlineBusy': 'The machine was busy, so the outline may not be complete. Try again when the head stands still.',
	'api.machine.jobBrokeOff':
		'The job stopped after {sent} of {total} packets. Nothing was sent after that, and nothing was sent twice. The machine may still burn the part it has. If the head keeps moving, use the emergency stop on the machine. Technical message: {why}',
	'api.machine.jobLetGo':
		'OpenKerf disconnected while the Ruida had the job. OpenKerf does not know what the machine did after that.',
	'api.series.renamedColumns': 'Some columns had no name, or a name that was already used. They are now called {columns}.',
	'api.series.raggedRows': 'Of the {rows} rows, {ragged} do not have {columns} values. A missing value is read as empty.',
	'api.clipart.noGradients': 'The gradients in this drawing are left out.',
	'api.clipart.noFilters': 'The filters in this drawing are left out.',
	'api.clipart.noMasks': 'The masks in this drawing are left out.',
	'api.clipart.noText': 'The text in this drawing is left out, because it is not made of lines.',
	'api.clipart.noPixels': 'The image inside this drawing is left out.',
	'api.clipart.manyPaths': 'This drawing has {paths} separate paths, so burning it takes long. A simpler drawing is faster.',
	'api.clipart.sourceSlow': '{source} did not answer in time.',
	'api.clipart.sourceError': '{source} gave an error ({status}).',
	'api.clipart.sourceAway': '{source} could not be reached.',
	'api.clipart.sourceOdd': '{source} gave an answer OpenKerf cannot read.',
	'api.gen.previewLimit': '{total} copies are too many to show here. You see the first {shown}.',
	'api.gen.moreSheets': 'This does not fit on one sheet: {sheets} are needed. You see the first one.',
	'api.gen.needsMoreSheets': 'This does not fit on one sheet: {sheets} are needed. Let it use more sheets, or choose smaller sizes.',
	'api.gen.hingeWeak': 'Only {gap} mm stays between two slits, and a cut already takes {least} to {most} mm. It burns away and the hinge falls apart.',
	'api.gen.hingeShort': 'Pieces of slit shorter than {min} mm at the edge are left out: {total}.',
	'api.gen.hingeOutside': 'Slits outside the outline of the shape are left out: {total}.',
	'api.boardcode.smallCode': 'The dots of this code are only {module_mm} mm. Take the photo from close by, or make the code bigger.',
	'api.layer.otherMaterial': 'This setting is for {material}; this sheet is {sheet}.',
	'api.layer.otherThickness': 'This setting is for {material_mm} mm; this sheet is {sheet_mm} mm.',
	'api.layer.calculated': 'This setting was calculated from another thickness and never burned.',
	'api.layer.imported': 'This setting comes from another machine and was never burned here.',
	'api.field.lengthMm': 'Length',
	'api.field.positionsPercent': 'Position',
	'api.field.count': 'Number',
	'api.field.bridgeMm': 'Width of a bridge',
	'api.field.cornerRadiusMm': 'Corner radius',
	'api.field.fontSizeMm': 'Text height',
	'api.field.spacing': 'Letter spacing',
	'api.field.distanceMm': 'Distance',
	'api.field.sizeMm': 'Size',
	'api.field.speed': 'Speed',
	'api.field.speedMmS': 'Speed',
	'api.field.power': 'Power',
	'api.field.powerPercent': 'Power',
	'api.field.passes': 'Passes',
	'api.field.zStepMm': 'Z step',
	'api.field.dpi': 'DPI',
	'api.field.overscanMm': 'Overscan',
	'api.field.point': 'Point',
	'api.field.xMm': 'X',
	'api.field.yMm': 'Y',
	'api.field.dxMm': 'Distance in X',
	'api.field.dyMm': 'Distance in Y',
	'api.field.widthMm': 'Width',
	'api.field.heightMm': 'Height',
	'api.field.depthMm': 'Depth',
	'api.field.angleDeg': 'Angle',
	'api.field.marginMm': 'Margin',
	'api.field.overlapMm': 'Overlap',
	'api.field.markerSizeMm': 'Size of a mark',
	'api.field.originXMm': 'Start in X',
	'api.field.originYMm': 'Start in Y',
	'api.field.piece': 'Size of the piece',
	'api.field.sheet': 'Size of the sheet',
	'api.field.gapMm': 'Gap',
	'api.field.gapXMm': 'Gap in X',
	'api.field.gapYMm': 'Gap in Y',
	'api.field.quiet': 'Quiet zone',
	'api.field.border': 'Quiet zone',
	'api.field.columns': 'Columns',
	'api.field.rows': 'Rows',
	'api.field.repeats': 'Copies',
	'api.field.corners': 'Corners',
	'api.field.radiusMm': 'Radius',
	'api.field.innerRadiusMm': 'Inner radius',
	'api.field.startDeg': 'Start angle',
	'api.field.endDeg': 'End angle',
	'api.field.cxMm': 'Centre in X',
	'api.field.cyMm': 'Centre in Y',
	'api.field.slitMm': 'Slit length',
	'api.field.rowMm': 'Row distance',
	'api.field.thicknessMm': 'Thickness',
	'api.field.fingerMm': 'Finger width',
	'api.field.kerfMm': 'Kerf',
	'api.field.intervalMm': 'Line spacing',
	'api.field.focusOffsetMm': 'Focus offset',
	'api.field.lensMm': 'Lens',
	'api.field.bedWidthMm': 'Bed width',
	'api.field.bedHeightMm': 'Bed height',
	'api.field.powerWatt': 'Tube power',
	'api.field.resultKerfMm': 'Kerf',
	'api.field.cellMm': 'Square size',
	'api.field.codeSizeMm': 'Code size',
	'api.field.labelSpeedMmS': 'Speed of the text',
	'api.field.labelPowerPercent': 'Power of the text',
	'api.field.speedFrom': 'Lowest speed',
	'api.field.speedTo': 'Highest speed',
	'api.field.powerFrom': 'Lowest power',
	'api.field.powerTo': 'Highest power',
	'api.field.intervalFrom': 'Smallest line spacing',
	'api.field.intervalTo': 'Biggest line spacing',
	'api.field.manualScaleY': 'Factor',
	'api.field.commandedMm': 'Length asked',
	'api.field.measuredMm': 'Length measured',
	'api.field.zFromMm': 'Range from',
	'api.field.zToMm': 'Range to',
	'api.field.markMm': 'Mark length',
	'api.field.x1Mm': 'Start in X',
	'api.field.y1Mm': 'Start in Y',
	'api.field.x2Mm': 'End in X',
	'api.field.y2Mm': 'End in Y',
	'api.field.rMm': 'Radius',
	'api.field.rxMm': 'Radius in X',
	'api.field.ryMm': 'Radius in Y',
	'api.field.diameterMm': 'Object diameter',
	'api.field.circumferenceMm': 'Object circumference',
	'api.field.flatStepsPerMm': 'Steps per mm of the bed',
	'api.field.rotaryStepsPerMm': 'Rotary steps per mm',
	// Desktop Series and TestGrid hierarchy (V26–V30).
	"ux.series.purpose": 'Every copy gets its own text, from a file or a number sequence.',
	"ux.series.placeholders": 'Use columns in a text',
	"ux.series.placeholderHelp":
		'Put this code in a text in your design. Every burn uses the next row.',
	"ux.grid.purpose": 'Compare settings on one test grid and keep the best square.',
	"ux.grid.recipes": "Saved recipes",
	"ux.grid.noMaterial": 'You can draw without a material, but you need one to save a setting.',
	"ux.grid.newMaterial": 'Add a material',
	"ux.grid.layout":
		'Layout and extras · {thickness} mm material · {cell} mm squares · {gap} mm between · {passes}×',
	"ux.text.editTitle": "Edit text",
	"ux.stencil.help": "How stencils work",
	"ux.stencil.testMaterial": 'Test the bridge width on scrap of your material first.',
	'ux.rotary.purpose':
		'Enter the size of the object, so that round work burns in the right proportions.',
	'ux.rotary.home': 'While the rotary is on, Home first asks whether the bed is clear.',
	'ux.rotary.coordinates': 'Coordinates and settings of the controller',
	'ux.rotary.scope':
		'These settings only change what OpenKerf sends. The rotary settings in the controller itself stay as they are.',
	'ux.setup.bed': 'Measure how far the head can move and enter the width and height.',
	'ux.setup.laserPurpose': 'OpenKerf uses this to find material settings that fit.',
	'ux.setup.laserHelp': "Glass tube or RF?",
	'ux.setup.laserKinds':
		'Look in the specifications of your machine. The model name does not always tell you. If you are not sure, choose Not known.',
	'rotary.safety.home': 'The head can hit the rotary, so check the bed first',
	'ux.image.effect.contrast': "Contrast and brightness",
	'ux.image.effect.gamma': "Gamma",
	'ux.image.effect.autoContrast': "Automatic contrast",
	'ux.image.effect.unsharpMask': "Sharpen",
	'ux.image.effect.edgeEnhance': "Enhance edges",
	'ux.image.effect.halftone': "Halftone",
	'ux.image.effect.dither': 'Dithering',
	'ux.image.effect.tone': "Invert",
	'ux.image.effect.crop': "Crop image",
	'ux.image.parameter.contrast': "Contrast",
	'ux.image.parameter.brightness': "Brightness",
	'ux.image.parameter.factor': "Factor",
	'ux.image.parameter.cutoff': "Cutoff",
	'ux.image.parameter.percent': "Amount",
	'ux.image.parameter.radius': "Radius",
	'ux.image.parameter.threshold': "Threshold",
	'ux.image.parameter.sample': "Sample size",
	'ux.image.parameter.angle': "Angle",
	'ux.image.parameter.oversample': "Oversampling",
} as const;
