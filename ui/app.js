// GTA VI Save Lab editor page. GPL-3.0. Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage).
// The desktop app gives the page window.saveLab = {call(method, params), chooseFile(), chooseOutput(suggested)} and
// talks to the Python service (savelab/service.py). The page only plans edits; the service writes a new file.
(() => {
  'use strict';

  const STRINGS = window.SAVE_LAB_STRINGS || { en: {}, es: {} };
  const LANGUAGES = ['en', 'es'];
  const LANG_KEY = 'save-lab-language';
  const TABS = ['overview', 'money', 'cheats', 'characters', 'outfits', 'completion', 'stats', 'about'];
  const PLAYERS = ['lucia', 'jason'];
  const CAPACITIES = ['healthmax', 'staminamax', 'meleestaminamax', 'specialabilitymax'];
  const LEVELS = ['muscle', 'cardio', 'focus'];
  // The clean score (0); a PS5 showed +4, not 0, as Professional. The profile and health ranges are the engine's,
  // from the report's limits.
  const PROFILE_CLEAN = 0;
  // The engine's body value problems that the Max out attributes write repairs (levels.read body.problems).
  const BODY_REPAIRED = ['above_top', 'body_value'];
  // The inspect report's outfit states (savelab/outfits.py): held, addable, addable once a slot is freed, and an add
  // whose engine write would also change the unlock lists, which Save Lab refuses.
  const OUTFIT_HAS = 'has';
  const OUTFIT_CHANGES_UNLOCKS = 'changes_unlocks';
  // The game's own name for an outfit a player saves (engine outfits.label_name), shown in the page's language.
  const OUTFIT_DEFAULT_NAME = 'Outfit';
  const STATS_PAGE = 100;
  // Pages the page links to, each written out whole: the desktop shell opens only allowlisted pages
  // (desktop/shell-core.mjs EXTERNAL_LINKS), and tests/desktop.test.mjs checks every URL in ui/ against that list.
  const LINKS = {
    repo: 'https://github.com/htsecurity/GTA-VI-Save-Lab',
    releases: 'https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest',
    report: 'https://github.com/htsecurity/GTA-VI-Save-Lab/issues/new/choose',
    source: 'https://github.com/htsecurity/GTA-VI-Save-Lab/tree/main',
    worked: 'https://github.com/htsecurity/GTA-VI-Save-Lab/issues/new?template=worked.yml',
    saveGarage: 'https://github.com/NotHGM/save-garage',
    saveGarageSupport: 'https://savegarage.dev/support',
  };
  // The README section on loading the edited save on a PS5, per page language. The anchors are GitHub's slugs of the
  // two headings; tests/desktop.test.mjs checks both headings still exist and slug to these anchors.
  const README_PS5_STEPS = {
    en: 'https://github.com/htsecurity/GTA-VI-Save-Lab#load-the-edited-save-on-your-ps5--step-by-step',
    es: 'https://github.com/htsecurity/GTA-VI-Save-Lab/blob/main/README.es.md#carga-la-partida-editada-en-tu-ps5-paso-a-paso',
  };
  // Completion parts with a line of their own under the checkbox.
  const PART_HINTS = { activities2: 'completion.activities2Hint' };
  const CREDIT = 'Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)';
  const SEARCH_DELAY = 200;
  const OPEN_ERRORS = new Set(['jsav_required', 'invalid_sections', 'section_overlaps', 'duplicate_section',
    'unlock_lengths', 'missing_sections', 'unlock_structure', 'unlock_range', 'cheat_structure', 'duplicate_cheats',
    'engine_process']);
  // Keys the desktop bridge gives a failure that isn't a LabError (the service's internal_error carries no key).
  // A dead or missing service (service_exited, service_unavailable) is not here: it says nothing about the file.
  const NOT_LAB_ERRORS = new Set([null, 'service_error', 'unexpected', 'internal_error']);
  // JSON-RPC code of a LabError: its message comes from the service, already in the current language.
  const LAB_ERROR_CODE = -32000;

  const state = {
    lang: initialLanguage(),
    phase: 'open',            // open | loading | edit
    openError: null,
    openErrorFromFile: false, // the open/inspect call failed (not the dialog or the drop)
    engine: null,             // hello.engine and hello.version; null when hello failed
    version: null,
    file: null,               // {path, name, sha256, bytes}
    report: null,
    tab: 'overview',
    status: null,             // {kind: info | success | error, key, values}: translated when shown
    saving: false,
    afterSave: null,          // {path, error}: the file the last save wrote, for the after-save panel
    edits: emptyEdits(),
    invalid: new Set(),
    completionAfter: null,
    stats: { query: '', rows: [], total: 0, error: null },
  };

  function emptyEdits() {
    return {
      cheatsAll: false, cheatPicks: new Set(), beforeEnding: false,
      money: new Map(), moneyStacks: false,
      maxAttributes: false, fullArmour: false, health: null, profiles: {},
      outfits: Object.fromEntries(PLAYERS.map(who => [who, { add: new Set(), clear: new Set() }])),
      parts: new Set(), advanced: false, stats: new Map(),
    };
  }

  // ---------------------------------------------------------------- language

  function initialLanguage() {
    try {
      const saved = localStorage.getItem(LANG_KEY);
      if (LANGUAGES.includes(saved)) return saved;
    } catch { /* storage can be blocked; the system language decides */ }
    const system = (navigator.languages && navigator.languages[0]) || navigator.language || 'en';
    return system.toLowerCase().startsWith('es') ? 'es' : 'en';
  }

  function t(key, values = {}) {
    const text = STRINGS[state.lang]?.[key] ?? STRINGS.en[key] ?? key;
    return text.replace(/\{(\w+)\}/g, (match, name) => (name in values ? String(values[name]) : match));
  }

  const locale = () => (state.lang === 'es' ? 'es-ES' : 'en-US');
  const num = (value, digits = 0) => new Intl.NumberFormat(locale(), { maximumFractionDigits: digits }).format(value);
  const percent = value => `${new Intl.NumberFormat(locale(), { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(value)}${state.lang === 'es' ? ' %' : '%'}`;

  async function setLanguage(lang) {
    state.lang = lang;
    try { localStorage.setItem(LANG_KEY, lang); } catch { /* per-viewer convenience only */ }
    document.documentElement.lang = lang;
    if (bridge()) bridge().call('setLanguage', { lang }).catch(() => {});
    render();
  }

  // ---------------------------------------------------------------- bridge

  const bridge = () => window.saveLab;

  function errorKey(error) { return error?.data?.key || null; }

  // The message id and values for an error, so it can be translated again after a language switch.
  function errorMessage(error) {
    const key = errorKey(error);
    if (key && STRINGS.en[`error.${key}`]) return { key: `error.${key}`, values: error?.data?.values || {} };
    // A LabError the page has no copy for is an expected refusal: the service's own words say what to do.
    if (error?.code === LAB_ERROR_CODE && !NOT_LAB_ERRORS.has(key) && error?.message) {
      return { key: 'error.service', values: { message: error.message } };
    }
    return { key: 'error.generic', values: { message: error?.message || String(error) } };
  }

  function errorText(error) {
    const { key, values } = errorMessage(error);
    return t(key, values);
  }

  const statusOf = (kind, key, values = {}) => ({ kind, key, values });
  const errorStatus = error => ({ kind: 'error', ...errorMessage(error) });

  function loadFakeBridge() {
    return new Promise(resolve => {
      const script = document.createElement('script');
      script.src = '../tests/ui/fake-bridge.js';
      script.onload = resolve;
      script.onerror = resolve;
      document.head.append(script);
    });
  }

  // ---------------------------------------------------------------- DOM helpers

  function h(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
      if (value === undefined || value === null || value === false) continue;
      if (key === 'class') node.className = value;
      else if (key === 'text') node.textContent = value;
      else if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
      else if (key === 'dataset') Object.assign(node.dataset, value);
      else if (value === true) node.setAttribute(key, '');
      else node.setAttribute(key, value);
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  function badge(risk, id) {
    return h('span', {
      class: `badge badge-${risk}`, 'data-testid': id ? `risk-${id}` : null, title: t(`risk.${risk}Hint`),
    }, t(`risk.${risk}`));
  }

  function unavailable() {
    return h('div', { class: 'notice notice-muted' },
      h('strong', {}, t('unavailable')), h('p', {}, t('unavailable.body')));
  }

  const isUnavailable = section => !section || section.available === false;

  // Max out attributes writes the capacity bars, the levels, the skills and the special meter of both players, so it
  // needs every one of them readable. The engine reports a layout problem as {problem, characters: []}, levels: {} and
  // skills: null rather than {available: false}. It also leaves out a single capacity it can't read while problem stays
  // null, and the engine then refuses the whole plan, so every capacity and level has to be there.
  function maxAttributesReadable(r) {
    if (isUnavailable(r.capacities) || r.capacities.problem || isUnavailable(r.levels) || r.levels.problem
      || isUnavailable(r.players)) return false;
    return PLAYERS.every(who => {
      const caps = r.capacities.characters?.find(c => c.key === who)?.capacities || {};
      const levels = r.levels.characters?.find(c => c.key === who)?.levels || {};
      return CAPACITIES.every(key => caps[key]) && LEVELS.every(key => levels[key])
        && Array.isArray(r.players[who]?.skills);
    });
  }

  // A criminal profile the engine couldn't read (profile: null) can't be written either.
  const profileReadable = (r, who) => !isUnavailable(r.players) && typeof r.players[who]?.profile === 'number';

  function panelHead(title, ...extra) {
    return h('div', { class: 'panel-head' }, h('h2', {}, title), ...extra);
  }

  // ---------------------------------------------------------------- plan

  function buildPlan() {
    const e = state.edits;
    const plan = {};
    if (e.cheatsAll) plan.cheats = 'all';
    else if (e.cheatPicks.size) plan.cheats = [...e.cheatPicks];
    if (plan.cheats && e.beforeEnding) plan.allowBeforeEnding = true;
    const items = moneyItems();
    const money = items.filter(item => e.money.has(item.id)).map(item => ({ id: item.id, ...e.money.get(item.id) }));
    if (money.length) {
      plan.money = money;
      if (e.moneyStacks) plan.moneyStacks = true;
    }
    const character = {};
    if (e.maxAttributes) character.maxAttributes = true;
    const profiles = Object.fromEntries(PLAYERS.filter(who => who in e.profiles).map(who => [who, e.profiles[who]]));
    if (Object.keys(profiles).length) character.profiles = profiles;
    if (e.health !== null) character.health = e.health;
    if (e.fullArmour) character.fullArmour = true;
    if (Object.keys(character).length) plan.character = character;
    const outfits = outfitsPlan();
    if (Object.keys(outfits).length) plan.outfits = outfits;
    const parts = completionParts().map(part => part.key).filter(key => e.parts.has(key));
    if (parts.length) plan.completion = { parts };
    if (e.advanced && e.stats.size) {
      plan.advanced = true;
      plan.stats = [...e.stats].map(([key, value]) => ({ key, value }));
    }
    return plan;
  }

  function changeCount(plan = buildPlan()) {
    let count = 0;
    if (plan.cheats === 'all') count += 1;
    else if (plan.cheats) count += plan.cheats.length;
    if (plan.allowBeforeEnding) count += 1;
    count += plan.money?.length || 0;
    const c = plan.character || {};
    count += (c.maxAttributes ? 1 : 0) + (c.fullArmour ? 1 : 0) + ('health' in c ? 1 : 0);
    count += Object.keys(c.profiles || {}).length;
    for (const edit of Object.values(plan.outfits || {})) count += edit.add.length + edit.clear.length;
    count += plan.completion?.parts.length || 0;
    count += plan.stats?.length || 0;
    return count;
  }

  function setInvalid(id, invalid) {
    if (invalid) state.invalid.add(id); else state.invalid.delete(id);
  }

  // Fields rebuilt from state show the last valid value, so their old invalid flags no longer apply.
  function clearInvalid(...prefixes) {
    for (const id of [...state.invalid]) if (prefixes.some(prefix => id.startsWith(prefix))) state.invalid.delete(id);
  }

  // ---------------------------------------------------------------- open

  // A dialog or drop that fails (host or IPC error) is shown on the Open screen, never lost.
  function showOpenError(error) {
    Object.assign(state, { phase: 'open', openError: error, openErrorFromFile: false, file: null, report: null,
      status: null, edits: emptyEdits(), invalid: new Set(), completionAfter: null });
    render();
  }

  async function chooseAndOpen() {
    // The service answers one request at a time: an open queued behind a save would wipe the save's result.
    if (!bridge() || state.saving) return;
    let path;
    try {
      path = await bridge().chooseFile();
    } catch (error) {
      // While editing, no 'open' reached the service, so the loaded save and its unsaved edits stay.
      if (state.phase === 'edit') {
        state.status = errorStatus(error);
        renderSaveBar();
      } else {
        showOpenError(error);
      }
      return;
    }
    if (path) await openPath(path);
  }

  // Every open starts a new generation; replies that belong to an earlier one (stats, preview) are dropped.
  let generation = 0;

  async function openPath(path) {
    const current = ++generation;
    clearTimeout(searchTimer);
    state.phase = 'loading';
    state.openError = null;
    render();
    try {
      const file = await bridge().call('open', { path });
      const report = await bridge().call('inspect', { listCheats: true });
      if (current !== generation) return;
      Object.assign(state, {
        phase: 'edit', file: { ...file, path }, report, tab: 'overview', status: null, afterSave: null,
        edits: emptyEdits(), invalid: new Set(), completionAfter: null,
        stats: { query: '', rows: [], total: 0, error: null },
      });
    } catch (error) {
      if (current !== generation) return;
      // The service may already hold the new file, so nothing of the previous one stays editable.
      Object.assign(state, {
        phase: 'open', openError: error, openErrorFromFile: true, file: null, report: null, status: null,
        afterSave: null, edits: emptyEdits(), invalid: new Set(), completionAfter: null,
      });
    }
    render();
    if (state.phase === 'edit') document.getElementById('main')?.focus();
  }

  // A failed open/inspect means the file can't be edited: say so plainly, with the engine's words as details.
  // A dialog or drop failure says nothing about the file, so it shows its own message.
  function openErrorLines(error) {
    const key = errorKey(error);
    const friendly = state.openErrorFromFile && (OPEN_ERRORS.has(key) || NOT_LAB_ERRORS.has(key));
    if (!friendly) return [h('p', {}, errorText(error))];
    return [h('p', {}, t('error.jsav_required')),
      key !== 'jsav_required' && error?.message ? h('p', { class: 'small' }, t('open.details', { message: error.message })) : null];
  }

  function renderOpen() {
    const error = state.openError;
    const zone = h('section', { class: 'dropzone', 'aria-labelledby': 'open-title' },
      h('img', { class: 'dropzone-mark', src: 'assets/logo.svg', alt: '', width: 56, height: 56 }),
      h('h1', { id: 'open-title' }, t('open.title')),
      h('p', { class: 'muted' }, t('open.body')),
      bridge()
        ? h('button', { class: 'button button-primary', type: 'button', id: 'open-button', onclick: chooseAndOpen,
          disabled: state.phase === 'loading' }, state.phase === 'loading' ? t('open.loading') : t('open.button'))
        : h('p', { class: 'notice notice-muted' }, t('app.needsBridge')),
      h('p', { class: 'small muted' }, t('open.backup')),
    );
    zone.addEventListener('dragover', event => { event.preventDefault(); zone.classList.add('is-dragging'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('is-dragging'));
    zone.addEventListener('drop', event => {
      event.preventDefault();
      zone.classList.remove('is-dragging');
      const file = event.dataTransfer?.files?.[0];
      if (file && bridge()?.pathForFile) {
        Promise.resolve()
          .then(() => bridge().pathForFile(file))
          .then(path => { if (path) return openPath(path); return undefined; }, showOpenError);
      }
    });
    const alert = error ? h('div', { class: 'notice notice-error', role: 'alert' }, ...openErrorLines(error)) : null;
    return h('div', { class: 'open-screen' }, zone, alert);
  }

  // ---------------------------------------------------------------- header

  function renderFile() {
    const holder = document.getElementById('file');
    holder.replaceChildren();
    if (state.phase !== 'edit' || !state.file) return;
    holder.append(
      h('div', { class: 'file-text' },
        h('span', { class: 'file-name' }, state.file.name || ''),
        h('span', { class: 'file-path', 'data-testid': 'source-path', title: state.file.path }, state.file.path)),
      h('button', { class: 'button button-quiet', type: 'button', id: 'open-another', onclick: chooseAndOpen,
        disabled: state.saving }, t('open.another')),
    );
  }

  // ---------------------------------------------------------------- tabs

  function renderTabs() {
    const list = h('div', { class: 'tabs', role: 'tablist', 'aria-label': t('tabs.label') });
    for (const tab of TABS) {
      const selected = tab === state.tab;
      list.append(h('button', {
        class: 'tab', role: 'tab', type: 'button', id: `tab-${tab}`, 'aria-selected': String(selected),
        'aria-controls': 'panel', tabindex: selected ? '0' : '-1',
        onclick: () => selectTab(tab),
        onkeydown: event => {
          const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
          if (!step) return;
          event.preventDefault();
          const next = TABS[(TABS.indexOf(tab) + step + TABS.length) % TABS.length];
          selectTab(next);
          document.getElementById(`tab-${next}`)?.focus();
        },
      }, t(`tab.${tab}`)));
    }
    return list;
  }

  // Leaving a tab drops its invalid fields (they hold no edit), so a flag nobody can see never blocks saving.
  function selectTab(tab) {
    state.tab = tab;
    clearInvalid('money:', 'profile:', 'health', 'stat:');
    revalidateMoney();
    render();
  }

  const PANELS = {
    overview: renderOverview, money: renderMoney, cheats: renderCheats, characters: renderCharacters,
    outfits: renderOutfits, completion: renderCompletion, stats: renderStats, about: renderAbout,
  };

  // ---------------------------------------------------------------- overview

  function fact(label, value, data) {
    return h('div', { class: 'fact' }, h('dt', {}, label), h('dd', { class: data ? 'data' : null }, value));
  }

  function renderOverview() {
    const r = state.report;
    const facts = h('dl', { class: 'facts' });
    if (!isUnavailable(r.cheats)) {
      facts.append(fact(t('overview.cheats'), t('overview.cheatsValue', { unlocked: r.cheats.unlocked, known: r.cheats.known })));
    }
    if (!isUnavailable(r.completion)) facts.append(fact(t('overview.completion'), percent(r.completion.now)));
    if (!isUnavailable(r.money)) facts.append(fact(t('overview.balances'), num(r.money.items.length)));
    if (!isUnavailable(r.world)) {
      facts.append(fact(t('overview.health'), t('overview.healthValue', {
        value: num(r.world.health, 1), max: num(r.limits.healthMax) })));
    }
    const file = h('dl', { class: 'facts facts-file' },
      fact(t('file.size'), t('bytes', { value: num(state.file.bytes ?? r.bytes) })),
      fact(t('file.sha'), state.file.sha256 || r.sha256, true),
      state.engine ? fact(t('file.engine'), t('file.engineValue', { version: state.engine })) : null,
    );
    return [panelHead(t('overview.title')), facts, file, h('p', { class: 'muted' }, t('overview.next'))];
  }

  // ---------------------------------------------------------------- money

  function moneyItems() {
    const money = state.report?.money;
    return isUnavailable(money) ? [] : money.items || [];
  }

  function moneyCeiling(item) {
    return state.edits.moneyStacks && item.maxStacks ? item.maxStacks : item.max;
  }

  function moneyTarget(item) {
    const edit = state.edits.money.get(item.id);
    if (!edit) return item.value;
    return edit.to === 'max' ? moneyCeiling(item) : edit.value;
  }

  function moneyName(item) {
    return { owner: t(`owner.${item.owner}`), kind: t(`kind.${item.kind}`) };
  }

  function moneyMessages(item) {
    const messages = [];
    const edit = state.edits.money.get(item.id);
    if (!edit) return messages;
    if (edit.to === 'max' && !state.edits.moneyStacks && item.value > item.max) {
      // The bank's max is its BuckMe tier's limit; savings and cash have the game's own limit.
      const key = item.kind === 'bank' ? 'money.wouldLowerBank' : 'money.wouldLower';
      messages.push({ kind: 'warn', text: t(key, { value: num(item.value), max: num(item.max) }) });
    }
    return messages;
  }

  // Spendable maximums are tested. Save Garage's extra stacks are not, and nor is an edit of a bank above its BuckMe
  // tier's limit (the engine empties the rows above the limit, which no PS5 test covers), so the whole tab reads
  // Experimental while either is pending.
  function moneyRisk() {
    const aboveLimitBankEdited = moneyItems().some(item =>
      item.kind === 'bank' && item.aboveLimit && state.edits.money.has(item.id));
    return state.edits.moneyStacks || aboveLimitBankEdited ? 'experimental' : 'tested';
  }

  // Typing doesn't re-render the tab (that would drop focus), so the heading's label is swapped in place.
  function refreshMoneyRisk() {
    document.querySelector('[data-testid="risk-money"]')?.replaceWith(badge(moneyRisk(), 'money'));
  }

  function renderMoney() {
    const money = state.report.money;
    const head = panelHead(t('money.title'), badge(moneyRisk(), 'money'));
    if (isUnavailable(money)) return [head, unavailable()];
    const items = money.items || [];
    clearInvalid('money:');
    revalidateMoney();
    if (!items.length) {
      return [head, h('div', { class: 'empty' },
        h('h3', {}, t('money.emptyTitle')), h('p', {}, t('money.hint')))];
    }
    const tbody = h('tbody');
    const table = h('table', { class: 'table money' },
      h('thead', {}, h('tr', {},
        h('th', { scope: 'col' }, t('money.account')), h('th', { scope: 'col' }, t('money.type')),
        h('th', { scope: 'col', class: 'num' }, t('money.now')), h('th', { scope: 'col', class: 'num' }, t('money.min')),
        h('th', { scope: 'col', class: 'num' }, t('money.max')), h('th', { scope: 'col' }, t('money.new')),
        h('th', { scope: 'col' }, h('span', { class: 'visually-hidden' }, t('money.toMax'))))),
      tbody);
    for (const item of items) tbody.append(...moneyRow(item));
    const stacks = h('div', { class: 'option' },
      h('label', { class: 'switch-label' },
        h('input', { type: 'checkbox', role: 'switch', id: 'money-stacks', checked: state.edits.moneyStacks,
          onchange: event => {
          state.edits.moneyStacks = event.target.checked;
          revalidateMoney();
          render();
        } }),
        h('span', {}, t('money.stacks'))),
      badge('experimental', 'moneyStacks'),
      h('p', { class: 'small muted option-hint' }, t('money.stacksHint')));
    const allToMax = h('button', { class: 'button', type: 'button', id: 'money-all-max', onclick: () => {
      for (const item of items) setMoney(item, { to: 'max' });
      render();
    } }, t('money.allToMax'));
    return [head,
      h('p', { class: 'hint' }, t('money.hint')),
      h('p', { class: 'small muted' }, t('money.maxHint')),
      h('div', { class: 'table-wrap' }, table),
      h('div', { class: 'row-actions' }, allToMax),
      stacks];
  }

  function moneyRow(item) {
    const name = moneyName(item);
    const edit = state.edits.money.get(item.id);
    const invalid = state.invalid.has(`money:${item.id}`);
    const notes = moneyNotes(item);
    const noteId = `money-note-${cssId(item.id)}`;
    const input = h('input', {
      class: `input data${invalid ? ' is-invalid' : ''}`, type: 'number', inputmode: 'numeric', step: '1',
      min: item.min ?? 0, max: moneyCeiling(item), value: String(moneyTarget(item)),
      'aria-label': t('money.newLabel', name), 'aria-invalid': invalid ? 'true' : null,
      'aria-describedby': notes.length ? `money-msg-${cssId(item.id)} ${noteId}` : `money-msg-${cssId(item.id)}`,
    });
    const message = h('div', { class: 'cell-messages', id: `money-msg-${cssId(item.id)}` });
    const showMessages = () => {
      message.replaceChildren();
      if (state.invalid.has(`money:${item.id}`)) {
        message.append(h('p', { class: 'field-error' },
          t('money.range', { min: num(item.min ?? 0), max: num(moneyCeiling(item)) })));
      }
      for (const m of moneyMessages(item)) message.append(h('p', { class: `field-${m.kind}` }, m.text));
    };
    input.addEventListener('input', () => {
      const raw = input.value.trim();
      const value = Number(raw);
      // The listed amount is no change, even for a bank above its tier's limit, so it is never out of range.
      const same = raw !== '' && value === item.value;
      const ok = same
        || (raw !== '' && Number.isInteger(value) && value >= (item.min ?? 0) && value <= moneyCeiling(item));
      setInvalid(`money:${item.id}`, !ok);
      input.classList.toggle('is-invalid', !ok);
      input.setAttribute('aria-invalid', String(!ok));
      if (!ok || same) state.edits.money.delete(item.id);
      else state.edits.money.set(item.id, { value });
      showMessages();
      refreshMoneyRisk();
      renderSaveBar();
    });
    showMessages();
    const row = h('tr', { class: edit ? 'is-changed' : null },
      h('th', { scope: 'row' }, name.owner),
      h('td', {}, name.kind),
      h('td', { class: 'num data' }, num(item.value)),
      h('td', { class: 'num data' }, num(item.min ?? 0)),
      h('td', { class: 'num data' }, num(item.max),
        state.edits.moneyStacks && item.maxStacks
          ? h('div', { class: 'small muted' }, t('money.stacksMax', { max: num(item.maxStacks) })) : null),
      h('td', { class: 'cell-input' }, input, message),
      h('td', {}, h('button', {
        class: 'button button-small', type: 'button', 'aria-label': t('money.toMaxLabel', name),
        onclick: () => { setMoney(item, { to: 'max' }); render(); },
      }, t('money.toMax'))),
    );
    if (!notes.length) return [row];
    row.classList.add('has-note');
    return [row, h('tr', { class: `money-note${edit ? ' is-changed' : ''}` },
      h('td', { colspan: '7', id: noteId }, notes))];
  }

  // The bank's BuckMe tier, and a balance the engine reads above that tier's limit (shown unclamped).
  function moneyNotes(item) {
    const notes = [];
    if (item.tier) {
      notes.push(h('p', { class: 'small muted' }, t('money.tier', { tier: t(`tier.${item.tier}`) })));
    }
    if (item.kind === 'bank' && item.aboveLimit) {
      // With extra stacks on, a new amount can stay above the limit, so the "back within the limit" line goes.
      const text = t('money.aboveLimit', { max: num(item.max) });
      notes.push(h('p', { class: 'small field-warn' },
        state.edits.moneyStacks ? text : `${text} ${t('money.aboveLimitFix')}`));
    }
    return notes;
  }

  function setMoney(item, edit) {
    setInvalid(`money:${item.id}`, false);
    if (edit.to === 'max' && moneyCeiling(item) === item.value) state.edits.money.delete(item.id);
    else state.edits.money.set(item.id, edit);
  }

  function revalidateMoney() {
    for (const item of moneyItems()) {
      const edit = state.edits.money.get(item.id);
      if (edit && 'value' in edit) setInvalid(`money:${item.id}`, edit.value > moneyCeiling(item));
    }
  }

  const cssId = value => String(value).replace(/[^A-Za-z0-9_-]/g, '_');

  // ---------------------------------------------------------------- cheats

  function renderCheats() {
    const cheats = state.report.cheats;
    const head = panelHead(t('cheats.title'), badge('experimental', 'cheats'));
    if (isUnavailable(cheats)) return [head, unavailable()];
    const e = state.edits;
    const all = h('button', {
      class: `button ${e.cheatsAll ? 'button-primary' : ''}`, type: 'button', id: 'cheats-all',
      'aria-pressed': String(e.cheatsAll),
      onclick: () => { e.cheatsAll = !e.cheatsAll; cheatsChanged(); },
    }, t('cheats.all'));
    const list = h('ul', { class: 'cheat-list', 'aria-label': t('cheats.listLabel') });
    for (const cheat of cheats.entries || []) {
      const done = cheat.unlocked;
      const checked = done || e.cheatsAll || e.cheatPicks.has(cheat.id);
      list.append(h('li', { class: done ? 'is-done' : null }, h('label', {},
        h('input', { type: 'checkbox', id: `cheat-${cssId(cheat.id)}`, checked, disabled: done || e.cheatsAll,
          onchange: event => {
            if (event.target.checked) e.cheatPicks.add(cheat.id); else e.cheatPicks.delete(cheat.id);
            cheatsChanged();
          } }),
        h('span', { class: 'cheat-name' }, cheat.name || cheat.id),
        h('span', { class: 'small muted' }, done ? t('cheats.unlocked') : (cheat.condition || '')))));
    }
    // On its own the flag changes nothing the player can use, so it waits until a cheat is picked.
    const anyCheat = cheatsPicked();
    const beforeEnding = h('div', { class: 'option' },
      h('label', { class: 'switch-label' },
        h('input', { type: 'checkbox', role: 'switch', id: 'cheats-before-ending', checked: anyCheat && e.beforeEnding,
          disabled: !anyCheat, 'aria-describedby': 'cheats-before-ending-hint', onchange: event => {
            e.beforeEnding = event.target.checked;
            renderSaveBar();
          } }),
        h('span', {}, t('cheats.beforeEnding'))),
      h('div', { class: 'option-hint', id: 'cheats-before-ending-hint' },
        h('p', { class: 'small muted' }, t('cheats.beforeEndingHint')),
        anyCheat ? null : h('p', { class: 'small' }, t('cheats.beforeEndingNeedsCheat'))));
    return [head,
      h('p', { class: 'lede' }, t('cheats.count', { unlocked: cheats.unlocked, known: cheats.known })),
      h('p', { class: 'muted' }, t('cheats.hint')),
      h('div', { class: 'row-actions' }, all, e.cheatsAll ? h('span', { class: 'small' }, t('cheats.allOn')) : null),
      beforeEnding,
      list];
  }

  const cheatsPicked = () => state.edits.cheatsAll || state.edits.cheatPicks.size > 0;

  function cheatsChanged() {
    if (!cheatsPicked()) state.edits.beforeEnding = false;
    render();
  }

  // ---------------------------------------------------------------- characters

  function playerName(who) { return t(`owner.${who}`); }

  function characterCard(who) {
    const r = state.report;
    const rows = [];
    const caps = isUnavailable(r.capacities) ? null : r.capacities.characters?.find(c => c.key === who)?.capacities;
    const reading = isUnavailable(r.levels) ? null : r.levels.characters?.find(c => c.key === who);
    const levels = reading?.levels;
    const player = isUnavailable(r.players) ? null : r.players[who];
    rows.push(h('h4', {}, t('characters.capacities')));
    if (caps) {
      for (const key of CAPACITIES) {
        if (!caps[key]) continue;
        const max = caps[key].max ?? r.capacities.max;
        rows.push(meter(t(`capacity.${key}`), caps[key].value, max));
      }
    } else rows.push(h('p', { class: 'small muted' }, t('unavailable')));
    rows.push(h('h4', {}, t('characters.levels')));
    if (levels && Object.keys(levels).length) {
      for (const key of LEVELS) {
        if (levels[key]) rows.push(meter(t(`level.${key}`), levels[key].value, levels[key].max));
      }
    } else rows.push(h('p', { class: 'small muted' }, t('unavailable')));
    if (outOfStep(reading)) rows.push(h('p', { class: 'small field-warn' }, t('characters.stuckWarning')));
    const skills = player?.skills;
    const dl = h('dl', { class: 'facts facts-tight' },
      fact(t('characters.skills'), skills?.length ? num(Math.min(...skills)) : '—'),
      fact(t('characters.profileNow'), player && player.profile !== null ? num(player.profile, 2) : '—'));
    return h('section', { class: 'card', 'aria-label': playerName(who) },
      h('h3', {}, playerName(who)), dl, ...rows);
  }

  // A strength above the character's top level (Save Lab 1.0 wrote Jason's as 4), or a body value out of step with it.
  function outOfStep(reading) {
    return Object.values(reading?.levels || {}).some(level => level?.stuck === true)
      || (reading?.body?.problems || []).some(problem => BODY_REPAIRED.includes(problem));
  }

  function meter(label, value, max) {
    return h('div', { class: 'meter' },
      h('span', { class: 'meter-label' }, label),
      h('progress', { value: String(value), max: String(max), 'aria-label': label }),
      h('span', { class: 'meter-value data' }, t('value.of', { value: num(value, 1), max: num(max) })));
  }

  function editRow(id, title, hint, control, risk = 'experimental') {
    return h('div', { class: 'edit-row' },
      h('div', { class: 'edit-text' },
        h('div', { class: 'edit-title' }, h('span', {}, title), badge(risk, id)),
        hint ? h('p', { class: 'small muted' }, hint) : null),
      h('div', { class: 'edit-control' }, control));
  }

  function numberField({ id, label, value, min, max, step, onvalue, error }) {
    const message = h('p', { class: 'field-error', hidden: !state.invalid.has(id) }, error);
    const input = h('input', {
      class: `input data${state.invalid.has(id) ? ' is-invalid' : ''}`, type: 'number', step, min, max,
      value: value === null || value === undefined ? '' : String(value), 'aria-label': label,
    });
    input.addEventListener('input', () => {
      const raw = input.value.trim();
      const v = Number(raw);
      const ok = raw !== '' && Number.isFinite(v) && v >= min && v <= max;
      setInvalid(id, raw !== '' && !ok);
      input.classList.toggle('is-invalid', raw !== '' && !ok);
      message.hidden = raw === '' || ok;
      onvalue(ok ? v : null);
      renderSaveBar();
    });
    return h('div', { class: 'field' }, input, message);
  }

  function renderCharacters() {
    clearInvalid('profile:', 'health');
    const r = state.report;
    const e = state.edits;
    const head = panelHead(t('characters.title'));
    const profile = { min: r.limits.profileMin, max: r.limits.profileMax };
    const cards = h('div', { class: 'cards' }, ...PLAYERS.map(characterCard));
    const edits = [];
    if (!maxAttributesReadable(r)) e.maxAttributes = false;
    edits.push(editRow('maxAttributes', t('characters.maxAttributes'), t('characters.maxAttributesHint'),
      maxAttributesReadable(r)
        ? h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: e.maxAttributes,
          'aria-label': t('characters.maxAttributes'), onchange: event => {
            e.maxAttributes = event.target.checked; renderSaveBar();
          } }))
        : unavailable()));
    for (const who of PLAYERS) if (!profileReadable(r, who)) delete e.profiles[who];
    const readableProfiles = PLAYERS.filter(who => profileReadable(r, who));
    const profileFields = !readableProfiles.length ? unavailable() : h('div', { class: 'profile-fields' },
      ...PLAYERS.map(who => {
        if (!readableProfiles.includes(who)) {
          return h('div', { class: 'profile-field' }, h('span', { class: 'profile-who' }, playerName(who)),
            h('span', { class: 'small muted', 'data-testid': `profile-unavailable-${who}` }, t('unavailable')));
        }
        const now = r.players[who].profile;
        const field = numberField({
          id: `profile:${who}`, label: t('characters.profileLabel', { who: playerName(who) }),
          value: who in e.profiles ? e.profiles[who] : (now === null || now === undefined ? '' : Number(now.toFixed(2))),
          min: profile.min, max: profile.max, step: 'any',
          error: t('characters.profileRange', { min: num(profile.min), max: num(profile.max, 2) }),
          onvalue: v => {
            if (v === null || (now !== null && now !== undefined && Math.fround(v) === Math.fround(now))) delete e.profiles[who];
            else e.profiles[who] = v;
          },
        });
        const preset = h('button', { class: 'button button-small', type: 'button',
          'aria-label': t('characters.presetLabel', { who: playerName(who) }), onclick: () => {
            const input = field.querySelector('input');
            input.value = String(PROFILE_CLEAN);
            input.dispatchEvent(new Event('input'));
          } }, t('characters.preset'));
        return h('div', { class: 'profile-field' },
          h('span', { class: 'profile-who' }, playerName(who)), field, preset,
          now !== null && now !== undefined
            ? h('span', { class: 'small muted' }, t('characters.profileNowValue', { value: num(now, 2) })) : null);
      }));
    edits.push(editRow('profiles', t('characters.profile'),
      t('characters.profileHint', { min: num(profile.min), max: num(profile.max, 2) }), profileFields));
    if (isUnavailable(r.world)) {
      edits.push(editRow('health', t('characters.health'), null, unavailable()));
      edits.push(editRow('fullArmour', t('characters.armour'), null, unavailable()));
    } else {
      const max = r.limits.healthMax;
      edits.push(editRow('health', t('characters.health'),
        t('characters.healthHint', { max: num(max), value: num(r.world.health, 1) }),
        numberField({ id: 'health', label: t('characters.health'), value: e.health ?? '', min: 1, max, step: 'any',
          error: t('characters.healthRange', { max: num(max) }), onvalue: v => { e.health = v; } })));
      edits.push(editRow('fullArmour', t('characters.armour'),
        t('characters.armourHint', { value: num(r.world.armour, 1), max: num(r.world.armourMax, 1) }),
        h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: e.fullArmour,
          'aria-label': t('characters.armour'), onchange: event => {
            e.fullArmour = event.target.checked; renderSaveBar();
          } }))));
    }
    return [head, cards, h('h3', { class: 'section-title' }, t('characters.edits')), h('div', { class: 'edits' }, ...edits)];
  }

  // ---------------------------------------------------------------- outfits

  // The characters whose saved outfits the engine can read (no problem, a room), in the report's order.
  function outfitCharacters() {
    const section = state.report?.outfits;
    if (isUnavailable(section)) return [];
    return (section.characters || []).filter(c => PLAYERS.includes(c.key) && !c.problem && c.room);
  }

  // An outfit as the game names it, with its variant's words, as the service's preview does (outfits.display_name).
  const outfitName = outfit => (outfit.variant ? `${outfit.name} (${outfit.variant.replace(/_/g, ' ')})` : outfit.name);

  // How many outfits fit once the ticked slots are cleared: the service's rule (outfits.room_for). A Remove frees a
  // slot and a place of the limit, so an outfit with no room becomes addable as a replace.
  function outfitRoom(character, cleared) {
    const room = character.room;
    return Math.max(0, Math.min(room.empty + cleared, room.limit - room.inUse + cleared));
  }

  const isTrulyEmpty = slot => slot.empty && !slot.leftover;

  // The ticked adds in the catalogue's order and the ticked clears in the save's order, with the slot each add goes
  // into, placed as the service places them (outfits.placement): the truly empty slots in the save's order, then the
  // slots the game emptied, then the slots this edit clears.
  function outfitChoice(character) {
    const edit = state.edits.outfits[character.key];
    const adds = character.outfits.filter(outfit => edit.add.has(outfit.id)).map(outfit => outfit.id);
    const clears = character.slots.filter(slot => edit.clear.has(slot.slot));
    const targets = [
      ...character.slots.filter(isTrulyEmpty),
      ...character.slots.filter(slot => slot.leftover),
      ...clears,
    ];
    return { adds, clears: clears.map(slot => slot.slot), place: new Map(adds.map((id, i) => [id, targets[i]])) };
  }

  // An add into a truly empty slot is tested on a PS5; one into a slot the game emptied, or a replace, is not.
  const placeRisk = slot => (slot && isTrulyEmpty(slot) ? 'tested' : 'experimental');

  // The service's rule (outfits.risk): Tested only when every add goes into a truly empty slot and nothing is cleared.
  function outfitsRisk() {
    const risky = outfitCharacters().some(character => {
      const choice = outfitChoice(character);
      return choice.clears.length > 0 || [...choice.place.values()].some(slot => placeRisk(slot) !== 'tested');
    });
    return risky ? 'experimental' : 'tested';
  }

  // {who: {add, clear}} for each character with a ticked add or Remove; Save Lab's service picks every slot itself.
  function outfitsPlan() {
    const plan = {};
    for (const character of outfitCharacters()) {
      const { adds, clears } = outfitChoice(character);
      if (adds.length || clears.length) plan[character.key] = { add: adds, clear: clears };
    }
    return plan;
  }

  // Unticking a Remove can leave more adds than room: the last ones, in the catalogue's order, are unticked.
  function fitOutfitAdds(character) {
    const edit = state.edits.outfits[character.key];
    for (const id of outfitChoice(character).adds.slice(outfitRoom(character, edit.clear.size))) edit.add.delete(id);
  }

  function placeText(slot) {
    if (isTrulyEmpty(slot)) return t('outfits.goesInto', { number: slot.number });
    if (slot.leftover) return t('outfits.goesIntoLeftover', { number: slot.number });
    return t('outfits.replaces', { number: slot.number });
  }

  // What a slot holds, as the preview says it (changes.slot_text).
  function slotName(slot, offered) {
    if (slot.leftover) return t('outfits.leftover');
    if (slot.empty) return t('outfits.empty');
    if (offered.has(slot.outfit)) return outfitName(offered.get(slot.outfit));
    if (slot.name === OUTFIT_DEFAULT_NAME) return t('outfits.defaultName');
    return slot.name || t('outfits.saved');
  }

  function outfitItem(character, outfit, choice, room) {
    const edit = state.edits.outfits[character.key];
    const id = `outfit-add-${character.key}-${cssId(outfit.id)}`;
    const held = outfit.state === OUTFIT_HAS;
    const blocked = outfit.state === OUTFIT_CHANGES_UNLOCKS;
    const ticked = !held && !blocked && edit.add.has(outfit.id);
    const full = !held && !blocked && !ticked && choice.adds.length >= room;
    const slot = ticked ? choice.place.get(outfit.id) : null;
    let note = null;
    if (held) note = t('outfits.has');
    else if (blocked) note = t('outfits.changesUnlocks');
    else if (full) note = t('outfits.noRoom');
    else if (slot) note = placeText(slot);
    const box = h('input', {
      type: 'checkbox', id, checked: held || ticked, disabled: held || blocked || full,
      'aria-describedby': note ? `${id}-note` : null,
      onchange: event => {
        if (event.target.checked) edit.add.add(outfit.id); else edit.add.delete(outfit.id);
        render();
      },
    });
    return h('li', { class: held || blocked || full ? 'is-off' : null },
      h('label', {}, box, h('span', {}, outfitName(outfit))),
      slot ? badge(placeRisk(slot), `outfit-${cssId(outfit.id)}`) : null,
      note ? h('span', { class: 'small muted', id: `${id}-note` }, note) : null);
  }

  function slotItem(character, slot, choice, offered) {
    const who = character.key;
    const edit = state.edits.outfits[who];
    const name = slotName(slot, offered);
    const incoming = [...choice.place].find(([, target]) => target === slot)?.[0];
    const cleared = edit.clear.has(slot.slot);
    let control = null;
    if (slot.worn) {
      control = h('span', { class: 'small muted' }, t('outfits.worn'));
    } else if (slot.removable) {
      control = h('label', { class: 'outfit-remove' },
        h('input', { type: 'checkbox', id: `outfit-clear-${who}-${cssId(slot.slot)}`, checked: cleared,
          'aria-label': t('outfits.removeLabel', { number: slot.number, who: playerName(who), name }),
          onchange: event => {
            if (event.target.checked) edit.clear.add(slot.slot);
            else { edit.clear.delete(slot.slot); fitOutfitAdds(character); }
            render();
          } }),
        h('span', {}, t('outfits.remove')));
    }
    return h('li', { class: cleared || incoming ? 'is-changed' : null },
      h('span', { class: 'outfit-slot-number small muted data' }, t('outfits.slotNumber', { number: slot.number })),
      h('span', { class: `outfit-slot-name${slot.empty ? ' muted' : ''}` }, name,
        incoming ? h('span', { class: 'small' }, t('outfits.incoming', { name: outfitName(offered.get(incoming)) }))
          : null),
      control);
  }

  function outfitCard(character) {
    const who = character.key;
    const title = h('h3', {}, playerName(who));
    if (character.problem || !character.room) {
      return h('section', { class: 'card', 'aria-label': playerName(who) }, title, unavailable());
    }
    const choice = outfitChoice(character);
    const room = outfitRoom(character, choice.clears.length);
    const offered = new Map(character.outfits.map(outfit => [outfit.id, outfit]));
    const roomLine = [t('outfits.room', { free: num(character.room.free), limit: num(character.room.limit) }),
      character.room.leftovers > 0 ? t('outfits.leftovers', { n: num(character.room.leftovers) }) : null]
      .filter(Boolean).join(' ');
    const outfits = character.outfits.length
      ? h('ul', { class: 'outfit-list', 'aria-label': t('outfits.offered') },
        ...character.outfits.map(outfit => outfitItem(character, outfit, choice, room)))
      : h('p', { class: 'small muted' }, t('outfits.none'));
    return h('section', { class: 'card', 'aria-label': playerName(who) }, title,
      h('p', { class: 'muted' }, roomLine),
      h('h4', {}, t('outfits.offered')), outfits,
      h('h4', { class: 'outfit-heading' }, h('span', {}, t('outfits.slots')),
        badge('experimental', `outfits-remove-${who}`)),
      h('ul', { class: 'outfit-slots', 'aria-label': t('outfits.slots') },
        ...character.slots.map(slot => slotItem(character, slot, choice, offered))));
  }

  function renderOutfits() {
    const section = state.report.outfits;
    const head = panelHead(t('outfits.title'), badge(outfitsRisk(), 'outfits'));
    if (isUnavailable(section)) return [head, unavailable()];
    const characters = (section.characters || []).filter(character => PLAYERS.includes(character.key));
    return [head,
      h('p', { class: 'hint' }, t('outfits.hint')),
      h('p', { class: 'small muted' }, t('outfits.riskHint')),
      // The names are the game's own English ones; only the Spanish page needs to say so.
      state.lang === 'es' ? h('p', { class: 'small muted' }, t('outfits.namesNote')) : null,
      h('div', { class: 'cards' }, ...characters.map(outfitCard))];
  }

  // ---------------------------------------------------------------- completion

  function completionParts() {
    const completion = state.report?.completion;
    return isUnavailable(completion) ? [] : completion.parts || [];
  }

  let previewTicket = 0;
  async function refreshPreview() {
    const ticket = ++previewTicket;
    const opened = generation;
    // A reply is current only for the latest request on the file that is still open.
    const current = () => ticket === previewTicket && opened === generation;
    const parts = completionParts().map(p => p.key).filter(key => state.edits.parts.has(key));
    if (!parts.length) { state.completionAfter = null; showPreview(); return; }
    try {
      const result = await bridge().call('preview', { plan: { completion: { parts } } });
      if (!current()) return;
      state.completionAfter = result.completionAfter;
    } catch (error) {
      if (!current()) return;
      state.completionAfter = null;
      state.status = errorStatus(error);
      renderSaveBar();
    }
    showPreview();
  }

  function showPreview() {
    const node = document.querySelector('[data-testid="completion-after"]');
    if (node) node.textContent = state.completionAfter === null ? '—' : percent(state.completionAfter);
  }

  function partsChanged() {
    renderSaveBar();
    refreshPreview();
  }

  function renderCompletion() {
    const completion = state.report.completion;
    const head = panelHead(t('completion.title'));
    if (isUnavailable(completion)) return [head, unavailable()];
    const e = state.edits;
    const figures = h('div', { class: 'figures' },
      h('div', { class: 'figure' }, h('span', { class: 'figure-label' }, t('completion.now')),
        h('span', { class: 'figure-value data' }, percent(completion.now))),
      h('span', { class: 'figure-arrow', 'aria-hidden': 'true' }, '→'),
      h('div', { class: 'figure figure-after' }, h('span', { class: 'figure-label' }, t('completion.after')),
        h('span', { class: 'figure-value data', 'data-testid': 'completion-after', 'aria-live': 'polite' },
          state.completionAfter === null ? '—' : percent(state.completionAfter))));
    const list = h('ul', { class: 'parts', 'aria-label': t('completion.parts') });
    for (const part of completion.parts || []) {
      const name = STRINGS.en[`part.${part.key}`] ? t(`part.${part.key}`) : part.key;
      const hintKey = PART_HINTS[part.key];
      const hintId = hintKey ? `part-hint-${cssId(part.key)}` : null;
      const box = h('input', { type: 'checkbox', id: `part-${cssId(part.key)}`, checked: part.available && e.parts.has(part.key),
        'aria-describedby': hintId, disabled: !part.available, onchange: event => {
          if (event.target.checked) e.parts.add(part.key); else e.parts.delete(part.key);
          partsChanged();
        } });
      list.append(h('li', { class: [part.available ? null : 'is-unavailable', hintKey ? 'has-hint' : null].filter(Boolean).join(' ') || null },
        h('label', {}, box, h('span', {}, name)),
        part.available ? badge(part.risk === 'tested' ? 'tested' : 'experimental', `part-${part.key}`)
          : h('span', { class: 'small muted' }, t('unavailable')),
        hintKey ? h('p', { class: 'small muted part-hint', id: hintId }, t(hintKey)) : null));
    }
    const actions = h('div', { class: 'row-actions' },
      h('button', { class: 'button', type: 'button', id: 'completion-tested', onclick: () => {
        e.parts = new Set(completion.parts.filter(p => p.available && p.risk === 'tested').map(p => p.key));
        render(); refreshPreview();
      } }, t('completion.tested')),
      h('button', { class: 'button button-quiet', type: 'button', id: 'completion-clear', onclick: () => {
        e.parts = new Set(); render(); refreshPreview();
      } }, t('completion.clear')));
    const lines = h('dl', { class: 'facts facts-tight' },
      ...(completion.lines || []).map(line => fact(line.label, percent(line.percent))));
    return [head, figures, lines, h('p', { class: 'muted' }, t('completion.hint')), actions, list];
  }

  // ---------------------------------------------------------------- stats

  let searchTimer = null;
  async function loadStats(offset = 0) {
    const query = state.stats.query;
    const opened = generation;
    if (offset) {
      // One more page at a time: Show more waits for it (see moreButton).
      if (state.stats.loadingMore) return;
      state.stats = { ...state.stats, loadingMore: true };
      document.getElementById('stats-more')?.setAttribute('aria-disabled', 'true');
    }
    try {
      const result = await bridge().call('stats', { query, offset, limit: STATS_PAGE });
      if (opened !== generation || query !== state.stats.query) return;
      // A page that no longer follows the rows shown (the list was reloaded meanwhile) would duplicate rows.
      if (offset && offset !== state.stats.rows.length) return;
      state.stats = { query, rows: offset ? [...state.stats.rows, ...result.rows] : result.rows,
        total: result.total, error: null, loaded: true };
    } catch (error) {
      if (opened !== generation || query !== state.stats.query) return;
      state.stats = { ...state.stats, error, failedOffset: offset, loaded: true, loadingMore: false };
    }
    if (state.tab === 'stats') renderStatsBody();
  }

  // aria-disabled rather than disabled while a page loads, so keyboard focus stays on the button.
  function moreButton() {
    return h('button', { class: 'button', type: 'button', id: 'stats-more',
      'aria-disabled': state.stats.loadingMore ? 'true' : null,
      onclick: () => loadStats(state.stats.rows.length) }, t('stats.more'));
  }

  function retryStats() {
    const offset = state.stats.failedOffset || 0;
    state.stats = { ...state.stats, error: null, loaded: offset > 0 };
    renderStatsBody();
    loadStats(offset);
  }

  function renderStats() {
    const stats = state.report.stats;
    const head = panelHead(t('stats.title'));
    if (isUnavailable(stats)) return [head, unavailable()];
    const e = state.edits;
    const search = h('input', { class: 'input', type: 'search', id: 'stats-search', 'aria-label': t('stats.search'),
      placeholder: t('stats.searchPlaceholder'), value: state.stats.query });
    search.addEventListener('input', () => {
      state.stats.query = search.value;
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => loadStats(0), SEARCH_DELAY);
    });
    const advanced = h('div', { class: 'option' },
      h('label', { class: 'switch-label' },
        h('input', { type: 'checkbox', role: 'switch', id: 'stats-advanced', checked: e.advanced, onchange: event => {
          e.advanced = event.target.checked;
          if (!e.advanced) e.stats.clear();
          renderStatsBody();
          renderSaveBar();
        } }),
        h('span', {}, t('stats.advanced'))),
      badge('experimental', 'advanced'),
      h('p', { class: 'small muted option-hint' }, t('stats.advancedHint')));
    if (!state.stats.loaded) loadStats(0);
    return [head,
      h('p', { class: 'muted' }, t('stats.total', { total: num(stats.total ?? 0) })),
      h('label', { class: 'search' }, h('span', { class: 'visually-hidden' }, t('stats.search')), search),
      advanced,
      h('div', { id: 'stats-body' })];
  }

  function renderStatsBody() {
    const holder = document.getElementById('stats-body');
    if (!holder) return;
    const moreFocused = document.activeElement?.id === 'stats-more';
    holder.replaceChildren();
    clearInvalid('stat:');
    // The report said the stats are readable, so a failed call is a real error worth retrying, not "Not available".
    if (state.stats.error) {
      holder.append(h('div', { class: 'notice notice-error', role: 'alert' },
        h('p', {}, errorText(state.stats.error)),
        h('button', { class: 'button button-small', type: 'button', id: 'stats-retry', onclick: retryStats },
          t('stats.retry'))));
      return;
    }
    if (!state.stats.loaded) return;
    if (!state.stats.rows.length) { holder.append(h('p', { class: 'empty' }, t('stats.none'))); return; }
    const tbody = h('tbody');
    for (const row of state.stats.rows) tbody.append(statRow(row));
    holder.append(
      h('div', { class: 'table-wrap' }, h('table', { class: 'table stats' },
        h('thead', {}, h('tr', {},
          h('th', { scope: 'col' }, t('stats.label')), h('th', { scope: 'col' }, t('stats.owner')),
          h('th', { scope: 'col' }, t('stats.type')), h('th', { scope: 'col' }, t('stats.value')))),
        tbody)),
      h('p', { class: 'small muted', id: 'stats-shown', tabindex: '-1' },
        t('stats.shown', { shown: num(state.stats.rows.length), total: num(state.stats.total) })));
    // Element.append would write a skipped button as the text "null".
    if (state.stats.rows.length < state.stats.total) holder.append(moreButton());
    // The rebuilt Show more button takes the focus back; once every row is shown, the "Showing n of n" line does.
    if (moreFocused) (document.getElementById('stats-more') || document.getElementById('stats-shown'))?.focus({ preventScroll: true });
  }

  function statRow(row) {
    const e = state.edits;
    const id = `stat:${row.key}`;
    const current = e.stats.has(row.key) ? e.stats.get(row.key) : row.value;
    let control;
    const message = h('p', { class: 'field-error', hidden: !state.invalid.has(id) },
      t('stats.invalid', { type: t(`type.${row.type}`) }));
    const record = value => {
      if (value === row.value) e.stats.delete(row.key); else e.stats.set(row.key, value);
      renderSaveBar();
    };
    if (row.type === 'bool') {
      control = h('input', { type: 'checkbox', checked: Boolean(current), disabled: !e.advanced, 'aria-label': row.label,
        onchange: event => record(event.target.checked) });
    } else {
      control = h('input', { class: 'input data', type: 'number', step: row.type === 'int' ? '1' : 'any',
        value: String(current), disabled: !e.advanced, 'aria-label': row.label });
      control.addEventListener('input', () => {
        const raw = control.value.trim();
        const v = Number(raw);
        const ok = raw !== '' && Number.isFinite(v) && (row.type !== 'int' || Number.isInteger(v));
        setInvalid(id, !ok);
        control.classList.toggle('is-invalid', !ok);
        message.hidden = ok;
        if (ok) record(v); else { e.stats.delete(row.key); renderSaveBar(); }
      });
    }
    const owner = STRINGS.en[`owner.${row.owner}`] ? t(`owner.${row.owner}`) : row.owner;
    return h('tr', {},
      h('th', { scope: 'row' }, h('span', {}, row.label), h('span', { class: 'small muted data stat-key' }, row.key)),
      h('td', {}, owner), h('td', { class: 'small' }, t(`type.${row.type}`)),
      h('td', { class: 'cell-input' }, control, message));
  }

  // ---------------------------------------------------------------- about

  // A link that opens in the user's browser: the desktop shell's window-open handler checks it against its allowlist.
  // A plain link would navigate the app's own window, which the shell refuses, so nothing would open.
  function externalLink(href, text, props = {}) {
    return h('a', { class: 'link', href, target: '_blank', rel: 'noopener noreferrer', ...props }, text);
  }

  function renderAbout() {
    // No made-up version when hello failed: the version line and the engine sentence are left out.
    const version = state.version && state.engine
      ? h('p', { class: 'about-version data', 'data-testid': 'about-version' },
        t('about.version', { version: state.version, engine: state.engine }))
      : null;
    return [
      panelHead(t('about.title')),
      h('p', { class: 'lede' }, t('about.lede')),
      version,
      h('nav', { class: 'about-links', 'aria-label': t('about.linksTitle') },
        h('ul', { class: 'link-list' },
          h('li', {}, externalLink(LINKS.repo, t('about.github'))),
          h('li', {}, externalLink(LINKS.releases, t('about.updates'))),
          h('li', {}, externalLink(LINKS.report, t('about.report'))),
          h('li', {}, externalLink(LINKS.source, t('about.source')))),
        h('p', { class: 'small muted' }, t('about.linksHint'))),
      h('section', { class: 'about-block about-credit' },
        h('p', { class: 'credit-line' },
          externalLink(LINKS.saveGarage, CREDIT, { lang: 'en' }), ' · ',
          externalLink(LINKS.saveGarageSupport, t('about.support'))),
        h('p', {}, t('about.modified')),
        state.engine ? h('p', {}, t('about.engine', { version: state.engine })) : null),
      h('section', { class: 'about-block' }, h('h3', {}, t('about.creditsTitle')), h('p', {}, t('about.credits'))),
      h('section', { class: 'about-block' }, h('h3', {}, t('about.disclaimerTitle')),
        h('ul', { class: 'plain-list' },
          h('li', {}, t('about.notAffiliated')), h('li', {}, t('about.storyOnly')), h('li', {}, t('about.backup')),
          h('li', {}, t('about.risk')), h('li', {}, t('about.platforms')))),
      h('section', { class: 'about-block' }, h('h3', {}, t('about.licenceTitle')),
        h('p', {}, t('about.licence')), h('p', {}, t('about.saveGarageLicence'))),
    ];
  }

  // ---------------------------------------------------------------- save

  // story.jsav -> story-edited.jsav; a name without an extension gets -edited at the end.
  function suggestedOutput(path) {
    const match = /^(.*[\\/])?([^\\/]+?)(\.[^.\\/]+)?$/.exec(path);
    if (!match || !match[2]) return `${path}-edited`;
    return `${match[1] || ''}${match[2]}-edited${match[3] || ''}`;
  }

  function renderSaveBar() {
    const bar = document.getElementById('savebar');
    if (!bar) return;
    const plan = buildPlan();
    const count = changeCount(plan);
    bar.querySelector('.save-count').textContent =
      count === 0 ? t('save.none') : count === 1 ? t('save.count.one') : t('save.count.other', { count: num(count) });
    const button = bar.querySelector('.save-button');
    button.disabled = state.saving || count === 0;
    const another = document.getElementById('open-another');
    if (another) another.disabled = state.saving;
    button.textContent = state.saving ? t('save.saving') : t('save.button');
    const status = bar.querySelector('.save-status');
    status.className = `save-status${state.status ? ` is-${state.status.kind}` : ''}`;
    status.textContent = state.status ? t(state.status.key, state.status.values) : '';
    renderAfterSave();
  }

  // The after-save panel sits under the status line, never in it: role=status keeps only "Saved to ...". It is rebuilt
  // only when what it shows changes, so a redraw of the save bar doesn't take the focus off its button.
  function renderAfterSave() {
    const holder = document.getElementById('after-save');
    if (!holder) return;
    const after = state.afterSave;
    const key = after ? JSON.stringify([state.lang, after.path, after.error ? errorText(after.error) : null]) : '';
    if (holder.dataset.key === key) return;
    const focused = holder.contains(document.activeElement) ? document.activeElement.id : null;
    holder.dataset.key = key;
    holder.hidden = !after;
    // replaceChildren, like append, would write a skipped (null) part as the text "null".
    holder.replaceChildren(...(after ? afterSaveContent(after).filter(Boolean) : []));
    if (focused) document.getElementById(focused)?.focus({ preventScroll: true });
  }

  function afterSaveContent(after) {
    return [
      h('div', { class: 'after-save-actions' },
        h('button', { class: 'button button-small', type: 'button', id: 'after-save-folder', onclick: showInFolder },
          t('save.showInFolder')),
        externalLink(README_PS5_STEPS[state.lang] || README_PS5_STEPS.en, t('save.nextStep')),
        externalLink(LINKS.worked, t('save.tellUs')),
        h('button', { class: 'button button-quiet button-small after-save-close', type: 'button', id: 'after-save-close',
          onclick: () => { state.afterSave = null; renderSaveBar(); } }, t('save.closePanel'))),
      after.error ? h('p', { class: 'small field-error', role: 'alert' }, errorText(after.error)) : null,
      h('p', { class: 'small muted' }, t('save.star'), ' ', externalLink(LINKS.repo, t('save.starLink'))),
    ];
  }

  async function showInFolder() {
    const after = state.afterSave;
    if (!after) return;
    try {
      await bridge().showInFolder(after.path);
      if (state.afterSave === after) state.afterSave = { path: after.path, error: null };
    } catch (error) {
      if (state.afterSave === after) state.afterSave = { path: after.path, error };
    }
    renderSaveBar();
  }

  async function saveCopy() {
    if (state.saving) return;
    if (state.invalid.size) {
      state.status = statusOf('error', 'error.invalid_values');
      renderSaveBar();
      return;
    }
    const plan = buildPlan();
    if (!changeCount(plan)) return;
    // Set before the dialog opens so a double click can't open a second one.
    state.saving = true;
    state.status = null;
    state.afterSave = null;
    renderSaveBar();
    try {
      const output = await bridge().chooseOutput(suggestedOutput(state.file.path));
      if (!output) {
        state.status = statusOf('info', 'save.cancelled');
        return;
      }
      if (output === state.file.path) {
        state.status = statusOf('error', 'error.same_as_input');
        return;
      }
      const result = await bridge().call('save', { plan, output });
      const written = result.output || output;
      state.status = statusOf('success', 'save.saved', { path: written });
      state.afterSave = { path: written, error: null };
    } catch (error) {
      state.status = errorStatus(error);
    } finally {
      state.saving = false;
      renderSaveBar();
    }
  }

  function saveBar() {
    return h('div', { class: 'savebar', id: 'savebar' },
      h('span', { class: 'save-count' }),
      h('p', { class: 'save-status', role: 'status', 'aria-live': 'polite' }),
      h('button', { class: 'button button-primary save-button', type: 'button', onclick: saveCopy }, t('save.button')),
      h('section', { class: 'after-save', id: 'after-save', 'aria-label': t('save.panel'), hidden: true }));
  }

  // ---------------------------------------------------------------- render

  function translateStatic() {
    for (const node of document.querySelectorAll('[data-i18n]')) node.textContent = t(node.dataset.i18n);
    for (const node of document.querySelectorAll('[data-i18n-aria]')) node.setAttribute('aria-label', t(node.dataset.i18nAria));
    document.getElementById('lang').value = state.lang;
    document.documentElement.lang = state.lang;
  }

  // render() rebuilds the page, so the focused control is found again by its id or, failing that, its aria-label.
  function focusedControl() {
    const active = document.activeElement;
    if (!active || active === document.body || active.id === 'main') return null;
    if (active.id) return { id: active.id };
    const label = active.getAttribute('aria-label');
    return label ? { label } : null;
  }

  function refocus(control) {
    if (!control || document.activeElement?.isConnected && document.activeElement !== document.body) return;
    const node = control.id ? document.getElementById(control.id)
      : document.querySelector(`[aria-label="${CSS.escape(control.label)}"]`);
    node?.focus({ preventScroll: true });
  }

  function render() {
    const focused = focusedControl();
    translateStatic();
    renderFile();
    const main = document.getElementById('main');
    const scroll = main.scrollTop;
    main.replaceChildren();
    if (state.phase !== 'edit') {
      main.append(renderOpen());
      refocus(focused);
      return;
    }
    const panel = h('section', { class: 'panel', id: 'panel', role: 'tabpanel', 'aria-labelledby': `tab-${state.tab}`, tabindex: '0' },
      ...[PANELS[state.tab]()].flat());
    main.append(h('div', { class: 'editor' }, renderTabs(), panel), saveBar());
    main.scrollTop = scroll;
    renderSaveBar();
    if (state.tab === 'stats') renderStatsBody();
    refocus(focused);
  }

  async function boot() {
    const params = new URLSearchParams(location.search);
    if (!window.saveLab && params.get('bridge') === 'fake') await loadFakeBridge();
    document.getElementById('lang').addEventListener('change', event => setLanguage(event.target.value));
    // A file dropped outside the drop zone must not navigate the app away.
    window.addEventListener('dragover', event => event.preventDefault());
    window.addEventListener('drop', event => event.preventDefault());
    render();
    if (!bridge()) return;
    bridge().call('setLanguage', { lang: state.lang }).catch(() => {});
    try {
      const hello = await bridge().call('hello', {});
      state.engine = hello.engine || null;
      state.version = hello.version || null;
    } catch { /* the version is only shown in About and Overview */ }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
