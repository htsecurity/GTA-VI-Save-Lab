// Builds the app icons in build-resources/ from ui/assets/logo.svg. macOS only (iconutil makes the .icns).
//   npm run icons          (or: npx electron scripts/make-icons.mjs)
// Electron rasterises the SVG in an offscreen window, so nothing else needs installing. Writes:
//   icon.png  1024x1024 (Linux, and the source electron-builder falls back to)
//   icon.icns 16-1024 px (macOS), via iconutil
//   icon.ico  16-256 px (Windows and the NSIS installer): BMP entries up to 128 px, PNG at 256 px
// The mark sits inside a transparent margin (Apple's 824-in-1024 grid) so it lines up with other Dock icons; sizes up
// to 64 px use a bolder flask without the small bubbles so the shape still reads at 16 px.
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { BrowserWindow, app } from 'electron';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(ROOT, 'build-resources');
const CANVAS = 1024;
const SMALL_MAX = 64;            // sizes up to this use the bold variant
const MARGIN = { mac: 100, win: 32 }; // transparent margin in a 1024 canvas
const ICNS = [16, 32, 128, 256, 512];
const ICO = [16, 24, 32, 48, 64, 128, 256];

const LOGO = readFileSync(path.join(ROOT, 'ui', 'assets', 'logo.svg'), 'utf8');

/** The logo placed in a CANVAS-sized square with a margin; bold drops the bubbles and thickens the flask. */
function iconSvg({ margin, bold }) {
  let inner = LOGO.replace(/<\?xml[^>]*>/, '').replace(/<!--[\s\S]*?-->/g, '');
  if (bold) {
    inner = inner.replace(/<circle\b[^>]*\/>/g, '').replace(/stroke-width="4"/, 'stroke-width="5.5"');
  }
  const size = CANVAS - 2 * margin;
  inner = inner.replace(/<svg\b/, `<svg x="${margin}" y="${margin}" width="${size}" height="${size}"`);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${CANVAS}" height="${CANVAS}" viewBox="0 0 ${CANVAS} ${CANVAS}">${inner}</svg>`;
}

/** Renders each SVG in one offscreen window, loaded from a temporary file, and returns CANVAS-sized images. */
async function rasterise(svgs, work) {
  const window = new BrowserWindow({
    show: false, width: CANVAS, height: CANVAS, frame: false, transparent: true, backgroundColor: '#00000000',
    useContentSize: true, webPreferences: { offscreen: true, javascript: false },
  });
  const images = [];
  try {
    for (const [i, svg] of svgs.entries()) {
      writeFileSync(path.join(work, `icon-${i}.svg`), svg);
      const page = path.join(work, `icon-${i}.html`);
      writeFileSync(page, `<!doctype html><html><body style="margin:0;background:transparent;overflow:hidden">
        <img src="icon-${i}.svg" width="${CANVAS}" height="${CANVAS}" style="display:block"></body></html>`);
      await window.loadFile(page);
      await new Promise((resolve) => setTimeout(resolve, 300));
      const image = await window.webContents.capturePage();
      const { width } = image.getSize();
      images.push(width === CANVAS ? image : image.resize({ width: CANVAS, height: CANVAS, quality: 'best' }));
    }
  } finally {
    window.destroy();
  }
  return images;
}

const scaled = (image, size) => (size === CANVAS ? image : image.resize({ width: size, height: size, quality: 'best' }));

/** A 32-bit ICO DIB entry: BITMAPINFOHEADER, bottom-up straight-alpha BGRA rows, then an empty AND mask. */
function dibEntry(image) {
  const { width, height } = image.getSize();
  const bgra = image.toBitmap(); // premultiplied BGRA on macOS
  const header = Buffer.alloc(40);
  header.writeUInt32LE(40, 0);
  header.writeInt32LE(width, 4);
  header.writeInt32LE(height * 2, 8); // XOR bitmap + AND mask
  header.writeUInt16LE(1, 12);
  header.writeUInt16LE(32, 14);
  const pixels = Buffer.alloc(width * height * 4);
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const from = (y * width + x) * 4;
      const to = ((height - 1 - y) * width + x) * 4;
      const alpha = bgra[from + 3];
      for (let c = 0; c < 3; c += 1) {
        pixels[to + c] = alpha ? Math.min(255, Math.round((bgra[from + c] * 255) / alpha)) : 0;
      }
      pixels[to + 3] = alpha;
    }
  }
  const maskRow = Math.ceil(width / 32) * 4;
  return Buffer.concat([header, pixels, Buffer.alloc(maskRow * height)]);
}

function ico(entries) {
  const head = Buffer.alloc(6 + 16 * entries.length);
  head.writeUInt16LE(0, 0);
  head.writeUInt16LE(1, 2);
  head.writeUInt16LE(entries.length, 4);
  let offset = head.length;
  entries.forEach(({ size, data }, i) => {
    const at = 6 + i * 16;
    head[at] = size >= 256 ? 0 : size;
    head[at + 1] = size >= 256 ? 0 : size;
    head.writeUInt16LE(1, at + 4);
    head.writeUInt16LE(32, at + 6);
    head.writeUInt32LE(data.length, at + 8);
    head.writeUInt32LE(offset, at + 12);
    offset += data.length;
  });
  return Buffer.concat([head, ...entries.map((e) => e.data)]);
}

async function main() {
  mkdirSync(OUT, { recursive: true });
  const work = mkdtempSync(path.join(tmpdir(), 'save-lab-icons-'));
  try {
    const [mac, macBold, win, winBold] = await rasterise([
      iconSvg({ margin: MARGIN.mac, bold: false }), iconSvg({ margin: MARGIN.mac, bold: true }),
      iconSvg({ margin: MARGIN.win, bold: false }), iconSvg({ margin: MARGIN.win, bold: true }),
    ], work);
    const pick = (big, bold, size) => scaled(size <= SMALL_MAX ? bold : big, size);

    writeFileSync(path.join(OUT, 'icon.png'), mac.toPNG());

    const iconset = path.join(work, 'icon.iconset');
    mkdirSync(iconset);
    for (const size of ICNS) {
      writeFileSync(path.join(iconset, `icon_${size}x${size}.png`), pick(mac, macBold, size).toPNG());
      writeFileSync(path.join(iconset, `icon_${size}x${size}@2x.png`), pick(mac, macBold, size * 2).toPNG());
    }
    execFileSync('iconutil', ['-c', 'icns', iconset, '-o', path.join(OUT, 'icon.icns')]);

    const entries = ICO.map((size) => {
      const image = pick(win, winBold, size);
      return { size, data: size >= 256 ? image.toPNG() : dibEntry(image) };
    });
    writeFileSync(path.join(OUT, 'icon.ico'), ico(entries));
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
  console.log(`icons written to ${path.relative(ROOT, OUT)}: icon.png, icon.icns, icon.ico`);
}

app.whenReady().then(main).then(() => app.exit(0), (err) => {
  console.error(err);
  app.exit(1);
});
