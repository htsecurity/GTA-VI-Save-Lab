// Desktop shell, bundled-Python fetcher and packaging config. Run: node --test tests/desktop.test.mjs
import assert from 'node:assert/strict';
import { execFileSync, spawn, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { EventEmitter } from 'node:events';
import {
  cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, symlinkSync, writeFileSync,
} from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

import {
  BOOTSTRAP, CLOSE_GRACE_MS, REQUIRED_RESOURCES, ServiceClient, WEB_PREFERENCES, bridgeHandler, chosenOutput,
  editorPageUrl, encodeRequest, freeOutputPath, isAllowedNavigation, missingResources, pythonExecutable, pythonPath,
  runtimeTarget, serviceCaller, serviceSpawnSpec, toBridgeError,
} from '../desktop/shell-core.mjs';
import { TARGETS, buildLock, fetchPython, httpDownload } from '../scripts/fetch-python.mjs';
import * as shell from '../desktop/shell-core.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const tempDir = () => realpathSync(mkdtempSync(path.join(tmpdir(), 'save lab ñ ')));

test('python path per platform', () => {
  assert.equal(pythonPath('/R', 'darwin'), '/R/python/bin/python3');
  assert.equal(pythonPath('/R', 'linux'), '/R/python/bin/python3');
  assert.equal(pythonPath('C:\\R', 'win32'), 'C:\\R\\python\\python.exe');
  assert.equal(pythonExecutable('C:\\R\\build\\python\\win-x64', 'win32'), 'C:\\R\\build\\python\\win-x64\\python.exe');
});

test('runtime target per platform and arch, none for unsupported ones', () => {
  assert.equal(runtimeTarget('darwin', 'arm64'), 'mac-arm64');
  assert.equal(runtimeTarget('darwin', 'x64'), 'mac-x64');
  assert.equal(runtimeTarget('win32', 'x64'), 'win-x64');
  assert.equal(runtimeTarget('linux', 'x64'), 'linux-x64');
  assert.equal(runtimeTarget('linux', 'arm64'), null);
  assert.deepEqual([...TARGETS].sort(), ['linux-x64', 'mac-arm64', 'mac-x64', 'win-x64']);
});

test('service is spawned isolated from the resources folder with the vendored engine', () => {
  const spec = serviceSpawnSpec({ resourcesDir: 'C:\\Program Files\\Lab é\\resources', python: 'C:\\py.exe', platform: 'win32', env: { KEEP: '1' } });
  assert.equal(spec.command, 'C:\\py.exe');
  assert.deepEqual(spec.args, ['-I', '-B', '-X', 'utf8', '-c', BOOTSTRAP, 'C:\\Program Files\\Lab é\\resources']);
  assert.equal(spec.options.cwd, 'C:\\Program Files\\Lab é\\resources');
  assert.equal(spec.options.env.SAVE_LAB_ENGINE, 'C:\\Program Files\\Lab é\\resources\\vendor\\save-garage');
  assert.equal(spec.options.env.KEEP, '1');
  assert.equal(spec.options.shell, false);
  assert.equal(BOOTSTRAP, "import sys, runpy; sys.path.insert(0, sys.argv[1]); runpy.run_module('savelab.service', run_name='__main__', alter_sys=True)");
});

test('requests go over the wire as ASCII-only JSON lines', () => {
  const line = encodeRequest(7, 'open', { path: 'C:\\Users\\José\\My Saves\\x 💾' });
  assert.match(line, /^[\x00-\x7f]*\n$/);
  assert.deepEqual(JSON.parse(line), { jsonrpc: '2.0', id: 7, method: 'open', params: { path: 'C:\\Users\\José\\My Saves\\x 💾' } });
});

// A fake service: answers in reverse order, splits every line byte by byte, echoes params and fails on "boom".
const FAKE_SERVICE = `
const { StringDecoder } = require('node:string_decoder');
const dec = new StringDecoder('utf8'); let buf = ''; const pending = [];
const send = (obj) => { const bytes = Buffer.from(JSON.stringify(obj) + '\\n', 'utf8');
  for (const b of bytes) process.stdout.write(Buffer.from([b])); };
process.stdin.on('data', (chunk) => { buf += dec.write(chunk); let i;
  while ((i = buf.indexOf('\\n')) >= 0) { const req = JSON.parse(buf.slice(0, i)); buf = buf.slice(i + 1);
    if (req.method === 'die') process.exit(3);
    if (req.method === 'toomuch') { send({ jsonrpc: '2.0', id: req.id, error: { code: -32000, message: 'Too much', data: { key: 'money_above_max', values: { max: 5, value: 9 } } } }); continue; }
    if (req.method === 'boom') { send({ jsonrpc: '2.0', id: req.id, error: { code: -32000, message: 'No es un JSAV', data: { key: 'jsav_required' } } }); continue; }
    pending.push(req); if (pending.length === 2) { for (const r of pending.reverse()) send({ jsonrpc: '2.0', id: r.id, result: r.params }); pending.length = 0; } } });
`;
const fakeService = () => spawn(process.execPath, ['-e', FAKE_SERVICE], { stdio: ['pipe', 'pipe', 'pipe'] });

test('client matches out-of-order replies and keeps accents split across chunks intact', async () => {
  const client = new ServiceClient(fakeService());
  const winPath = 'C:\\Users\\José\\My Saves\\Lucía ñ 💾';
  const [a, b] = await Promise.all([client.call('open', { path: winPath }), client.call('echo', { n: 2 })]);
  assert.deepEqual(a, { path: winPath });
  assert.deepEqual(b, { n: 2 });
  client.close();
});

test('client turns service errors into bridge errors with the message key', async () => {
  const client = new ServiceClient(fakeService());
  await assert.rejects(client.call('boom'), (err) => err.key === 'jsav_required' && err.code === -32000 && err.message === 'No es un JSAV');
  client.close();
});

test('client rejects pending calls when the service exits', async () => {
  const client = new ServiceClient(fakeService());
  await assert.rejects(client.call('die'), (err) => err.key === 'service_exited');
  await assert.rejects(client.call('hello'), (err) => err.key === 'service_exited');
});

test('bridge errors are plain objects that survive the context bridge', () => {
  const err = toBridgeError(Object.assign(new Error('x'), { key: 'output_exists', code: -32000 }));
  assert.deepEqual(err, { name: 'SaveLabError', message: 'x', key: 'output_exists', code: -32000,
    data: { key: 'output_exists', values: {} } });
  assert.equal(toBridgeError(new Error('y')).key, 'unexpected');
  assert.deepEqual(toBridgeError(new Error('y')).data, { key: 'unexpected', values: {} });
});

test('service errors keep the message id and its values for the UI (error.data.key / error.data.values)', async () => {
  const client = new ServiceClient(fakeService());
  const err = await client.call('toomuch').then(() => null, (e) => e);
  client.close();
  assert.deepEqual(toBridgeError(err).data, { key: 'money_above_max', values: { max: 5, value: 9 } });
});

test('window is isolated and navigation stays inside the local ui folder', () => {
  const prefs = WEB_PREFERENCES('/app/desktop/preload.cjs');
  assert.equal(prefs.contextIsolation, true);
  assert.equal(prefs.nodeIntegration, false);
  assert.equal(prefs.sandbox, true);
  assert.equal(prefs.webSecurity, true);
  const ui = path.join(ROOT, 'ui');
  assert.equal(isAllowedNavigation(pathToFileURL(path.join(ui, 'index.html')).href, ui), true);
  assert.equal(isAllowedNavigation(pathToFileURL(path.join(ROOT, 'save_lab.py')).href, ui), false);
  assert.equal(isAllowedNavigation(pathToFileURL(path.join(ROOT, 'ui-evil', 'index.html')).href, ui), false);
  assert.equal(isAllowedNavigation('https://github.com/NotHGM/save-garage', ui), false);
  assert.equal(isAllowedNavigation('not a url', ui), false);
  assert.equal(isAllowedNavigation(`${pathToFileURL(path.join(ui, 'index.html')).href}?bridge=fake`, ui), true);
});

test('on Windows the ui folder matches whatever the drive letter and path casing', async () => {
  // Chromium writes file: URLs with an uppercase drive letter; resourcesPath keeps the casing the exe was launched with.
  const ui = 'c:\\Users\\me\\resources\\ui';
  const index = 'file:///C:/Users/me/resources/ui/index.html';
  assert.equal(isAllowedNavigation(index, ui, 'win32'), true);
  assert.equal(isAllowedNavigation('file:///C:/USERS/ME/Resources/UI/index.html', ui, 'win32'), true);
  assert.equal(isAllowedNavigation('file:///C:/Users/me/resources/ui-evil/index.html', ui, 'win32'), false);
  assert.equal(isAllowedNavigation('file:///C:/Users/me/resources/save_lab.py', ui, 'win32'), false);
  assert.equal(isAllowedNavigation('file:///D:/Users/me/resources/ui/index.html', ui, 'win32'), false);
  assert.equal(isAllowedNavigation('file://server/share/resources/ui/index.html', ui, 'win32'), false);
  assert.equal(isAllowedNavigation('file:///C:/Program%20Files/Luc%C3%ADa%20Lab/resources/ui/index.html',
    'c:\\Program Files\\Luc\u00eda Lab\\resources\\ui', 'win32'), true);
  const handler = bridgeHandler(ui, async () => 'hello', 'win32');
  assert.deepEqual(await handler({ senderFrame: { url: index } }), { ok: true, result: 'hello' });
  assert.equal((await handler({ senderFrame: { url: 'file:///C:/Users/me/resources/ui-evil/index.html' } })).ok, false);
});

test("the editor page URL passes the sender guard when the app's folder has a '%' in its name", () => {
  for (const [ui, expected] of [['/Users/me/100% done/app/ui', 'file:///Users/me/100%25%20done/app/ui/index.html'],
    ['/Users/me/a%41b/app/ui', 'file:///Users/me/a%2541b/app/ui/index.html']]) {
    const url = editorPageUrl(ui, 'darwin');
    assert.equal(url, expected);
    assert.equal(isAllowedNavigation(url, ui, 'darwin'), true, url);
    // What Electron's loadFile produced: the raw '%' makes the guard refuse the page (the bug this URL avoids).
    assert.equal(isAllowedNavigation(`file://${ui}/index.html`.replaceAll(' ', '%20'), ui, 'darwin'), false);
  }
  const winUi = 'C:\\Users\\me\\100% done\\GTA VI Save Lab\\resources\\ui';
  const winUrl = editorPageUrl(winUi, 'win32');
  assert.equal(winUrl, 'file:///C:/Users/me/100%25%20done/GTA%20VI%20Save%20Lab/resources/ui/index.html');
  assert.equal(isAllowedNavigation(winUrl, winUi, 'win32'), true);
  // main.mjs must not go back to loadFile, which leaves the '%' unescaped.
  assert.doesNotMatch(readFileSync(path.join(ROOT, 'desktop', 'main.mjs'), 'utf8'), /\.loadFile\(/);
});

test('a service that never started is service_unavailable, not a file error', async () => {
  await assert.rejects(serviceCaller(null)('open', { path: '/x' }), (err) => {
    assert.deepEqual(toBridgeError(err).data, { key: 'service_unavailable', values: {} });
    return true;
  });
  const calls = [];
  const relay = serviceCaller({ call: async (method, params) => { calls.push([method, params]); return 'ok'; } });
  assert.equal(await relay('hello'), 'ok');
  assert.deepEqual(calls, [['hello', {}]]);
});

test('the save dialog suggests the first free numbered name when the suggestion exists', () => {
  const taken = (...names) => (file) => names.includes(file);
  assert.equal(freeOutputPath('/Saves/story-edited.jsav', taken(), 'darwin'), '/Saves/story-edited.jsav');
  assert.equal(freeOutputPath('/Saves/story-edited.jsav', taken('/Saves/story-edited.jsav'), 'darwin'),
    '/Saves/story-edited-2.jsav');
  assert.equal(freeOutputPath('/Saves/story-edited.jsav',
    taken('/Saves/story-edited.jsav', '/Saves/story-edited-2.jsav'), 'darwin'), '/Saves/story-edited-3.jsav');
  // No extension, and a folder with dots, spaces and accents: only the file name changes.
  assert.equal(freeOutputPath('/My.Saves/Lucía 1/story-edited', taken('/My.Saves/Lucía 1/story-edited'), 'darwin'),
    '/My.Saves/Lucía 1/story-edited-2');
  const win = 'C:\\Users\\Ñu ño\\Partidas GTA\\story save 1-edited';
  assert.equal(freeOutputPath(win, taken(win), 'win32'), `${win}-2`);
  assert.equal(freeOutputPath('D:\\a.b\\s-edited.jsav', taken('D:\\a.b\\s-edited.jsav'), 'win32'), 'D:\\a.b\\s-edited-2.jsav');
  assert.equal(freeOutputPath(undefined), undefined);
  assert.equal(freeOutputPath(''), undefined);
  assert.equal(freeOutputPath(42), undefined);
  // Every numbered name taken: the suggestion stays as it is (the dialog and output_exists still protect the file).
  assert.equal(freeOutputPath('/s.jsav', () => true, 'darwin'), '/s.jsav');
  // Real files on disk.
  const dir = tempDir();
  const first = path.join(dir, 'story-edited.jsav');
  writeFileSync(first, 'keep me');
  assert.equal(freeOutputPath(first), path.join(dir, 'story-edited-2.jsav'));
});

test('desktop sources are ASCII only (non-ASCII is written as escapes)', () => {
  for (const name of readdirSync(path.join(ROOT, 'desktop'))) {
    const text = readFileSync(path.join(ROOT, 'desktop', name), 'utf8');
    assert.match(text, /^[\x00-\x7f]*$/, name);
  }
});

test('bridge handlers answer only the local editor page', async () => {
  const ui = path.join(ROOT, 'ui');
  const page = { senderFrame: { url: pathToFileURL(path.join(ui, 'index.html')).href } };
  const handler = bridgeHandler(ui, async (a, b) => `${a}+${b}`);
  assert.deepEqual(await handler(page, 1, 2), { ok: true, result: '1+2' });
  for (const event of [{ senderFrame: { url: 'https://example.com/' } }, { senderFrame: null }, {},
    { senderFrame: { url: pathToFileURL(path.join(ROOT, 'save_lab.py')).href } }]) {
    const reply = await handler(event, 1, 2);
    assert.equal(reply.ok, false);
    assert.equal(reply.error.data.key, 'untrusted_sender');
  }
  const failing = bridgeHandler(ui, async () => { throw Object.assign(new Error('x'), { key: 'output_exists' }); });
  assert.deepEqual((await failing(page)).error.data, { key: 'output_exists', values: {} });
});

test('an output path that already exists is refused after the save dialog', () => {
  const dir = tempDir();
  const taken = path.join(dir, 'Lucía story-edited.jsav');
  writeFileSync(taken, 'keep me');
  assert.throws(() => chosenOutput({ canceled: false, filePath: taken }),
    (err) => toBridgeError(err).data.key === 'output_exists');
  assert.equal(readFileSync(taken, 'utf8'), 'keep me');
  const fresh = path.join(dir, 'Lucía story-edited 2.jsav');
  assert.equal(chosenOutput({ canceled: false, filePath: fresh }), fresh);
  assert.equal(chosenOutput({ canceled: true, filePath: fresh }), null);
  assert.equal(chosenOutput({ canceled: false, filePath: '' }), null);
});

test('--smoke checks the editor page and the Save Garage NOTICE are in the resources', () => {
  assert.deepEqual(REQUIRED_RESOURCES, ['ui/index.html', 'vendor/save-garage/NOTICE']);
  assert.deepEqual(missingResources(ROOT), []);
  const empty = path.join(tempDir(), 'resources é');
  mkdirSync(path.join(empty, 'ui'), { recursive: true });
  writeFileSync(path.join(empty, 'ui', 'index.html'), '');
  assert.deepEqual(missingResources(empty), [path.join(empty, 'vendor', 'save-garage', 'NOTICE')]);
});

test('--smoke engine check passes only when open refuses a non-save with jsav_required', async () => {
  const opened = [];
  const refusing = (key) => async (method, params) => {
    opened.push([method, params]);
    throw new shell.ServiceError('refused', key, null);
  };
  await shell.checkEngineLoads(refusing('jsav_required'), '/tmp/not a save.txt');
  assert.deepEqual(opened, [['open', { path: '/tmp/not a save.txt' }]]);
  await assert.rejects(shell.checkEngineLoads(refusing('engine_process'), 'x'), /engine_process/);
  await assert.rejects(shell.checkEngineLoads(refusing(undefined), 'x'), /jsav_required/);
  await assert.rejects(shell.checkEngineLoads(async () => ({ name: 'x' }), 'x'), /not a save/);
  assert.ok(!shell.SMOKE_NOT_A_SAVE.startsWith('JSAV'));
});

// Needs the bundled Python (node scripts/fetch-python.mjs <target>); CI runs it on the packaged app instead.
const devPython = runtimeTarget(process.platform, process.arch)
  && pythonExecutable(path.join(ROOT, 'build', 'python', runtimeTarget(process.platform, process.arch)), process.platform);
const smokeSkip = !devPython || !existsSync(devPython) ? 'no bundled Python in build/python'
  : process.platform === 'linux' && !process.env.DISPLAY ? 'no display' : false;

test('--smoke loads the editor page and calls hello through window.saveLab', { skip: smokeSkip, timeout: 60_000 }, () => {
  const electron = createRequire(import.meta.url)('electron');
  const run = spawnSync(electron, ['.', '--smoke'], { cwd: ROOT, encoding: 'utf8', timeout: 45_000 });
  assert.equal(run.status, 0, `${run.stdout}\n${run.stderr}`);
  const bridge = run.stdout.split('\n').find((line) => line.startsWith('smoke: bridge hello '));
  assert.ok(bridge, run.stdout);
  assert.equal(typeof JSON.parse(bridge.slice('smoke: bridge hello '.length)).version, 'string');
  assert.ok(run.stdout.split('\n').includes('smoke: engine ok'), run.stdout);
});

// The app run from folders whose names contain '%': copies of desktop/, ui/ and package.json (main.mjs resolves its
// folder from its real path), the rest linked back to the repo.
test("--smoke works when the app's folder has a '%' in its name", { skip: smokeSkip, timeout: 120_000 }, () => {
  const electron = createRequire(import.meta.url)('electron');
  for (const name of ['100% done', 'a%41b']) {
    const app = path.join(tempDir(), name, 'app');
    mkdirSync(path.join(app, 'build', 'python'), { recursive: true });
    for (const item of ['desktop', 'ui', 'package.json']) cpSync(path.join(ROOT, item), path.join(app, item), { recursive: true });
    for (const item of ['savelab', 'vendor', 'engine_loader.py', 'engine-sha256.json', 'lab_messages.py']) {
      symlinkSync(path.join(ROOT, item), path.join(app, item));
    }
    const target = runtimeTarget(process.platform, process.arch);
    symlinkSync(path.join(ROOT, 'build', 'python', target), path.join(app, 'build', 'python', target), 'junction');
    const run = spawnSync(electron, [app, '--smoke'], { encoding: 'utf8', timeout: 45_000 });
    assert.equal(run.status, 0, `${name}: ${run.stdout}\n${run.stderr}`);
    assert.ok(run.stdout.includes('smoke: bridge hello '), `${name}: ${run.stdout}`);
    assert.ok(run.stdout.split('\n').includes('smoke: engine ok'), `${name}: ${run.stdout}`);
  }
});

// A stand-in child process whose events the test fires in a chosen order.
function fakeChild() {
  const child = new EventEmitter();
  child.stdout = new EventEmitter();
  child.stderr = new EventEmitter();
  child.stdin = Object.assign(new EventEmitter(), {
    lines: [], ended: false, write(line) { this.lines.push(line); return true; }, end() { this.ended = true; },
  });
  child.kills = 0;
  child.kill = () => { child.kills += 1; return true; };
  return child;
}

const lastId = (child) => JSON.parse(child.stdin.lines.at(-1)).id;

test('a reply written just before the service exits still arrives (fail on close, not exit)', async () => {
  const child = fakeChild();
  const client = new ServiceClient(child);
  const reply = client.call('save', { output: 'D:\\Partidas\\x' });
  child.emit('exit', 0, null);
  child.stdout.emit('data', Buffer.from(`${JSON.stringify({ jsonrpc: '2.0', id: lastId(child), result: { ok: 1 } })}\n`));
  child.emit('close', 0, null);
  assert.deepEqual(await reply, { ok: 1 });
});

test('the stderr tail written as the service dies is in the error', async () => {
  const child = fakeChild();
  const client = new ServiceClient(child);
  const reply = client.call('open', {});
  child.emit('exit', 1, null);
  child.stderr.emit('data', Buffer.from('Traceback: boom\n'));
  child.emit('close', 1, null);
  await assert.rejects(reply, (err) => err.key === 'service_exited' && /exit code 1/.test(err.message) && /boom/.test(err.message));
});

test('close() ends stdin and lets the service finish before killing it', async () => {
  const child = fakeChild();
  const client = new ServiceClient(child);
  const closing = client.close({ graceMs: 1000 });
  assert.equal(child.stdin.ended, true);
  assert.equal(child.kills, 0);
  child.emit('exit', 0, null);
  child.emit('close', 0, null);
  await closing;
  assert.equal(child.kills, 0);
});

test('close() kills a service that does not exit within the grace period', async () => {
  const child = fakeChild();
  const client = new ServiceClient(child);
  await client.close({ graceMs: 20 });
  assert.equal(child.stdin.ended, true);
  assert.equal(child.kills, 1);
});

test('close() waits 3 s by default and kills nothing before that', async (t) => {
  assert.equal(CLOSE_GRACE_MS, 3000);
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const child = fakeChild();
  const client = new ServiceClient(child);
  const closing = client.close();
  assert.equal(child.stdin.ended, true);
  t.mock.timers.tick(CLOSE_GRACE_MS - 1);
  assert.equal(child.kills, 0);
  t.mock.timers.tick(1);
  assert.equal(child.kills, 1);
  await closing;
});

test('close() kills nothing when the service exits within the default grace period', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const child = fakeChild();
  const client = new ServiceClient(child);
  const closing = client.close();
  t.mock.timers.tick(CLOSE_GRACE_MS - 1);
  child.emit('exit', 0, null);
  child.emit('close', 0, null);
  await closing;
  t.mock.timers.tick(10_000);
  assert.equal(child.kills, 0);
});

function findPython() {
  for (const candidate of process.platform === 'win32' ? ['python', 'py'] : ['python3', 'python']) {
    if (spawnSync(candidate, ['--version']).status === 0) return candidate;
  }
  return null;
}

test('bootstrap runs savelab.service from a resources folder with spaces and accents', { skip: !findPython() && 'no Python' }, async () => {
  const resources = path.join(tempDir(), 'Program Files', 'GTA VI Save Lab é');
  mkdirSync(path.join(resources, 'savelab'), { recursive: true });
  writeFileSync(path.join(resources, 'savelab', '__init__.py'), '');
  writeFileSync(path.join(resources, 'savelab', 'service.py'), [
    'import json, os, sys',
    'for line in sys.stdin.buffer:',
    '    req = json.loads(line)',
    "    res = {'cwd': os.getcwd(), 'engine': os.environ['SAVE_LAB_ENGINE'], 'main': __name__, 'path': req['params']['path']}",
    "    sys.stdout.buffer.write((json.dumps({'jsonrpc': '2.0', 'id': req['id'], 'result': res}) + '\\n').encode())",
    '    sys.stdout.buffer.flush()',
  ].join('\n'));
  const spec = serviceSpawnSpec({ resourcesDir: resources, python: findPython(), platform: process.platform, env: process.env });
  const client = new ServiceClient(spawn(spec.command, spec.args, { ...spec.options, stdio: ['pipe', 'pipe', 'pipe'] }));
  const res = await client.call('open', { path: 'D:\\Partidas\\Lucía 1\\JSAV' });
  client.close();
  assert.equal(path.resolve(res.cwd), path.resolve(resources));
  assert.equal(res.engine, path.join(resources, 'vendor', 'save-garage'));
  assert.equal(res.main, '__main__');
  assert.equal(res.path, 'D:\\Partidas\\Lucía 1\\JSAV');
  // The installed app is read-only and, on macOS, sealed by its signature: imports must not write bytecode there.
  const pycache = readdirSync(resources, { recursive: true }).filter((entry) => entry.split(/[\\/]/).includes('__pycache__'));
  assert.deepEqual(pycache, []);
});

// --- fetch-python -------------------------------------------------------------------------------------------------

function fakeRelease() {
  const dir = tempDir();
  const payload = path.join(dir, 'payload');
  mkdirSync(path.join(payload, 'python', 'bin'), { recursive: true });
  writeFileSync(path.join(payload, 'python', 'bin', 'python3'), '#!/bin/sh\n');
  const archiveName = 'cpython-3.12.16+20261124-aarch64-apple-darwin-install_only.tar.gz';
  execFileSync('tar', ['-czf', path.join('..', archiveName), 'python'], { cwd: payload });
  const archive = path.join(dir, archiveName);
  const sha256 = createHash('sha256').update(readFileSync(archive)).digest('hex');
  const sums = path.join(dir, 'SHA256SUMS');
  writeFileSync(sums, `${'0'.repeat(64)}  cpython-3.12.16+20261124-x86_64-apple-darwin-install_only.tar.gz\n${sha256}  ${archiveName}\n`);
  const base = 'https://example.invalid/releases/download/20261124/';
  const files = { [`${base}SHA256SUMS`]: sums, [`${base}${encodeURIComponent(archiveName)}`]: archive };
  const download = async (url, dest) => { writeFileSync(dest, readFileSync(files[url])); };
  const lock = { python: '3.12.16', release: '20261124', sha256sums: `${base}SHA256SUMS`,
    targets: { 'mac-arm64': { url: `${base}${encodeURIComponent(archiveName)}`, sha256 } } };
  return { dir, download, lock, sha256 };
}

test('fetch-python verifies the archive and extracts it without its top folder', async () => {
  const { dir, download, lock } = fakeRelease();
  const outRoot = path.join(dir, 'build', 'python');
  const home = await fetchPython({ target: 'mac-arm64', lock, outRoot, download });
  assert.equal(home, path.join(outRoot, 'mac-arm64'));
  assert.ok(existsSync(path.join(outRoot, 'mac-arm64', 'bin', 'python3')));
  assert.deepEqual(readdirSync(outRoot), ['mac-arm64']);
});

test('fetch-python refuses a hash mismatch', async () => {
  const { dir, download, lock } = fakeRelease();
  const outRoot = path.join(dir, 'build', 'python');
  const wrong = { ...lock, targets: { 'mac-arm64': { ...lock.targets['mac-arm64'], sha256: 'f'.repeat(64) } } };
  await assert.rejects(fetchPython({ target: 'mac-arm64', lock: wrong, outRoot, download }), /SHA-256/);
  assert.ok(!existsSync(path.join(outRoot, 'mac-arm64')));
  assert.deepEqual(existsSync(outRoot) ? readdirSync(outRoot) : [], []);
});

test('fetch-python refuses an archive whose bytes differ from the pinned hash', async () => {
  const { dir, download, lock } = fakeRelease();
  const outRoot = path.join(dir, 'build', 'python');
  const tampered = async (url, dest) => { await download(url, dest); if (!url.endsWith('SHA256SUMS')) writeFileSync(dest, 'evil', { flag: 'a' }); };
  await assert.rejects(fetchPython({ target: 'mac-arm64', lock, outRoot, download: tampered }), /SHA-256/);
  assert.deepEqual(existsSync(outRoot) ? readdirSync(outRoot) : [], []);
});

function fakeFetch(statuses) {
  const calls = [];
  const fetchImpl = async (url) => {
    const status = statuses[calls.push(url) - 1];
    if (status === 'network') throw new TypeError('fetch failed');
    return new Response(status === 200 ? 'ok' : null, { status });
  };
  return { calls, fetchImpl };
}

test('fetch-python retries a download that fails with a network error or a 5xx/6xx, then writes the file', async () => {
  const dest = path.join(tempDir(), 'SHA256SUMS');
  const { calls, fetchImpl } = fakeFetch(['network', 503, 618, 200]);
  const waits = [];
  await httpDownload('https://example.invalid/SHA256SUMS', dest, { fetchImpl, delays: [1, 2, 3], wait: async (ms) => { waits.push(ms); }, log: () => {} });
  assert.equal(calls.length, 4);
  assert.deepEqual(waits, [1, 2, 3]);
  assert.equal(readFileSync(dest, 'utf8'), 'ok');
});

test('fetch-python gives up after the last retry, and does not retry a 404', async () => {
  const dest = path.join(tempDir(), 'archive');
  const quiet = { delays: [1, 2], wait: async () => {}, log: () => {} };
  const flaky = fakeFetch([502, 502, 502, 200]);
  await assert.rejects(httpDownload('https://example.invalid/a', dest, { ...quiet, fetchImpl: flaky.fetchImpl }), /Download failed \(502\)/);
  assert.equal(flaky.calls.length, 3);
  const missing = fakeFetch([404, 200]);
  await assert.rejects(httpDownload('https://example.invalid/b', dest, { ...quiet, fetchImpl: missing.fetchImpl }), /Download failed \(404\)/);
  assert.equal(missing.calls.length, 1);
});

test('fetch-python refuses an unknown target', async () => {
  const { dir, download, lock } = fakeRelease();
  await assert.rejects(fetchPython({ target: 'win-x64', lock, outRoot: path.join(dir, 'out'), download }), /win-x64/);
});

test('lock pins CPython 3.12 install_only archives for every target from one release', () => {
  const lock = JSON.parse(readFileSync(path.join(ROOT, 'python-runtime.lock.json'), 'utf8'));
  assert.match(lock.python, /^3\.12\.\d+$/);
  assert.equal(lock.sha256sums, `https://github.com/astral-sh/python-build-standalone/releases/download/${lock.release}/SHA256SUMS`);
  assert.deepEqual(Object.keys(lock.targets).sort(), [...TARGETS].sort());
  for (const { url, sha256 } of Object.values(lock.targets)) {
    assert.match(sha256, /^[0-9a-f]{64}$/);
    assert.ok(url.startsWith(`https://github.com/astral-sh/python-build-standalone/releases/download/${lock.release}/`));
    assert.match(decodeURIComponent(url), new RegExp(`/cpython-${lock.python.replaceAll('.', '\\.')}\\+${lock.release}-[a-z0-9_-]+-install_only\\.tar\\.gz$`));
  }
});

test('buildLock takes url and sha256 from the release SHA256SUMS', () => {
  const sums = ['aarch64-apple-darwin', 'x86_64-apple-darwin', 'x86_64-pc-windows-msvc', 'x86_64-unknown-linux-gnu']
    .flatMap((triple, i) => [`${String(i).repeat(64)}  cpython-3.12.16+20261124-${triple}-install_only.tar.gz`,
      `${'e'.repeat(64)}  cpython-3.13.9+20261124-${triple}-install_only.tar.gz`,
      `${'d'.repeat(64)}  cpython-3.12.16+20261124-${triple}-install_only_stripped.tar.gz`]).join('\n');
  const lock = buildLock('20261124', sums);
  assert.equal(lock.python, '3.12.16');
  assert.equal(lock.targets['win-x64'].sha256, '2'.repeat(64));
  assert.equal(lock.targets['mac-arm64'].url, 'https://github.com/astral-sh/python-build-standalone/releases/download/20261124/cpython-3.12.16%2B20261124-aarch64-apple-darwin-install_only.tar.gz');
  assert.throws(() => buildLock('20261124', sums.split('\n').filter((l) => !l.includes('linux')).join('\n')), /linux-x64/);
});

// --- packaging ----------------------------------------------------------------------------------------------------

test('package pins Electron and electron-builder and packs the bundled runtime', () => {
  const pkg = JSON.parse(readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
  assert.equal(pkg.main, 'desktop/main.mjs');
  assert.equal(pkg.devDependencies.electron, '45.5.0');
  assert.equal(pkg.devDependencies['electron-builder'], '26.18.0');
  for (const script of ['dist:mac', 'dist:win', 'dist:linux']) assert.match(pkg.scripts[script], /--publish never/);
  const { build } = pkg;
  assert.equal(build.appId, 'dev.htsecurity.gta6savelab');
  assert.equal(build.productName, 'GTA VI Save Lab');
  assert.deepEqual(build.files, ['desktop/**/*', 'package.json']);
  const resources = Object.fromEntries(build.extraResources.map((r) => [r.from, r.to]));
  assert.equal(resources['build/python/${os}-${arch}'], 'python');
  for (const item of ['savelab', 'vendor/save-garage', 'engine_loader.py', 'engine-sha256.json', 'lab_messages.py', 'ui']) {
    assert.equal(resources[item], item, item);
  }
  assert.equal(build.mac.identity, '-');
  assert.equal(build.mac.hardenedRuntime, false);
  assert.deepEqual(build.mac.target.map((t) => [t.target, t.arch]), [['dmg', ['arm64', 'x64']], ['zip', ['arm64', 'x64']]]);
  assert.deepEqual(build.win.target.map((t) => t.target), ['nsis', 'portable']);
  assert.notEqual(build.nsis.artifactName, build.portable.artifactName);
  assert.deepEqual(build.linux.target.map((t) => t.target), ['AppImage']);
  for (const file of ['NOTICE', 'LICENSE', 'CREDITS.md', 'UPSTREAM.md']) assert.ok(existsSync(path.join(ROOT, 'vendor', 'save-garage', file)), file);
});

test('CI workflow replaces check.yml', () => {
  assert.ok(!existsSync(path.join(ROOT, '.github', 'workflows', 'check.yml')));
  const yml = readFileSync(path.join(ROOT, '.github', 'workflows', 'build.yml'), 'utf8');
  assert.match(yml, /xvfb-run/);
  assert.match(yml, /--smoke/);
  assert.match(yml, /vendor\/save-garage/);
});

test('version 1.1.0 names the installers', () => {
  const pkg = JSON.parse(readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
  const lock = JSON.parse(readFileSync(path.join(ROOT, 'package-lock.json'), 'utf8'));
  assert.equal(pkg.version, '1.1.0');
  assert.equal(lock.version, '1.1.0');
  assert.equal(lock.packages[''].version, '1.1.0');
  for (const name of [pkg.build.artifactName, pkg.build.nsis.artifactName, pkg.build.portable.artifactName]) {
    assert.match(name, /^GTA-VI-Save-Lab-\$\{version\}-/);
  }
});

test('CI: tag builds check the version, UI tests always run, the release uses its notes file', () => {
  const yml = readFileSync(path.join(ROOT, '.github', 'workflows', 'build.yml'), 'utf8');
  assert.doesNotMatch(yml, /hashFiles/);
  assert.match(yml, /run: npm run test:ui/);
  assert.match(yml, /startsWith\(github\.ref, 'refs\/tags\/v'\)/);
  assert.match(yml, /"v\$\(node -p "require\('\.\/package\.json'\)\.version"\)"/);
  assert.match(yml, /docs\/release-notes\/\$GITHUB_REF_NAME\.md/);
  assert.match(yml, /--notes-file "\$notes"/);
  assert.match(yml, /--generate-notes/);
  assert.match(yml, /gh release view "\$GITHUB_REF_NAME" >\/dev\/null 2>&1/);
});

test('CI runs on every push to main, so a release tag is never the first run', () => {
  // A Windows checkout may have CRLF line endings.
  const yml = readFileSync(path.join(ROOT, '.github', 'workflows', 'build.yml'), 'utf8').replaceAll('\r\n', '\n');
  const on = yml.slice(yml.indexOf('\non:'), yml.indexOf('\npermissions:'));
  assert.match(on, /\n  push:\n    branches: \[main\]\n    tags: \['v\*'\]\n/);
  assert.match(on, /\n  pull_request:\n/);
});

// The Windows leg installs the setup exe and smokes the installed and portable apps from a folder with non-ASCII
// characters, spaces and a '%' in its name. Read as UTF-8; a Windows checkout may have CRLF line endings.
test('CI: Windows installs the setup exe and smokes the installed and portable apps from a non-ASCII folder', () => {
  const yml = readFileSync(path.join(ROOT, '.github', 'workflows', 'build.yml'), 'utf8').replaceAll('\r\n', '\n');
  const start = yml.indexOf('- name: Install the Windows setup and smoke the installed and portable apps');
  assert.ok(start > yml.indexOf('- name: Smoke test the packaged app'), 'after the unpacked smoke');
  const end = yml.indexOf('- uses: actions/upload-artifact', start);
  assert.ok(end > start, 'before the upload');
  const step = yml.slice(start, end);
  assert.match(step, /\n {8}if: runner\.os == 'Windows'\n/);
  assert.doesNotMatch(step, /refs\/tags|github\.ref|github\.event_name/);
  assert.match(step, /\n {8}shell: pwsh\n/);
  assert.ok(step.includes("'C:\\Temp\\Señor Ñandú 100%'"), 'the non-ASCII folder');
  assert.match(step, /\*-setup\.exe/);
  assert.match(step, /\*-portable\.exe/);
  // A lingering child process must fail the job in minutes, not hold it for the 6-hour default.
  assert.match(step, /\n {8}timeout-minutes: \d+\n/);
  assert.match(step, /Copy-Item -LiteralPath \$setup\[0\]\.FullName, \$portable\[0\]\.FullName -Destination \$dir/);
  assert.match(step, /\$installer = Start-Process -FilePath \(Join-Path \$dir \$setup\[0\]\.Name\) -ArgumentList "\/S \/D=\$dir\\app" -Wait -PassThru/);
  assert.match(step, /if \(\$installer\.ExitCode -ne 0\) \{ throw/);
  assert.match(step, /app\\GTA VI Save Lab\.exe/);
  // Both apps run --smoke and must exit 0; the installed one must also print the engine line. The portable launcher
  // (NSIS ExecWait) passes on only the app's exit code, not its stdout.
  assert.match(step, /@\{ exe = \$installed; needsLine = \$true \}/);
  assert.match(step, /@\{ exe = \(Join-Path \$dir \$portable\[0\]\.Name\); needsLine = \$false \}/);
  assert.match(step, /Start-Process -FilePath \$app\.exe -ArgumentList '--smoke' -Wait -PassThru/);
  assert.match(step, /if \(\$run\.ExitCode -ne 0\) \{ throw/);
  assert.match(step, /\$app\.needsLine -and \$stdout -notmatch '\(\?m\)\^smoke: engine ok\\r\?\$'/);
});

test('the portable CLI zip carries the files its README links to', () => {
  const yml = readFileSync(path.join(ROOT, '.github', 'workflows', 'build.yml'), 'utf8');
  const archive = yml.slice(yml.indexOf('git archive'), yml.indexOf('- name: Publish the GitHub release'));
  for (const file of ['README.md', 'README.es.md', 'LICENSE', 'CHANGELOG.md']) {
    assert.match(archive, new RegExp(`(^|\\s)${file.replaceAll('.', '\\.')}(\\s|$)`), file);
  }
});

// --- app icon -----------------------------------------------------------------------------------------------------

test('the app has its own icon for every platform', () => {
  const { build } = JSON.parse(readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
  assert.equal(build.directories.buildResources, 'build-resources');
  assert.equal(build.mac.icon, 'build-resources/icon.icns');
  assert.equal(build.win.icon, 'build-resources/icon.ico');
  assert.equal(build.linux.icon, 'build-resources/icon.png');
  const png = readFileSync(path.join(ROOT, 'build-resources', 'icon.png'));
  assert.deepEqual([...png.subarray(0, 8)], [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  assert.equal(png.toString('latin1', 12, 16), 'IHDR');
  assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [1024, 1024]);
  const icns = readFileSync(path.join(ROOT, 'build-resources', 'icon.icns'));
  assert.equal(icns.toString('latin1', 0, 4), 'icns');
  assert.equal(icns.readUInt32BE(4), icns.length);
  const ico = readFileSync(path.join(ROOT, 'build-resources', 'icon.ico'));
  assert.deepEqual([ico.readUInt16LE(0), ico.readUInt16LE(2)], [0, 1]);
  const sizes = Array.from({ length: ico.readUInt16LE(4) }, (_, i) => ico[6 + i * 16] || 256);
  for (const size of [16, 32, 48, 256]) assert.ok(sizes.includes(size), `icon.ico lacks ${size} px`);
});

test('external links follow the allowlist', () => {
  const { isAllowedExternal } = shell;
  for (const url of [
    'https://github.com/htsecurity/GTA-VI-Save-Lab',
    'https://github.com/htsecurity/GTA-VI-Save-Lab/',
    'https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest',
    'https://github.com/htsecurity/GTA-VI-Save-Lab/issues/new?template=worked.yml',
    'https://github.com/htsecurity/GTA-VI-Save-Lab#load-the-edited-save-on-your-ps5--step-by-step',
    'https://github.com/NotHGM/save-garage',
    'https://github.com/NotHGM/save-garage/blob/v1.54.0/README.md',
    'https://github.com/earthonion/GarlicTransfer',
    'https://github.com/earthonion/GarlicTransfer/releases',
    'https://savegarage.dev/support',
  ]) assert.equal(isAllowedExternal(url), true, url);
  for (const url of [
    'https://github.com.evil.com/htsecurity/GTA-VI-Save-Lab',
    'https://evil.com/github.com/htsecurity/GTA-VI-Save-Lab',
    'https://github.com/htsecurity/GTA-VI-Save-Lab-evil',
    'https://github.com/htsecurity/GTA-VI-Save-Lab.evil',
    'https://github.com/htsecurity',
    'https://github.com/NotHGM/save-garage-evil/releases',
    'http://github.com/htsecurity/GTA-VI-Save-Lab',
    'https://user@github.com/htsecurity/GTA-VI-Save-Lab',
    'https://user:pass@github.com/htsecurity/GTA-VI-Save-Lab',
    'https://github.com:8443/htsecurity/GTA-VI-Save-Lab',
    'https://www.github.com/htsecurity/GTA-VI-Save-Lab',
    'https://savegarage.dev/support/evil',
    'https://savegarage.dev/',
    'https://savegarage.dev/supporters',
    'javascript:alert(1)',
    'file:///etc/passwd',
    'data:text/html,hi',
    'not a url',
    '',
    null,
    undefined,
  ]) assert.equal(isAllowedExternal(url), false, String(url));
});

test('show in folder accepts only the last saved path', async () => {
  const { showInFolderTarget, rememberSaved } = shell;
  const saved = path.join(tempDir(), 'Lucía story-edited.jsav');
  assert.equal(showInFolderTarget(saved, saved), saved);
  for (const [requested, last] of [[saved, null], [`${saved}x`, saved], [path.dirname(saved), saved], ['', saved],
    [null, saved], [undefined, saved], [42, saved]]) {
    assert.throws(() => showInFolderTarget(requested, last),
      (err) => toBridgeError(err).data.key === 'show_in_folder_refused', String(requested));
  }
  // Main remembers the output of a successful save only, as the service reported it.
  let last = null;
  const replies = { save: { output: saved, sha256: 'b'.repeat(64), log: [] }, open: { name: 'x' } };
  const caller = rememberSaved(async (method) => {
    if (method === 'save' && last === saved) throw new shell.ServiceError('exists', 'output_exists', -32000);
    return replies[method];
  }, (output) => { last = output; });
  await caller('open', { path: '/elsewhere.jsav' });
  assert.equal(last, null);
  assert.deepEqual(await caller('save', { plan: {}, output: saved }), replies.save);
  assert.equal(last, saved);
  await assert.rejects(caller('save', { plan: {}, output: '/other.jsav' }), /exists/);
  assert.equal(last, saved);
});

// GitHub's heading anchors (github-slugger): lower case, punctuation dropped (accents and hyphens kept), spaces to '-'.
const githubSlug = (heading) => heading.trim().toLowerCase().replace(/[^\p{L}\p{M}\p{N}\p{Pc} -]/gu, '').replace(/ /g, '-');

function readmeStepLinks() {
  const app = readFileSync(path.join(ROOT, 'ui', 'app.js'), 'utf8');
  const block = /const README_PS5_STEPS = \{([^}]*)\}/.exec(app);
  assert.ok(block, 'ui/app.js defines README_PS5_STEPS');
  return Object.fromEntries([...block[1].matchAll(/(\w+): '([^']+)'/g)].map((match) => [match[1], match[2]]));
}

test('the PS5 step links point at the README headings in both languages', () => {
  assert.equal(githubSlug('Load the edited save on your PS5 — step by step'),
    'load-the-edited-save-on-your-ps5--step-by-step');
  assert.equal(githubSlug('Práctica: ¿qué tal?'), 'práctica-qué-tal');
  const links = readmeStepLinks();
  assert.deepEqual(Object.keys(links).sort(), ['en', 'es']);
  const files = { en: 'README.md', es: 'README.es.md' };
  const pages = {
    en: 'https://github.com/htsecurity/GTA-VI-Save-Lab',
    es: 'https://github.com/htsecurity/GTA-VI-Save-Lab/blob/main/README.es.md',
  };
  for (const [lang, link] of Object.entries(links)) {
    const url = new URL(link);
    assert.equal(`${url.origin}${url.pathname}`, pages[lang], lang);
    const anchor = decodeURIComponent(url.hash.slice(1));
    const headings = readFileSync(path.join(ROOT, files[lang]), 'utf8').split('\n')
      .filter((line) => /^#{1,6} /.test(line)).map((line) => line.replace(/^#+ /, ''));
    const matching = headings.filter((heading) => githubSlug(heading) === anchor);
    assert.equal(matching.length, 1, `${files[lang]} has one heading for #${anchor}`);
    assert.match(matching[0], /PS5/);
  }
});

// Every URL the editor page or the desktop shell can open. An XML namespace in an SVG is a name, not a link.
const NOT_LINKS = new Set(['http://www.w3.org/2000/svg']);

function emittedUrls() {
  const urls = new Set();
  const walk = (dir) => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const file = path.join(dir, entry.name);
      if (entry.isDirectory()) { walk(file); continue; }
      const text = readFileSync(file, 'utf8');
      // A URL ends at whitespace, a quote, a backtick, a bracket or a closing parenthesis (the credit line's "(...)").
      for (const [url] of text.matchAll(/https?:\/\/[^\s"'`<>()\\]+/g)) {
        const clean = url.replace(/[.,;:]+$/, '');
        if (!NOT_LINKS.has(clean)) urls.add(clean);
      }
    }
  };
  walk(path.join(ROOT, 'ui'));
  walk(path.join(ROOT, 'desktop'));
  return [...urls].sort();
}

test('every external URL the UI and the desktop shell can emit passes the allowlist', () => {
  const urls = emittedUrls();
  const links = readmeStepLinks();
  for (const expected of ['https://github.com/htsecurity/GTA-VI-Save-Lab/issues/new?template=worked.yml',
    'https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest',
    'https://github.com/htsecurity/GTA-VI-Save-Lab/issues/new/choose',
    'https://savegarage.dev/support', links.en, links.es]) {
    assert.ok(urls.includes(expected), `the scan finds ${expected}`);
  }
  const refused = urls.filter((url) => !shell.isAllowedExternal(url));
  assert.deepEqual(refused, []);
});

test('the "Did it work on your PS5?" form the after-save panel links to exists, Spanish first', () => {
  const form = readFileSync(path.join(ROOT, '.github', 'ISSUE_TEMPLATE', 'worked.yml'), 'utf8');
  const ids = [...form.matchAll(/^ {4}id: ([\w-]+)$/gm)].map((match) => match[1]);
  for (const id of ['version', 'platform', 'edits', 'result']) assert.ok(ids.includes(id), id);
  assert.ok(form.indexOf('No adjuntes nunca una partida') >= 0);
  assert.ok(form.indexOf('No adjuntes nunca una partida') < form.indexOf('Never attach a save file'));
  assert.match(form, /^name: "¿Te ha funcionado en tu PS5\? \/ Did it work on your PS5\?"$/m);
});
