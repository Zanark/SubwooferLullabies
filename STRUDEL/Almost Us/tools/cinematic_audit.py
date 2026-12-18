"""Measure authored non-silent contrast against the archived release, binding actual PCM."""
import hashlib
import html
import json
import math
import wave
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pcm(path):
    with wave.open(str(path), "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (48000, 2, 2):
            raise ValueError(f"Unexpected audio format: {path}")
        frames = wav.getnframes()
        samples = np.frombuffer(wav.readframes(frames), dtype="<i2").reshape(-1, 2)
        if len(samples) != frames:
            raise ValueError(f"Truncated audio: {path}")
        return samples.astype(np.float64) / 32768


def rms(data, window):
    start, end = (round(t * 48000) for t in window)
    if not 0 <= start < end <= len(data):
        raise ValueError(f"Invalid PCM window: {window}")
    return float(np.sqrt(np.mean(data[start:end] ** 2)))


def db(value):
    return 20 * math.log10(max(value, 1e-12))


def contour(data):
    return [db(float(np.sqrt(np.mean(data[i:i + 48000] ** 2))))
            for i in range(0, len(data), 48000)]


baseline = load(ROOT / "production" / "expression-baseline.json")
archive = Path(baseline["archive"])
album = load(ROOT / "album.json")
rows, errors, cards = [], [], []
for track in album["tracks"]:
    folder = track["folder"]
    score_path = ROOT / folder / "score.json"
    score = load(score_path)
    plan = score["cinematic"]
    render = load(ROOT / folder / "render-receipt.json")
    path = ROOT / folder / render["file"]
    digest = sha(path)
    if render["score_sha256"] != sha(score_path) or render["wav_sha256"] != digest:
        raise ValueError(f"Stale cinematic render: {folder}")
    old_path = archive / folder / render["file"]
    old_render = load(archive / folder / "render-receipt.json")
    if old_render["wav_sha256"] != sha(old_path):
        raise ValueError(f"Archived PCM changed: {folder}")
    data, old = pcm(path), pcm(old_path)
    quiet, peak = rms(data, plan["quiet"]), rms(data, plan["peak"])
    old_quiet, old_peak = rms(old, plan["quiet"]), rms(old, plan["peak"])
    contrast = db(peak) - db(quiet)
    actual_peak = float(np.max(np.abs(data)))
    if quiet < .0001:
        errors.append(f"{folder}: low window is silence, not musical contrast")
    if contrast < plan["minimumDb"]:
        errors.append(f"{folder}: {contrast:.3f}dB < authored {plan['minimumDb']}dB contrast")
    if actual_peak >= .98:
        errors.append(f"{folder}: insufficient PCM headroom ({actual_peak:.5f})")
    row = {"id": track["id"], "title": track["title"], "plan": plan,
           "wav_sha256": digest, "score_sha256": sha(score_path),
           "beforeWavSha256": old_render["wav_sha256"],
           "quietRms": quiet, "highRms": peak, "contrastDb": contrast,
           "beforeContrastDb": db(old_peak) - db(old_quiet),
           "pcmPeak": actual_peak, "beforeDbfsBySecond": contour(old),
           "afterDbfsBySecond": contour(data)}
    if track["id"] == 8:
        row["samePianoPhraseCompanionLossDb"] = db(rms(data, [32, 38])) - db(rms(data, [92, 98]))
        if row["samePianoPhraseCompanionLossDb"] < 2:
            errors.append("08: companion subtraction is not sufficiently audible in corresponding phrase windows")
    rows.append(row)
    points = lambda values: " ".join(
        f"{i * 800 / (len(values)-1):.2f},{170 - min(65, max(0, v+65))*160/65:.2f}"
        for i, v in enumerate(values))
    cards.append(f'<article><h2>{track["id"]:02}. {html.escape(track["title"])}</h2>'
                 f'<p>{html.escape(plan["name"])}</p><p>Authored low {plan["quiet"]}s / '
                 f'high {plan["peak"]}s: {row["beforeContrastDb"]:.1f} dB before, '
                 f'<strong>{contrast:.1f} dB now</strong>.</p>'
                 f'<svg viewBox="0 0 800 180" role="img" aria-label="One-second RMS contour">'
                 f'<polyline points="{points(row["beforeDbfsBySecond"])}" stroke="#8a8e99"/>'
                 f'<polyline points="{points(row["afterDbfsBySecond"])}" stroke="#e4c893"/>'
                 f'</svg><p>0 to {track["duration"]} seconds, -65 to 0 dBFS RMS. '
                 'Gray: previous release. Gold: cinematic candidate. Same vertical scale throughout.</p></article>')
report = {"revision": album["revision"], "checkedAt": datetime.now(timezone.utc).isoformat(),
          "status": "fail" if errors else "pass", "baseline": str(archive),
          "baselineRevision": baseline["reviewedRevision"],
          "method": "Full PCM files read; unweighted stereo RMS at exact authored sample boundaries. "
                    "No normalization, no LUFS or listening-quality claim.",
          "tracks": rows, "errors": errors}
(ROOT / "production" / "cinematic-audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
document = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Almost Us - musical contrast</title>
<style>:root{color-scheme:dark;font:17px/1.7 system-ui;background:#141b23;color:#e8e5df}
body{max-width:950px;margin:35px auto;padding:0 24px}a{color:#b9d7cc}article{border-top:1px solid #45515d;padding:20px 0}
svg{width:100%;background:#202833}polyline{fill:none;stroke-width:1.5}h1,h2{font-family:Georgia,serif;font-weight:400}</style>
<a href="../index.html">Album</a> / <a href="expression-comparison.html">Listen before/after</a>
<h1>Thirteen different dynamic arcs</h1><p>Measured signal contrast, not a verdict on emotional effectiveness.
Windows were authored before rendering; the quiet window must contain actual music. All charts use the same scale.
The previous release is preserved. Full-length A/B players retain original levels, not loudness matching.</p>
""" + "".join(cards) + "</html>"
(ROOT / "production" / "cinematic-dynamics.html").write_text(document, encoding="utf-8")
print(json.dumps({"status": report["status"], "tracks": [
    {"id": r["id"], "contrastDb": round(r["contrastDb"], 2),
     "beforeDb": round(r["beforeContrastDb"], 2), "peak": round(r["pcmPeak"], 4),
     **({"companionLossDb": round(r["samePianoPhraseCompanionLossDb"], 2)} if r["id"] == 8 else {})}
    for r in rows], "errors": errors}, indent=2))
raise SystemExit(1 if errors else 0)
