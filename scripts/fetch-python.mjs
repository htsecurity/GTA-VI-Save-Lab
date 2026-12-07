#!/usr/bin/env node
// Download the pinned python-build-standalone CPython for the desktop app and extract it to build/python/<target>.
//   node scripts/fetch-python.mjs mac-arm64 [mac-x64 win-x64 linux-x64]
//   node scripts/fetch-python.mjs --update-lock   (pin the newest release's CPython 3.12 from its SHA256SUMS)
// Nothing is extracted unless the lock's hash matches both the release's SHA256SUMS and the downloaded bytes.
import { execFileSync } from 'node:child_process';
import { createHash, randomBytes } from 'node:crypto';
import { createReadStream, createWriteStream, existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const LOCK_FILE = path.join(ROOT, 'python-runtime.lock.json');
const REPO = 'astral-sh/python-build-standalone';
const PYTHON_MINOR = '3.12';
const TRIPLES = {
  'mac-arm64': 'aarch64-apple-darwin',
  'mac-x64': 'x86_64-apple-darwin',
  'win-x64': 'x86_64-pc-windows-msvc',
  'linux-x64': 'x86_64-unknown-linux-gnu',
};
export const TARGETS = Object.keys(TRIPLES);

const releaseBase = (release) => `https://github.com/${REPO}/releases/download/${release}/`;
const archiveName = (url) => decodeURIComponent(new URL(url).pathname.split('/').pop());

/** Lock for one release, with url and sha256 of each target's CPython 3.12 install_only archive from SHA256SUMS. */
export function buildLock(release, sumsText) {
  const entries = sumsText.split(/\r?\n/).map((line) => line.trim().split(/\s+/)).filter((parts) => parts.length === 2);
  const lock = { python: null, release, sha256sums: `${releaseBase(release)}SHA256SUMS`, targets: {} };
  for (const [target, triple] of Object.entries(TRIPLES)) {
    const pattern = new RegExp(`^cpython-(${PYTHON_MINOR.replace('.', '\\.')}\\.\\d+)\\+${release}-${triple}-install_only\\.tar\\.gz$`);
    const match = entries.find(([, name]) => pattern.test(name));
    if (!match) throw new Error(`No CPython ${PYTHON_MINOR} install_only archive for ${target} in release ${release}`);
    const [sha256, name] = match;
    const version = pattern.exec(name)[1];
    if (lock.python && lock.python !== version) throw new Error(`Release ${release} mixes CPython ${lock.python} and ${version}`);
    lock.python = version;
    lock.targets[target] = { url: `${releaseBase(release)}${encodeURIComponent(name)}`, sha256 };
  }
  return lock;
}

// GitHub release downloads fail now and then with a 5xx (or a non-standard 6xx) that a retry fixes.
const RETRY_DELAYS_MS = [2000, 5000, 15000];
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const isRetryable = (error) => error.status === undefined || error.status === 408 || error.status === 429 || error.status >= 500;

async function downloadOnce(url, dest, fetchImpl) {
  const response = await fetchImpl(url, { redirect: 'follow' });
  if (!response.ok) throw Object.assign(new Error(`Download failed (${response.status}) for ${url}`), { status: response.status });
  await pipeline(Readable.fromWeb(response.body), createWriteStream(dest));
}

/** Download url to dest. Network errors, 408, 429 and 5xx+ are retried after each delay; other HTTP errors fail at once. */
export async function httpDownload(url, dest, { fetchImpl = fetch, delays = RETRY_DELAYS_MS, wait = sleep, log = console.warn } = {}) {
  for (let attempt = 0; ; attempt += 1) {
    try {
      return await downloadOnce(url, dest, fetchImpl);
    } catch (error) {
      if (attempt >= delays.length || !isRetryable(error)) throw error;
      log(`${error.message}; retrying in ${delays[attempt] / 1000} s`);
      await wait(delays[attempt]);
    }
  }
}

async function sha256File(file) {
  const hash = createHash('sha256');
  await pipeline(createReadStream(file), hash);
  return hash.digest('hex');
}

/** Download, verify and extract one target. Returns the extracted python home. */
export async function fetchPython({ target, lock, outRoot, download = httpDownload, log = () => {} }) {
  const entry = lock.targets?.[target];
  if (!entry) throw new Error(`Unknown Python target "${target}"; expected one of ${Object.keys(lock.targets ?? {}).join(', ')}`);
  const name = archiveName(entry.url);
  mkdirSync(outRoot, { recursive: true });
  const work = path.join(outRoot, `.fetch-${target}-${randomBytes(4).toString('hex')}`);
  mkdirSync(work);
  try {
    const sumsFile = path.join(work, 'SHA256SUMS');
    await download(lock.sha256sums, sumsFile);
    const published = readFileSync(sumsFile, 'utf8').split(/\r?\n/).map((l) => l.trim().split(/\s+/)).find(([, n]) => n === name)?.[0];
    if (published !== entry.sha256) {
      throw new Error(`SHA-256 in python-runtime.lock.json for ${name} does not match the release's SHA256SUMS (${published ?? 'not listed'})`);
    }
    log(`Downloading ${name}`);
    const archive = path.join(work, 'runtime.tar.gz');
    await download(entry.url, archive);
    const actual = await sha256File(archive);
    if (actual !== entry.sha256) throw new Error(`SHA-256 mismatch for ${name}: expected ${entry.sha256}, got ${actual}`);

    const extracted = path.join(work, 'x');
    mkdirSync(extracted);
    // Relative paths only: GNU tar on Windows reads "C:..." as a remote host.
    execFileSync('tar', ['-xzf', path.join('..', 'runtime.tar.gz')], { cwd: extracted, stdio: 'inherit' });
    const home = path.join(extracted, 'python');
    if (!existsSync(home)) throw new Error(`${name} has no top-level python folder`);
    const dest = path.join(outRoot, target);
    rmSync(dest, { recursive: true, force: true });
    renameSync(home, dest);
    log(`Python ${lock.python} for ${target} -> ${dest}`);
    return dest;
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
}

async function updateLock() {
  const response = await fetch(`https://api.github.com/repos/${REPO}/releases/latest`, { headers: { accept: 'application/vnd.github+json' } });
  if (!response.ok) throw new Error(`GitHub API returned ${response.status}`);
  const { tag_name: release } = await response.json();
  const sums = await fetch(`${releaseBase(release)}SHA256SUMS`, { redirect: 'follow' });
  if (!sums.ok) throw new Error(`SHA256SUMS download failed (${sums.status})`);
  const lock = buildLock(release, await sums.text());
  writeFileSync(LOCK_FILE, `${JSON.stringify(lock, null, 2)}\n`);
  console.log(`Pinned CPython ${lock.python} from release ${release} in ${path.relative(ROOT, LOCK_FILE)}`);
}

async function main(args) {
  if (args[0] === '--update-lock') return updateLock();
  if (args.length === 0) throw new Error(`Usage: node scripts/fetch-python.mjs <${TARGETS.join('|')}>... | --update-lock`);
  const lock = JSON.parse(readFileSync(LOCK_FILE, 'utf8'));
  for (const target of args) {
    await fetchPython({ target, lock, outRoot: path.join(ROOT, 'build', 'python'), log: console.log });
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main(process.argv.slice(2)).catch((err) => {
    console.error(err.message);
    process.exit(1);
  });
}
