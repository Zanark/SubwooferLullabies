"""Fail-closed source, sample and delivered-PCM acceptance checks."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DRUMS = {"kick", "snare", "hat", "brush"}
DOMAINS = {
    1: ({"guitar", "piano", "bass", "harmonic"}, "guitar"),
    2: ({"piano", "guitar", "bass", "brush"}, "piano"),
    3: ({"piano", "bass", "brush", "bell"}, "piano"),
    4: ({"piano", "rhodes", "bass", "brush", "snare"}, "piano"),
    5: ({"cello", "guitar"}, "cello"),
    6: ({"piano", "cello", "strings"}, "piano"),
    7: ({"guitar", "piano", "bass", "kick", "snare", "brush"}, "guitar"),
    8: ({"piano", "guitar", "bass"}, "piano"),
    9: ({"guitar", "bass", "brush", "snare"}, "guitar"),
    10: ({"piano"}, "piano"),
    11: ({"strings", "cello", "piano"}, "strings"),
    12: ({"guitar", "harmonic", "piano"}, "guitar"),
    13: ({"piano", "guitar", "bass", "brush", "strings", "rhodes"}, "piano"),
}


def hook_phrases(score):
    """Actual monophonic hook invocations; reused relative IDs do not join separate passes."""
    groups = {}
    beat = 60 / score["bpm"]
    for event in sorted(score["events"], key=lambda e: (e["time"], e["midi"])):
        if event.get("tag") == "hook" and event["instrument"] not in DRUMS | {"room", "noise"} and event["gain"] > 0:
            groups.setdefault((event["instrument"], event.get("phrase")), []).append(event)
    phrases = []
    for events in groups.values():
        run = []
        for event in events:
            if run and event["time"] - run[-1]["time"] > max(4 * beat, run[-1]["duration"] + 2 * beat) + .0001:
                phrases.append(run)
                run = []
            run.append(event)
        if run:
            phrases.append(run)
    return sorted(phrases, key=lambda phrase: phrase[0]["time"])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scan(path):
    with wave.open(str(path), "rb") as wav:
        rate, channels, width, frames = wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes()
        assert (rate, channels, width) == (48000, 2, 2), f"Unexpected format {path}"
        peak, squares, clipped, count = 0, 0, 0, 0
        silence_run, longest_silence, last_active = 0, 0, 0
        seconds, l_energy, r_energy, cross, mid_energy, side_energy = [], 0, 0, 0, 0, 0
        while raw := wav.readframes(rate):
            data = np.frombuffer(raw, dtype="<i2").reshape(-1, 2).astype(np.float64) / 32768
            current_peak = float(np.max(np.abs(data)))
            rms = float(np.sqrt(np.mean(data ** 2)))
            peak = max(peak, current_peak)
            squares += float(np.sum(data ** 2))
            count += data.size
            clipped += int(np.sum(np.abs(data) >= 32767 / 32768))
            if current_peak < 4 / 32768:
                silence_run += len(data) / rate
                longest_silence = max(longest_silence, silence_run)
            else:
                silence_run = 0
                last_active = len(seconds) + len(data) / rate
            left, right = data[:, 0], data[:, 1]
            le, re, lr = float(left @ left), float(right @ right), float(left @ right)
            l_energy += le; r_energy += re; cross += lr
            mid = (left + right) / 2
            side = (left - right) / 2
            me, se = float(mid @ mid), float(side @ side)
            mid_energy += me; side_energy += se
            seconds.append({"second": len(seconds), "rms": rms, "peak": current_peak,
                            "mid_energy": me, "side_energy": se})
        assert count == frames * channels, f"Truncated PCM payload {path}"
    return {"duration": frames / rate, "frames": frames, "sample_rate": rate, "channels": channels, "bits": 16,
            "peak": peak, "peak_dbfs": 20 * math.log10(max(peak, 1e-12)),
            "rms": math.sqrt(squares / count), "clipped_samples": clipped,
            "last_active_second": last_active, "longest_near_silence_seconds_1s_bins": longest_silence,
            "stereo_correlation": cross / max(math.sqrt(l_energy * r_energy), 1e-12),
            "side_to_mid_energy": side_energy / max(mid_energy, 1e-12), "seconds": seconds}


def source_checks(scores, bank, landmarks):
    results = []

    def require(condition, description):
        if not condition:
            raise AssertionError(description)
        results.append(description)

    require(len(scores) == 13 and [s["id"] for s in scores] == list(range(1, 14)), "All thirteen complete scores exist in track order")
    require(all(150 <= s["duration"] <= 210 for s in scores), "Every song follows approved2:30-3:30 shorter form")
    for s in scores:
        require(s["events"] and all(all(isinstance(e.get(k), (int, float)) and math.isfinite(e[k])
                                       for k in ["time", "duration", "midi", "gain", "pan", "lpf", "attack", "release"])
                                   and 0 <= e["time"] < s["duration"] and e["duration"] > 0
                                   and e["time"] + e["duration"] <= s["duration"] + .0001
                                   and e["gain"] > 0 and 0 <= e["pan"] <= 1 and e["lpf"] > 0
                                   and e["attack"] >= 0 and e["release"] >= 0 and int(e["midi"]) == e["midi"]
                                   for e in s["events"]), f"{s['id']:02}: finite positive timing and valid controls")
        music = sorted([e for e in s["events"] if e["instrument"] not in {"room", "noise"}], key=lambda e: e["time"])
        hooks = hook_phrases(s)
        require(music and music[0]["time"] <= .5 and len([e for e in music if e["time"] < 8]) >= 14,
                f"{s['id']:02}: musical opening and immediate rhythmic activity")
        real_hooks = [p for p in hooks if len(p) >= 8 and all(b["time"] - a["time"] > .0001 for a, b in zip(p, p[1:]))]
        require(hooks and hooks[0] in real_hooks and hooks[0][0]["time"] <= 6
                and any(p[0]["time"] >= 20 for p in real_hooks) and any(p[0]["time"] >= 80 for p in real_hooks),
                f"{s['id']:02}: early eight-note melodic phrase and full hook returns")
        onsets = sorted({e["time"] for e in music if e["time"] < s["duration"] - 12} | {0, s["duration"] - 12})
        require(max(b - a for a, b in zip(onsets, onsets[1:])) <= 4.0001,
                f"{s['id']:02}: no extended onset drought before the short ending")
        scenes = s["scenes"]
        require(6 <= len(scenes) <= 10 and scenes[0]["start"] == 0 and scenes[-1]["end"] == s["duration"]
                and all(0 <= scene["start"] < scene["end"] <= s["duration"] for scene in scenes)
                and all(abs(a["end"] - b["start"]) < .0001 for a, b in zip(scenes, scenes[1:])),
                f"{s['id']:02}: complete compact section sequence")
        allowed, lead = DOMAINS[s["id"]]
        require({e["instrument"] for e in s["events"]} <= allowed, f"{s['id']:02}: actual instrument allowlist")
        body = [e for e in music if 8 <= e["time"] < s["duration"] - 12]
        lead_body = [e for e in body if e["instrument"] == lead]
        weight = lambda events: sum(min(e["duration"], s["duration"] - 12 - e["time"]) * e["gain"] ** 2 for e in events)
        body_hooks = [e for e in body if e.get("tag") == "hook"]
        lead_hooks = [e for e in body_hooks if e["instrument"] == lead]
        require(len(lead_hooks) >= 16 and weight(lead_body) >= .1 * weight(body)
                and weight(lead_hooks) >= .55 * weight(body_hooks),
                f"{s['id']:02}: {lead} carries actual body themes with substantial gain-duration presence, not merely a label")
        require(all(f"au_{e['instrument']}_{e['midi']}" in bank["samples"] for e in s["events"]),
                f"{s['id']:02}: every sound has a provenance-tracked local sample")
        require(all(bank["samples"][f"au_{e['instrument']}_{e['midi']}"]["seconds"] + .05 >= e["duration"] + e["release"]
                    or bank["samples"][f"au_{e['instrument']}_{e['midi']}"].get("decay_policy") == "recorded-natural-decay"
                    for e in s["events"]),
                f"{s['id']:02}: sustained buffers support holds/releases; plucked recordings keep their natural decay")
    first = scores[0]["events"]
    require(min(e["time"] for e in first if e["instrument"] == "bass") <= 16, "01: bass supports the early groove")
    require(all(e["instrument"] in {"guitar", "harmonic"} for e in first if e["time"] >= landmarks["1"]["guitarCoda"]), "01: short guitar-only coda")
    third = scores[2]["events"]
    require(any(e["time"] < 1 and e["instrument"] == "bell" for e in third), "03: original tiny signal")
    require({e["instrument"] for e in scores[4]["events"]} == {"cello", "guitar"}, "05: both cello and nylon, with no third instrument")
    require(bool({e["instrument"] for e in scores[5]["events"]} & {"cello", "strings"}), "06: actual bowed replies accompany piano")
    require(any(e["instrument"] == "piano" for e in scores[10]["events"]), "11: actual piano accompanies the bowed foreground")
    fourth = scores[3]["events"]
    require(not any(e["instrument"] in DRUMS | {"bass"} for e in fourth
                    if landmarks["4"]["quietStart"] <= e["time"] < landmarks["4"]["quietEnd"]),
            "04: brief intimate bridge removes rhythm section")
    seven = scores[6]["events"]
    require(any(scene["start"] == landmarks["7"]["breakdownStart"] for scene in scores[6]["scenes"]),
            "07: breakdown is an explicit scene boundary")
    require(not any(e["instrument"] in DRUMS and landmarks["7"]["breakdownStart"] <= e["time"] < landmarks["7"]["returnStart"]
                    for e in seven), "07: compact breakdown rebuilds before the full chorus")
    require(all(e["instrument"] == "guitar" for e in seven
                if landmarks["7"]["breakdownStart"] <= e["time"] < landmarks["7"]["soloEnd"]),
            "07: exposed guitar begins the breakdown")
    require(all(e["time"] + e["duration"] + e["release"] <= landmarks["7"]["breakdownStart"] + .0001
                for e in seven if e["time"] < landmarks["7"]["breakdownStart"] and e["instrument"] != "guitar"),
            "07: preceding nonguitar direct tails clear the protected solo")
    returning = {e["instrument"] for e in seven if landmarks["7"]["returnStart"] <= e["time"] < landmarks["7"]["returnEnd"]}
    require({"guitar", "bass"} <= returning and bool(returning & DRUMS), "07: full ensemble returns after the percussion-free breakdown")
    eight = scores[7]["events"]
    passes = landmarks["8"]["passes"]
    length = landmarks["8"]["passLength"]
    groups = [[e for e in eight if start <= e["time"] < start + length] for start in passes]
    require([{e["instrument"] for e in group} for group in groups]
            == [{"piano", "bass", "guitar"}, {"piano", "bass"}, {"piano"}, {"piano"}],
            "08: four exact companion-subtraction passes")

    def piano_pass(group, index):
        return [{**{k: v for k, v in e.items() if k not in {"time", "phrase", "tag"}},
                 "time": round(e["time"] - passes[index], 5)}
                for e in group if e["instrument"] == "piano" and not (index == 3 and e["midi"] == 61)]

    require(bool(piano_pass(groups[0], 0)) and all(piano_pass(groups[i], i) == piano_pass(groups[0], 0) for i in range(1, 4)),
            "08: audible piano events are identical in all four passes")
    intrusions = [e for e in groups[3] if e["instrument"] == "piano" and e["midi"] == 61]
    require(bool(intrusions) and len([e for e in eight if e["midi"] == 61]) == len(intrusions),
            "08: MIDI61 (C#4) is the only added piano pitch and occurs only in the fourth pass")
    require(scores[8]["bpm"] == 132, "09: constant132 quarter-note BPM")
    ten = scores[9]["events"]
    require({e["instrument"] for e in ten} == {"piano"}, "10: piano only, no pads, impacts or percussion")
    require(len([e for e in ten if e["instrument"] == "piano" and e["time"] < 30]) >= 35,
            "10: reflective piano keeps a moving pulse rather than the old sparse opening")
    require(all(e["time"] + e["duration"] + e["release"] <= landmarks["10"]["silence"] + .0001 for e in ten),
            "10: every direct piano tail finishes before terminal silence")
    twelve_all = scores[11]["events"]
    twelve = [e for e in twelve_all if e["time"] >= landmarks["12"]["twoNoteCoda"]]
    require(all(e["instrument"] in {"guitar", "harmonic"} for e in twelve_all if e["time"] < landmarks["12"]["twoNoteCoda"]),
            "12: body is unaccompanied guitar and harmonics")
    require(len(twelve) == 2 and all(e["instrument"] == "piano" for e in twelve)
            and sorted(e["time"] for e in twelve) == [149, 154], "12: precisely two piano onsets at149/154s")
    require(all(e["time"] + e["duration"] + e["release"] <= landmarks["12"]["silence"] + .0001 for e in twelve_all),
            "12: direct tails finish before final written silence")
    last = scores[12]["events"]
    require(min(e["time"] for e in last if e["instrument"] == "bass") <= 16
            and min(e["time"] for e in last if e["instrument"] in DRUMS) <= 16,
            "13: bass and restrained rhythm established in the opening")
    require(all(e["instrument"] == "piano" for e in last
                if landmarks["13"]["soloStart"] <= e["time"] < landmarks["13"]["soloEnd"]), "13: compact exposed piano-only passage")
    require(all(e["time"] + e["duration"] + e["release"] <= landmarks["13"]["soloStart"] + .0001
                for e in last if e["time"] < landmarks["13"]["soloStart"] and e["instrument"] != "piano"),
            "13: every preceding nonpiano direct tail clears the protected solo")
    foreground = [e for e in last if 8 <= e["time"] < scores[12]["duration"] - 12]
    gain_duration = lambda instrument: sum(e["duration"] * e["gain"] ** 2 for e in foreground if e["instrument"] == instrument)
    require(gain_duration("piano") > gain_duration("guitar"), "13: piano foreground outweighs guitar in scheduled gain-duration")
    final_chord = [e for e in last if e["instrument"] == "rhodes" and e["time"] == landmarks["13"]["finalChord"]]
    require(sorted(e["midi"] for e in final_chord) == [48, 55, 59, 64], "13: final voiced Cmajor7")
    release = landmarks["13"]["finalRelease"]
    require(sorted((e["midi"], e["duration"]) for e in final_chord) == [(48, 4), (55, 3), (59, 2), (64, 1)],
            "13: final Rhodes C3/G3/B3/E4 has exact4/3/2/1s holds")
    final_bass = [e for e in last if e["instrument"] == "bass" and e["time"] == landmarks["13"]["finalChord"]]
    require(len(final_bass) == 1 and final_bass[0]["midi"] == 36 and final_bass[0]["duration"] == 4
            and final_bass[0]["release"] == release, "13: final C2 bass holds4s and releases8s")
    require(len([e for e in last if e["time"] == landmarks["13"]["finalChord"]]) == 5,
            "13: the terminal onset contains only four Rhodes notes and one bass note")
    require(all(e["release"] == release for e in final_chord) and max(e["release"] for s in scores[:12] for e in s["events"]) < release,
            "13: final major7 has longest chord release on album")
    require(all(e["time"] <= landmarks["13"]["finalChord"] for e in last), "13: no filler onsets after final chord")
    closing = scores[12]["mix"]["closingLowpass"]
    require(closing[0][0] == landmarks["13"]["finalChord"] and all(b[1] < a[1] for a, b in zip(closing, closing[1:])),
            "13: closing lowpass narrows throughout final release")
    for key, sample in bank["samples"].items():
        require(digest(ROOT / "samples" / sample["file"]) == sample["sha256"], f"{key}: current sample fingerprint")
        if sample["instrument"] in {"piano", "guitar", "harmonic", "reverse", "strings", "cello"}:
            require(sample.get("origin") == "recorded-instrument" and sample.get("license") == "CC0-1.0"
                   and digest(ROOT / sample["source_file"]) == sample["source_sha256"],
                   f"{key}: actual recorded CC0 acoustic source")
            require(sample["seconds"] > .25 and sample.get("tail_fade_seconds") == .025,
                   f"{key}: finite natural decay or documented source loop, with click-safe ending")
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-only", action="store_true")
    args = parser.parse_args()
    album = json.loads((ROOT / "album.json").read_text())
    scores = [json.loads((ROOT / t["folder"] / "score.json").read_text()) for t in album["tracks"]]
    bank = json.loads((ROOT / "samples" / "manifest.json").read_text())
    assertions = source_checks(scores, bank, album["landmarks"])
    subprocess.run(["node", str(ROOT / "tools" / "identity_audit.mjs")], cwd=ROOT, check=True)
    identity = json.loads((ROOT / "production" / "song-identity-audit.json").read_text())
    assert identity["status"] == "pass" and len(identity["pairs"]) == 78, "Cross-track identity regression gate failed"
    identity_tracks = {track["id"]: track for track in identity["tracks"]}
    assert set(identity_tracks) == set(range(1, 14)), "Identity report must bind every track"
    for score_file, track in zip(identity["scoreFiles"], album["tracks"]):
        actual_hash = digest(ROOT / track["folder"] / "score.json")
        assert score_file["id"] == track["id"] and score_file["score_sha256"] == actual_hash, "Stale identity evidence"
        assert identity_tracks[track["id"]]["score_sha256"] == actual_hash, "Stale per-track identity binding"
    result = {"revision": album["revision"], "source_assertions": assertions, "tracks": [],
              "identity_audit": {"path": "song-identity-audit.json", "sha256": digest(ROOT / "production" / "song-identity-audit.json"),
                                 "pairs": len(identity["pairs"]), "status": identity["status"]},
              "subjective_acceptance": "Not measured: objective analysis is not a listener's emotional judgment."}
    if not args.source_only:
        for track, score in zip(album["tracks"], scores):
            folder = ROOT / track["folder"]
            receipt = json.loads((folder / "render-receipt.json").read_text())
            path = folder / receipt["file"]
            assert digest(path) == receipt["wav_sha256"], f"Stale WAV {track['title']}"
            assert digest(folder / "score.json") == receipt["score_sha256"], f"Stale score {track['title']}"
            assert digest(ROOT / "samples" / "manifest.json") == receipt["bank_sha256"], f"Stale instrument bank {track['title']}"
            metrics = scan(path)
            assert metrics["frames"] == round(track["duration"] * 48000), f"Wrong duration {track['title']}"
            assert metrics["clipped_samples"] == 0 and metrics["peak"] < .999, f"Clipping {track['title']}"
            assert metrics["rms"] > .001, f"Empty signal {track['title']}"
            assert math.sqrt(sum(b["rms"] ** 2 for b in metrics["seconds"][:8]) / 8) > .006, f"Inaudible opening {track['title']}"
            assert metrics["last_active_second"] > track["duration"] - 20, f"Premature ending {track['title']}"
            metrics["id"] = track["id"]
            metrics["title"] = track["title"]
            metrics["wav_sha256"] = receipt["wav_sha256"]
            metrics["score_sha256"] = receipt["score_sha256"]
            metrics["scenes"] = []
            for scene in score["scenes"]:
                bins = metrics["seconds"][math.floor(scene["start"]):math.ceil(scene["end"])]
                metrics["scenes"].append({**scene, "rms": math.sqrt(sum(b["rms"] ** 2 for b in bins) / len(bins)),
                    "side_to_mid_energy": sum(b["side_energy"] for b in bins) / max(sum(b["mid_energy"] for b in bins), 1e-12)})
            result["tracks"].append(metrics)
            print(f"{track['id']:02} {track['title']}: {metrics['duration']}s, {metrics['peak_dbfs']:.1f}dBFS peak, RMS {metrics['rms']:.5f}", flush=True)
        def window(track_id, start, end):
            bins = result["tracks"][track_id - 1]["seconds"][start:end]
            return {"rms": math.sqrt(sum(b["rms"] ** 2 for b in bins) / len(bins)),
                    "peak": max(b["peak"] for b in bins),
                    "side_mid": sum(b["side_energy"] for b in bins) / max(sum(b["mid_energy"] for b in bins), 1e-12)}

        lm = album["landmarks"]
        passes, pass_length = lm["8"]["passes"], lm["8"]["passLength"]
        contrast = {
            "07_guitar_break": window(7, lm["7"]["breakdownStart"], lm["7"]["soloEnd"]),
            "07_full_return": window(7, lm["7"]["returnStart"], lm["7"]["returnEnd"]),
            "08_first_pass": window(8, passes[0], passes[0] + pass_length),
            "08_piano_pass": window(8, passes[2], passes[2] + pass_length),
            "10_terminal_silence": window(10, lm["10"]["silence"], scores[9]["duration"]),
            "12_terminal_silence": window(12, lm["12"]["silence"], scores[11]["duration"]),
            "11_opening": window(11, 0, 48), "11_peak": window(11, lm["11"]["peakStart"], lm["11"]["peakEnd"]),
            "13_chord": window(13, lm["13"]["finalChord"], lm["13"]["finalChord"] + 4),
            "13_tail": window(13, scores[12]["duration"] - 2, scores[12]["duration"]),
        }
        assert contrast["07_full_return"]["rms"] > contrast["07_guitar_break"]["rms"] * 1.15, "07return lacks measured contrast"
        assert contrast["08_piano_pass"]["rms"] < contrast["08_first_pass"]["rms"], "08subtraction lost"
        assert contrast["10_terminal_silence"]["peak"] == contrast["12_terminal_silence"]["peak"] == 0, "Written silence lost"
        assert contrast["11_peak"]["rms"] > contrast["11_opening"]["rms"], "11climax does not build"
        assert contrast["11_peak"]["side_mid"] > contrast["11_opening"]["side_mid"], "11climax does not widen"
        assert 0 < contrast["13_tail"]["rms"] < contrast["13_chord"]["rms"] * .3, "13final tail not audible and receding"
        result["arrangement_windows"] = contrast
    if not args.source_only:
        source_result = {key: value for key, value in result.items() if key != "arrangement_windows"}
        source_result["tracks"] = []
        (ROOT / "production" / "source-audit.json").write_text(json.dumps(source_result, indent=2) + "\n")
    name = "source-audit.json" if args.source_only else "audio-audit.json"
    (ROOT / "production" / name).write_text(json.dumps(result, indent=2) + "\n")
    print(f"{len(assertions)} structural assertions passed; {len(result['tracks'])} full PCM files inspected.")


if __name__ == "__main__":
    main()
