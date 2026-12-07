// A stand-in for the desktop app's window.saveLab bridge, used by the UI tests (?bridge=fake).
// Shapes follow the Task 3-6 service: inspect report, preview, save, stats, and errors as
// {code: -32000, message, data: {key, values}}; a failure that isn't a LabError arrives as the desktop bridge passes it
// on, with data.key 'service_error'; one the desktop shell makes itself (service_unavailable, service_exited) has code null.
// Tests tune it with window.__fakeBridgeOptions before the page loads.
(() => {
  'use strict';
  const options = window.__fakeBridgeOptions || {};
  const SOURCE = options.path ?? '/Users/tester/GTA VI/story.jsav';

  const capacities = value => Object.fromEntries(
    ['healthmax', 'staminamax', 'meleestaminamax', 'specialabilitymax']
      .map(key => [key, { value, label: key, max: 100, consistent: true }]));
  // Like the engine's levels.read: each level with its top (Jason's strength stops at 3) and whether it is above it.
  const levels = (muscle, cardio, focus, muscleMax = 4) => ({
    muscle: { value: muscle, stat: muscle, max: muscleMax, stuck: muscle > muscleMax },
    cardio: { value: cardio, stat: cardio, max: 3, stuck: false },
    focus: { value: focus, stat: focus, max: 3, stuck: false },
  });
  // stuckJason: a save Save Lab 1.0 maxed out, Jason's strength above his top level and his body value out of step.
  const JASON = options.stuckJason
    ? { levels: levels(4, 3, 3, 3), body: { problems: ['above_top', 'body_value'], needsRepair: true } }
    : { levels: levels(2, 1, 1, 3), body: { problems: [], needsRepair: false } };

  const CHEATS = Array.from({ length: 62 }, (_, i) => ({
    id: i.toString(16).padStart(8, '0'),
    name: `Cheat ${i + 1}`,
    unlocked: i < 3,
    condition: i < 3 ? null : 'Finish a story mission',
  }));

  // bankAboveLimit: a bank holding more than its BuckMe tier's limit, listed unclamped (made-up amounts).
  const BANK = options.bankAboveLimit
    ? { value: 650000, aboveLimit: true }
    : { value: 1200, aboveLimit: false };
  const MONEY = {
    items: [
      { id: '0:912:bank', kind: 'bank', owner: 'family', max: 500000, maxStacks: 9000000, min: 1000, tier: 'gold',
        ...BANK },
      { id: '0:921:savings', kind: 'savings', owner: 'family', value: 500, max: 2000000, maxStacks: null, min: 0,
        tier: null, aboveLimit: false },
      { id: '0:970:cash', kind: 'cash', owner: 'lucia', value: 300, max: 20000, maxStacks: null, min: 0, tier: null,
        aboveLimit: false },
      { id: '1:288:cash', kind: 'cash', owner: 'jason', value: 150, max: 20000, maxStacks: null, min: 0, tier: null,
        aboveLimit: false },
    ],
    note: null,
  };

  const PARTS = ['compendium', 'discovery', 'challenges', 'gyms', 'activities', 'robberies', 'fencing',
    'activities2', 'hoops', 'vehicles', 'collectibles'];
  const TESTED = new Set(['gyms', 'discovery', 'activities', 'fencing']);
  const COMPLETION = {
    now: 41.5,
    lines: [{ label: 'Story', value: 12, percent: 30 }, { label: 'Side activities', value: 4, percent: 11.5 }],
    parts: PARTS.map(key => ({
      key, risk: TESTED.has(key) ? 'tested' : 'experimental',
      available: !(options.unavailableParts || []).includes(key),
    })),
  };

  // Saved outfits, as the service's inspect report gives them (savelab/outfits.py): slots in the save's order, numbered
  // 1-10 as the game lists them (the hidden slot left out), made-up ids, slot keys and names.
  const slot = (number, key, held = {}) => ({
    slot: key, number, outfit: null, name: null, empty: false, worn: false, leftover: false, removable: true, ...held,
  });
  const EMPTY = { name: null, empty: true, removable: false };
  const LEFTOVER = { name: 'Old Look', empty: true, leftover: true, removable: false };
  const SAVED = { name: 'Outfit' };
  // outfitsLeftoverRoom: Lucía's slot 8 holds an outfit and her hidden slot is empty, so her room (2) is one truly
  // empty slot and one the game emptied: a second add lands in the leftover.
  const LUCIA_SLOTS = [
    slot(1, '563e915a', { outfit: 'l-night', name: 'Night Shift' }),
    slot(2, '6d89bedc', { ...SAVED, worn: true, removable: false }),
    slot(3, '880274e1', { name: 'Gym Kit' }),
    slot(4, '9c0b9d3b', LEFTOVER),
    slot(5, '9dc7a0b3', EMPTY),
    slot(6, 'b8a05664', SAVED),
    slot(7, 'ca6379ea', SAVED),
    slot(8, 'd2f1a0c4', options.outfitsLeftoverRoom ? SAVED : EMPTY),
    slot(9, 'e5b7c913', SAVED),
    slot(10, 'f0a8d6e2', SAVED),
  ];
  const LUCIA_ROOM = options.outfitsLeftoverRoom
    ? { free: 2, empty: 2, leftovers: 1, inUse: 8, over: false, limit: 10 }
    : { free: 2, empty: 3, leftovers: 1, inUse: 8, over: false, limit: 10 };
  const JASON_SLOTS = [
    slot(1, '563e915a', SAVED),
    slot(2, '6d89bedc', { ...SAVED, worn: true, removable: false }),
    slot(3, '880274e1', { name: 'Fishing Day' }),
    ...['9c0b9d3b', '9dc7a0b3', 'b8a05664', 'ca6379ea', 'd2f1a0c4', 'e5b7c913', 'f0a8d6e2']
      .map((key, i) => slot(i + 4, key, SAVED)),
  ];
  const outfit = (id, name, variant, state, at = null) => ({ id, name, variant, state, slot: at });
  const LUCIA_OUTFITS = {
    key: 'lucia', name: 'Lucía', problem: null, room: LUCIA_ROOM, slots: LUCIA_SLOTS,
    outfits: [
      outfit('l-night', 'Night Shift', null, 'has', '563e915a'),
      outfit('l-dock-up', 'Dock Worker', 'hood_up', 'add'),
      outfit('l-dock-down', 'Dock Worker', 'hood_down', 'add'),
      outfit('l-beach', 'Beach Day', null, 'add'),
      outfit('l-road', 'Road Trip', null, 'changes_unlocks'),
    ],
  };
  // outfitsProblem: the engine can't read Jason's saved outfits; Lucía stays editable.
  const JASON_OUTFITS = options.outfitsProblem
    ? { key: 'jason', name: 'Jason', problem: 'outfits_layout', room: null, outfits: [], slots: [] }
    : {
      key: 'jason', name: 'Jason', problem: null, slots: JASON_SLOTS,
      room: { free: 0, empty: 0, leftovers: 0, inUse: 10, over: false, limit: 10 },
      outfits: [outfit('j-boots', 'Work Boots', null, 'no_room'), outfit('j-marina', 'Marina Run', null, 'no_room')],
    };
  const OUTFITS = { characters: [LUCIA_OUTFITS, JASON_OUTFITS] };

  const STATS = [
    { key: 'sp0:workouts', label: 'Workouts done', owner: 'lucia', type: 'int', value: 12 },
    { key: 'sp0:workout_time', label: 'Workout time (hours)', owner: 'jason', type: 'float', value: 3.5 },
    { key: 'sp0:swim_dist', label: 'Distance swum', owner: 'story', type: 'float', value: 1200.25 },
    { key: 'sp0:met_boat', label: 'Met the boat dealer', owner: 'story', type: 'bool', value: false },
    ...Array.from({ length: options.statsRows ?? 140 }, (_, i) => (
      { key: `sp1:kills_${i}`, label: `Kills with weapon ${i + 1}`, owner: 'story', type: 'int', value: i })),
  ];

  function report() {
    const base = {
      sha256: 'a'.repeat(64),
      bytes: 4194304,
      players: { lucia: { profile: -25, skills: [20, 20, 20, 20, 20, 20, 20, 20] },
        jason: { profile: -12.5, skills: [40, 40, 40, 40, 40, 40, 40, 40] } },
      capacities: { max: 100, problem: null, characters: [
        { key: 'lucia', name: 'Lucia', capacities: capacities(40) },
        { key: 'jason', name: 'Jason', capacities: capacities(55) }] },
      levels: { max: { muscle: 4, cardio: 3, focus: 3 }, problem: null, risk: 'experimental', characters: [
        { key: 'lucia', name: 'Lucia', levels: levels(1, 1, 0), body: { problems: [], needsRepair: false } },
        { key: 'jason', name: 'Jason', ...JASON }],
      // Like levels._repair_choice: with a body to repair, muscle is left out and body is the record's strength, at
      // most the top (Jason's 4 -> 3).
      repair: options.stuckJason ? { jason: { body: 3 } } : null },
      world: { clock: { hour: 14, minute: 5 }, health: 180, healthMax: 250, armour: 20, armourMax: 100 },
      cheats: { unlocked: 3, known: 62, completed_trackers: 3, before_ending: false, entries: CHEATS },
      money: options.money ?? MONEY,
      outfits: OUTFITS,
      completion: COMPLETION,
      stats: { total: STATS.length },
      limits: { profileMin: -100, profileMax: 4, healthMax: 250 },
    };
    for (const key of options.unavailable || []) base[key] = { available: false, reason: 'reader_failed' };
    // sections: whole report sections replaced as given, e.g. the engine's own problem-shaped readers.
    return { ...base, ...(options.sections || {}) };
  }

  function fail(key, values = {}) {
    const messages = {
      jsav_required: 'A decrypted story-mode JSAV file is required.',
      output_exists: 'The output path already exists. Choose a new file.',
      output_filesystem: 'The output directory needs a local drive that supports hard links.',
      output_folder: 'Can’t create the file in that folder: check that it exists and that you can write to it.',
      input_unreadable: 'Couldn’t read the file. Check that it exists and that you can open it.',
      no_save_open: 'Open a save first.',
      money_verification: 'The balance 0:912:bank does not match the requested value.',
      engine_process: 'The engine could not process the copy (KeyError: money).',
    };
    return Promise.reject({ code: -32000, message: messages[key] || key, data: { key, values } });
  }

  // A failure the desktop shell makes itself (no service, a dead service): English only, code null.
  const shellFailure = key => Promise.reject({ name: 'SaveLabError', code: null, key, data: { key, values: {} },
    message: key === 'service_exited' ? 'The editor service stopped (exit code 1).\nTraceback: boom'
      : 'The editor service is not running.' });

  // What the desktop bridge hands the page for a service failure that isn't a LabError (internal_error has no data).
  const internalFailure = message => Promise.reject(
    { name: 'SaveLabError', message, key: 'service_error', code: -32603, data: { key: 'service_error', values: {} } });

  const later = (ms, value) => new Promise(resolve => setTimeout(resolve, ms)).then(() => value);

  const state = window.__fakeBridge = {
    calls: [], language: null, lastOpen: null, lastSave: null, lastSuggested: null, saveAttempts: 0,
  };

  const methods = {
    // helloError: the service never answers hello, so the page knows no version.
    hello: () => (options.helloError ? internalFailure('hello failed')
      : { version: '1.1.0', engine: '1.54.0', languages: ['en', 'es'] }),
    setLanguage: ({ lang }) => { state.language = lang; return {}; },
    open: ({ path }) => {
      state.lastOpen = { path };
      state.opens = (state.opens || 0) + 1;
      if (options.openInternalError) return internalFailure(options.openInternalError);
      if (options.openShellError) return shellFailure(options.openShellError);
      if (options.openError) return fail(options.openError);
      if (options.secondOpenError && state.opens > 1) return fail(options.secondOpenError);
      return { name: path.split(/[\\/]/).pop(), sha256: 'a'.repeat(64), bytes: 4194304 };
    },
    inspect: () => report(),
    preview: ({ plan }) => {
      const parts = plan.completion?.parts || [];
      const reply = {
        completionAfter: parts.length ? Math.min(100, COMPLETION.now + parts.length * 4.25) : null,
        changes: parts.map(part => ({ label: part, from: 'partial', to: 'complete' })),
      };
      // previewDelayFirstOpen: replies for the first opened file arrive late, after a second file may be open.
      if (options.previewDelayFirstOpen && state.opens === 1) {
        if (options.previewErrorFirstOpen) return later(options.previewDelayFirstOpen).then(() => fail('engine_process'));
        return later(options.previewDelayFirstOpen, reply);
      }
      return reply;
    },
    save: async ({ plan, output }) => {
      state.saveAttempts += 1;
      if (options.saveDelay) await later(options.saveDelay);
      if (options.saveError) return fail(options.saveError);
      state.lastSave = { plan, output };
      return { output, sha256: 'b'.repeat(64), log: [] };
    },
    stats: ({ query = '', offset = 0, limit = 100 }) => {
      state.statsCalls = (state.statsCalls || 0) + 1;
      if (options.statsErrorOnce && state.statsCalls === 1) return internalFailure(options.statsErrorOnce);
      const q = query.toLowerCase();
      const file = state.opens;
      const rows = STATS.filter(row => row.label.toLowerCase().includes(q) || row.key.toLowerCase().includes(q))
        .map(row => (options.tagStatsWithOpen ? { ...row, label: `${row.label} (file ${file})` } : row));
      const reply = { total: rows.length, rows: rows.slice(offset, offset + limit) };
      // statsDelayFirstOpen: the first file's stats arrive late, after a second file may be open.
      if (options.statsDelayFirstOpen && file === 1) return later(options.statsDelayFirstOpen, reply);
      return options.statsDelay ? later(options.statsDelay, reply) : reply;
    },
  };

  window.saveLab = {
    async call(method, params = {}) {
      state.calls.push({ method, params });
      if (!methods[method]) return Promise.reject({ code: -32601, message: 'Method not found' });
      return methods[method](params);
    },
    async chooseFile() {
      if (options.chooseFileError) throw new Error(options.chooseFileError);
      return options.chooseFile === undefined ? SOURCE : options.chooseFile;
    },
    async chooseOutput(suggested) {
      state.lastSuggested = suggested;
      state.chooseOutputCalls = (state.chooseOutputCalls || 0) + 1;
      if (options.chooseOutputDelay) await new Promise(resolve => setTimeout(resolve, options.chooseOutputDelay));
      if (options.chooseOutputError) throw new Error(options.chooseOutputError);
      // The desktop shell refuses a file that already exists right after the save dialog (desktop/shell-core.mjs).
      if (options.chooseOutputExists) {
        throw { name: 'SaveLabError', message: 'The output path already exists. Choose a new file.', key: 'output_exists',
          code: null, data: { key: 'output_exists', values: {} } };
      }
      return options.chooseOutput === undefined ? suggested : options.chooseOutput;
    },
    // The desktop shell shows only the file the last save wrote; showInFolderError: it refuses anyway.
    async showInFolder(path) {
      if (options.showInFolderError) {
        throw { name: 'SaveLabError', message: 'Only the file Save Lab just saved can be shown in its folder.',
          key: 'show_in_folder_refused', code: null, data: { key: 'show_in_folder_refused', values: {} } };
      }
      state.shownInFolder = [...(state.shownInFolder || []), path];
      return null;
    },
    async pathForFile(file) {
      if (options.pathForFileError) throw new Error(options.pathForFileError);
      return `/Users/tester/GTA VI/${file.name}`;
    },
  };
})();
