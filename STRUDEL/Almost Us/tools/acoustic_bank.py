"""Prepare licensed recorded notes without replacing their attacks with synthesis."""
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "production" / "acoustic-sources"
RATE = 48000
RECORDED = {"guitar", "harmonic", "reverse", "piano", "strings", "cello"}
BOWED = SOURCES / "bowed-recordings"
LIBRARIES = {
    "guitar": {
        "folder": "SpanishClassicalGuitar-SFZ-20190618",
        "sfz": "SpanishClassicalGuitar-20190618.sfz",
        "title": "FreePats Spanish Classical Guitar",
        "credit": "Roberto / FreePats; recorded Spanish classical guitar,2008",
        "url": "https://freepats.zenvoid.org/Guitar/acoustic-guitar.html",
        "archive_url": "https://freepats.zenvoid.org/Guitar/SpanishClassicalGuitar/SpanishClassicalGuitar-SFZ-20190618.7z",
    },
    "piano": {
        "folder": "UprightPianoKW-SFZ-20220221",
        "sfz": "UprightPianoKW-20220221.sfz",
        "title": "FreePats Upright Piano KW",
        "credit": "Gonzalo and Roberto / FreePats; recorded Kawai upright,2017; edited by Roberto",
        "url": "https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html#UprightKW",
        "archive_url": "https://freepats.zenvoid.org/Piano/UprightPianoKW/UprightPianoKW-SFZ-20220221.7z",
    },
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_pcm(path):
    with wave.open(str(path), "rb") as wav:
        rate, channels, width = wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
        raw = wav.readframes(wav.getnframes())
    if width == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768
    elif width == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        values = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        data = ((values ^ 0x800000) - 0x800000).astype(np.float64) / 8388608
    elif width == 4:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648
    else:
        raise ValueError(f"Unsupported recorded PCM width {width}: {path}")
    return data.reshape(-1, channels), rate


def parse_sfz(path):
    text = re.sub(r"//[^\n]*", "", path.read_text(encoding="utf8"))
    blocks = re.split(r"<(global|group|region)>", text)
    global_controls, group_controls, regions = {}, {}, []
    for kind, body in zip(blocks[1::2], blocks[2::2]):
        controls = dict(re.findall(r"(\w+)=([^\s<>]+)", body))
        if kind == "global":
            global_controls = controls
        elif kind == "group":
            group_controls = controls
        else:
            region = {**global_controls, **group_controls, **controls}
            if "sample" not in region:
                raise ValueError(f"Region without sample: {path}")
            regions.append(region)
    if not regions:
        raise ValueError(f"No recorded regions: {path}")
    return regions


def select_region(regions, note, velocity=64):
    choices = [r for r in regions
               if int(r.get("lokey", r.get("key", 0))) <= note <= int(r.get("hikey", r.get("key", 127)))
               and int(r.get("lovel", 0)) <= velocity <= int(r.get("hivel", 127))]
    if len(choices) != 1:
        raise ValueError(f"Expected one source for MIDI{note}/velocity{velocity}, found {len(choices)}")
    return choices[0]


def resample(data, count):
    """Band-limited Fourier resampling; correctly split/merge the real Nyquist bin."""
    original = len(data)
    if original == count:
        return data.copy()
    spectrum = np.fft.rfft(data, axis=0)
    target = np.zeros((count // 2 + 1, data.shape[1]), dtype=complex)
    common = min(original, count)
    target[:common // 2 + 1] = spectrum[:common // 2 + 1]
    if common % 2 == 0:
        target[common // 2] *= .5 if count > original else 2
    return np.fft.irfft(target, n=count, axis=0) * (count / original)


def extend_loop(data, start, end, length, rate, crossfade=.04):
    if not 0 <= start < end < len(data):
        raise ValueError(f"Invalid source loop {start}:{end} for {len(data)} frames")
    if length <= end + 1:
        return data[:length].copy()
    loop = data[start:end + 1]
    overlap = min(round(rate * crossfade), len(loop) // 8)
    result = np.empty((length, data.shape[1]))
    cursor = end + 1
    result[:cursor] = data[:cursor]
    while cursor < length:
        blend = np.linspace(0, 1, overlap)[:, None]
        result[cursor - overlap:cursor] = (
            result[cursor - overlap:cursor] * (1 - blend) + loop[:overlap] * blend)
        size = min(len(loop) - overlap, length - cursor)
        result[cursor:cursor + size] = loop[overlap:overlap + size]
        cursor += size
    return result


@lru_cache(maxsize=16)
def bank_sources():
    result = {}
    for instrument, library in LIBRARIES.items():
        directory = SOURCES / library["folder"]
        archive = SOURCES / (library["folder"] + ".7z")
        license_path = directory / "cc0.txt"
        license_text = license_path.read_text(encoding="utf8")
        if "CC0" not in license_text:
            raise ValueError(f"Missing expected CC0 notice: {license_path}")
        result[instrument] = {
            **library, "license": "CC0-1.0",
            "archive_sha256": digest(archive),
            "sfz_sha256": digest(directory / library["sfz"]),
            "license_file": str(license_path.relative_to(ROOT)),
            "license_sha256": digest(license_path),
            "recorded_files": {str(path.relative_to(directory)): digest(path)
                               for path in sorted((directory / "samples").glob("*.wav"))},
        }
    descriptor = bowed_descriptor()
    for record in [*descriptor["samples"], *descriptor["source_documents"]]:
        if digest(BOWED / record["local_path"]) != record["sha256"]:
            raise ValueError(f"Changed bowed source {record['local_path']}")
    result["bowed"] = {
        **descriptor["library"], "descriptor_file": str((BOWED / "bowed-recordings.json").relative_to(ROOT)),
        "descriptor_sha256": digest(BOWED / "bowed-recordings.json"),
        "recorded_files": {record["local_path"]: record["sha256"] for record in descriptor["samples"]},
        "license_file": str((BOWED / "originals" / "LICENSE").relative_to(ROOT)),
    }
    return result


@lru_cache(maxsize=1)
def bowed_descriptor():
    result = json.loads((BOWED / "bowed-recordings.json").read_text(encoding="utf8"))
    if result["library"]["license"] != "CC0-1.0" or "CC0" not in (BOWED / "originals" / "LICENSE").read_text():
        raise ValueError("Recorded bowed library lacks expected CC0 provenance")
    return result


def select_sustain_window(data, rate):
    block = round(rate / 4)
    envelope = np.array([np.sqrt(np.mean(data[i:i + block] ** 2))
                         for i in range(0, len(data) - block + 1, block)])
    candidates = []
    # Inspect a three-second stable body, excluding the first second and final two seconds.
    for start in range(4, len(envelope) - 8 - 12 + 1):
        body = envelope[start:start + 12]
        if np.min(body) < .18 * np.max(envelope):
            continue
        logs = np.log(np.maximum(body, 1e-12))
        cost = np.std(logs) + .5 * abs(logs[0] - logs[-1])
        candidates.append((float(cost), start))
    if not candidates:
        raise ValueError("No sufficiently steady, non-tail bowed sustain region")
    cost, start = min(candidates)
    return start * block, (start + 12) * block - 1, cost


def bowed_mapping(instrument, note):
    descriptor = bowed_descriptor()
    if instrument not in {"strings", "cello"}:
        raise ValueError(f"Not a bowed instrument: {instrument}")
    mappings = [m for m in descriptor["instrument_key_maps"][instrument] if m["midi"] == note]
    if len(mappings) > 1:
        raise ValueError(f"Duplicate recorded bowed maps for {instrument}/{note}")
    if mappings:
        return {**mappings[0], "mapping_policy": "preserved archived explicit mapping"}
    family = "Cello" if instrument == "cello" or note < 48 else "Viola" if note <= 60 else "Violin"
    sfz = BOWED / "originals" / f"{family}EnsSusVib-Quiet.sfz"
    region = select_region(parse_sfz(sfz), note)
    default_path = re.search(r"(?m)^\s*default_path=([^\r\n]+)", sfz.read_text(encoding="utf8"))
    if not default_path:
        raise ValueError(f"Bowed SFZ has no explicit sample directory: {sfz}")
    path = (sfz.parent / default_path.group(1).strip() / region["sample"]).resolve()
    if not path.is_relative_to(BOWED.resolve()):
        raise ValueError("Bowed SFZ sample escapes its archived library")
    local_path = str(path.relative_to(BOWED))
    records = [record for record in descriptor["samples"]
               if record["local_path"].casefold() == local_path.casefold()]
    if len(records) != 1 or not path.is_file():
        raise ValueError(f"Required SFZ source was not acquired: {local_path}")
    if digest(path) != records[0]["sha256"]:
        raise ValueError(f"Changed recorded source: {local_path}")
    root = int(region["pitch_keycenter"])
    if abs(note - root) > 2 or float(region.get("tune", 0)) != 0:
        raise ValueError(f"Unsupported bowed transposition/tuning for MIDI{note}")
    return {
        "midi": note, "local_path": local_path, "source_root_midi": root,
        "transpose_semitones": note - root, "playback_rate_from_original": 2 ** ((note - root) / 12),
        "source_region_lokey": int(region["lokey"]), "source_region_hikey": int(region["hikey"]),
        "sfz_volume_db": float(region.get("volume", 0)),
        "mapping_policy": "additional pitch selected from original quiet SFZ and acquired hash-verified recording",
        "source_sfz": str(sfz.relative_to(ROOT)), "source_sfz_sha256": digest(sfz),
    }


def bowed_sample(instrument, note):
    descriptor = bowed_descriptor()
    mapping = bowed_mapping(instrument, note)
    path = (BOWED / mapping["local_path"]).resolve()
    if not path.is_relative_to(BOWED.resolve()):
        raise ValueError("Bowed sample escapes its archived library")
    data, rate = read_pcm(path)
    original_seconds = len(data) / rate
    ratio = mapping["playback_rate_from_original"]
    start, end, stability = select_sustain_window(data, rate)
    data = extend_loop(data, start, end, round(16 * rate * ratio), rate, crossfade=.35)
    fade = round(.025 * rate)
    data[:round(.001 * rate)] *= np.linspace(0, 1, round(.001 * rate))[:, None]
    data[-fade:] *= np.linspace(1, 0, fade)[:, None]
    frequencies = np.fft.rfftfreq(len(data), 1 / rate)
    shaping = (frequencies / np.maximum(frequencies + 25, 1)) ** 2
    shaping /= np.sqrt(1 + (frequencies / 9000) ** 4)
    data = np.fft.irfft(np.fft.rfft(data, axis=0) * shaping[:, None], n=len(data), axis=0)
    data = resample(data, round(len(data) * RATE / rate / ratio))
    data[:round(.001 * RATE)] *= np.linspace(0, 1, round(.001 * RATE))[:, None]
    data[-round(.025 * RATE):] *= np.linspace(1, 0, round(.025 * RATE))[:, None]
    peak = float(np.max(np.abs(data)))
    if not np.isfinite(data).all() or peak < 1e-5:
        raise ValueError(f"Invalid bowed sample {path}")
    target = .60 if instrument == "cello" else .50
    pcm = np.rint(data * (target / peak) * 32767).astype("<i2")
    return pcm, {
        "origin": "recorded-instrument", "library": descriptor["library"]["name"], "license": "CC0-1.0",
        "source_file": str(path.relative_to(ROOT)), "source_sha256": digest(path),
        "source_midi": mapping["source_root_midi"], "transpose_semitones": mapping["transpose_semitones"],
        "source_sample_rate": rate, "source_seconds": original_seconds,
        "sample_rate": RATE, "channels": pcm.shape[1], "bits": 16,
        "velocity_layer": "quiet-v1", "ensemble_not_solo": True, "decay_policy": "prepared-crossfaded-sustain",
        "sfz_volume_db": mapping["sfz_volume_db"], "sfz_gain_applied": False,
        "source_mapping": {key: mapping[key] for key in
                           ["mapping_policy", "source_region_lokey", "source_region_hikey",
                            "source_sfz", "source_sfz_sha256"] if key in mapping},
        "created_sustain_loop": {"start_frame": start, "end_frame": end, "source_rate": rate,
                                 "crossfade_seconds": .35, "log_rms_stability_cost": stability,
                                 "published_by_library": False},
        "processing": ["recorded quiet bowed section, native attack retained",
                       "locally prepared350ms-crossfaded sustain from a measured stable three-second body",
                       "band-limited pitch/rate conversion", "conservative peak calibration replaces SFZ gain compensation"],
        "tail_fade_seconds": .025,
    }


def recorded_sample(instrument, note):
    if instrument in {"strings", "cello"}:
        return bowed_sample(instrument, note)
    family = "piano" if instrument == "piano" else "guitar"
    library = LIBRARIES[family]
    directory = SOURCES / library["folder"]
    region = select_region(parse_sfz(directory / library["sfz"]), note)
    path = (directory / region["sample"].replace("/", "\\")).resolve()
    if not path.is_relative_to(directory.resolve()):
        raise ValueError("Sample path escapes its licensed library")
    data, rate = read_pcm(path)
    original_seconds = len(data) / rate
    root = int(region.get("pitch_keycenter", region.get("key")))
    ratio = 2 ** ((note - root) / 12)
    processing = ["quiet recorded velocity layer", "band-limited pitch/rate conversion", "conservative peak calibration"]
    policy = "recorded-natural-decay"
    if family == "piano" and region.get("loop_mode") == "loop_continuous":
        start, end = int(region["loop_start"]), int(region["loop_end"])
        data = extend_loop(data, start, end, max(len(data), round(16 * rate * ratio)), rate)
        # Let the recorded resonance diminish instead of turning its sustain into an organ.
        t = np.arange(len(data)) / rate
        data *= np.exp(-np.maximum(t - end / rate, 0) / 7)[:, None]
        processing.append("published SFZ sustain loop,40ms crossfade, additional exponential decay")
        policy = "published-sustain-loop"
    fade = min(round(.025 * rate), len(data) // 10)
    data[-fade:] *= np.linspace(1, 0, fade)[:, None]
    data[:max(1, round(.0007 * rate))] *= np.linspace(0, 1, max(1, round(.0007 * rate)))[:, None]
    cutoff = float(region.get("cutoff", 13000))
    frequencies = np.fft.rfftfreq(len(data), 1 / rate)
    shaping = (frequencies / np.maximum(frequencies + 20, 1)) ** 2
    shaping /= np.sqrt(1 + (frequencies / cutoff) ** 4)
    if instrument == "harmonic":
        shaping /= np.sqrt(1 + (frequencies / 4800) ** 4)
        processing.append("soft upper-register guitar derivative; not a separately recorded natural harmonic")
    data = np.fft.irfft(np.fft.rfft(data, axis=0) * shaping[:, None], n=len(data), axis=0)
    data = resample(data, round(len(data) * RATE / rate / ratio))
    if instrument == "reverse":
        data = data[::-1].copy()
        processing.append("recorded guitar reversed; no artificial sustain extension")
    fade = min(round(.025 * RATE), len(data) // 10)
    data[:round(.001 * RATE)] *= np.linspace(0, 1, round(.001 * RATE))[:, None]
    data[-fade:] *= np.linspace(1, 0, fade)[:, None]
    peak = float(np.max(np.abs(data)))
    if not np.isfinite(data).all() or peak < 1e-5:
        raise ValueError(f"Invalid acoustic source {path}")
    target = {"guitar": .8, "piano": .75, "harmonic": .65, "reverse": .55}[instrument]
    data *= target / peak
    pcm = np.rint(data * 32767).astype("<i2")
    metadata = {
        "origin": "recorded-instrument", "library": library["title"], "license": "CC0-1.0",
        "source_file": str(path.relative_to(ROOT)), "source_sha256": digest(path),
        "source_midi": root, "transpose_semitones": note - root,
        "source_sample_rate": rate, "source_seconds": original_seconds,
        "sample_rate": RATE, "channels": pcm.shape[1], "bits": 16,
        "velocity_layer": 64, "decay_policy": policy, "processing": processing,
        "tail_fade_seconds": .025,
    }
    if policy == "published-sustain-loop":
        metadata["source_loop"] = [int(region["loop_start"]), int(region["loop_end"])]
    return pcm, metadata
