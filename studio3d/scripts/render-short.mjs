import path from "node:path";
import fs from "node:fs";
import { bundle } from "@remotion/bundler";
import { selectComposition, renderMedia, renderStill } from "@remotion/renderer";

const root = path.resolve(import.meta.dirname, "..");
const tmpDir = path.resolve(root, "..", "scratch", "remotion-tmp");
fs.mkdirSync(tmpDir, { recursive: true });
process.env.REMOTION_TMP = tmpDir;
process.env.TEMP = tmpDir;
process.env.TMP = tmpDir;

const args = process.argv.slice(2);
const getArg = (name, fallback = null) => {
  const idx = args.indexOf(name);
  return idx >= 0 && idx + 1 < args.length ? args[idx + 1] : fallback;
};

const planPath = getArg("--plan", null);
const outPath = getArg("--out", path.join(root, "out", "short.mp4"));
const stillsFrames = getArg("--stills", null); // comma-separated frames, e.g. "15,90,175,240"
const framesRangeArg = getArg("--frames", null); // e.g. "0-59"
const scaleArg = Number(getArg("--scale", "1"));
const concArg = Number(getArg("--concurrency", "2"));
let frameRange = undefined;
if (framesRangeArg && framesRangeArg.includes("-")) {
  const [a, b] = framesRangeArg.split("-").map((x) => Number(x.trim()));
  if (Number.isFinite(a) && Number.isFinite(b) && b >= a) frameRange = [a, b];
}

const inputProps = planPath
  ? { plan: JSON.parse(fs.readFileSync(path.resolve(planPath), "utf-8")) }
  : undefined;

const chromeExecutable = path.resolve(
  root,
  "..",
  ".remotion",
  "chrome-headless-shell",
  "win64",
  "chrome-headless-shell-win64",
  "chrome-headless-shell.exe"
);
const browserExecutable = fs.existsSync(chromeExecutable) ? chromeExecutable : undefined;

const serveUrl = await bundle({
  entryPoint: path.join(root, "src", "index.ts"),
  onProgress: (p) => {
    if (p % 25 === 0) console.log(`bundle ${p}%`);
  },
});

const renderPort = 34500 + (process.pid % 5000);

const comp = await selectComposition({
  serveUrl,
  id: "DynamicShort",
  inputProps,
  port: renderPort,
  browserExecutable,
  chromiumOptions: { gl: "angle" },
  timeoutInMilliseconds: 60000,
  onBrowserLog: (log) => {
    if (log.type === "error") console.log(`[BROWSER ${log.type}]`, log.text);
  },
});

fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });

if (stillsFrames) {
  const frames = stillsFrames.split(",").map((x) => Number(x.trim())).filter((n) => Number.isFinite(n));
  const outDir = path.resolve(outPath);
  fs.mkdirSync(outDir, { recursive: true });
  for (const f of frames) {
    const file = path.join(outDir, `frame_${String(f).padStart(4, "0")}.png`);
    console.log(`Rendering still frame ${f}...`);
    await renderStill({
      composition: comp,
      serveUrl,
      output: file,
      frame: f,
      scale: scaleArg,
      port: renderPort,
      inputProps,
      browserExecutable,
      chromiumOptions: { gl: "angle" },
      timeoutInMilliseconds: 60000,
      onBrowserLog: (log) => {
        if (log.type === "error") console.log(`[BROWSER ${log.type}]`, log.text);
      },
    });
    console.log("STILL:", file);
  }
} else {
  const t0 = Date.now();
  let lastPct = -1;
  await renderMedia({
    composition: comp,
    serveUrl,
    codec: "h264",
    imageFormat: "jpeg",
    jpegQuality: 90,
    frameRange,
    port: renderPort,
    outputLocation: path.resolve(outPath),
    inputProps,
    concurrency: concArg,
    scale: scaleArg,
    browserExecutable,
    chromiumOptions: { gl: "angle" },
    timeoutInMilliseconds: 90000,
    onBrowserLog: (log) => {
      if (log.type === "error") console.log(`[BROWSER ${log.type}]`, log.text);
    },
    onProgress: ({ progress }) => {
      const pct = Math.round(progress * 100);
      if (pct !== lastPct && (pct % 5 === 0 || pct === 100)) {
        lastPct = pct;
        console.log(`RENDER_PROGRESS:${pct}`);
      }
    },
  });
  console.log(`VIDEO:${path.resolve(outPath)} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
}

process.exit(0);
