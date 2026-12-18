"""Build the recorded acoustic foreground and deterministic supporting textures."""
import argparse
import hashlib
import json
from pathlib import Path
import wave

import numpy as np
from acoustic_bank import RECORDED, bank_sources, recorded_sample

ROOT = Path(__file__).resolve().parents[1]
RATE = 32000
VERSION = 1
LENGTHS = {
    "piano": 42, "rhodes": 38, "guitar": 20, "harmonic": 18, "reverse": 8,
    "bass": 48, "sub": 48, "pad": 48, "strings": 48, "cello": 48, "bell": 15,
    "kick": 1.2, "snare": 1.2, "hat": .5, "brush": 1.5, "room": 12, "noise": 12,
}
UNPITCHED = {"kick", "snare", "hat", "brush", "room", "noise"}


def colored_noise(size, rng, color=1.0, highpass=25, lowpass=12000):
    frequencies = np.fft.rfftfreq(size, 1 / RATE)
    spectrum = np.fft.rfft(rng.normal(size=size))
    shape = np.maximum(frequencies, 30) ** (-color / 2)
    shape *= (frequencies / np.maximum(frequencies + highpass, 1)) ** 2
    shape *= np.exp(-(frequencies / lowpass) ** 4)
    result = np.fft.irfft(spectrum * shape, n=size)
    return result / max(np.std(result), 1e-10)


def pitched(instrument, note, t, rng):
    f = 440 * 2 ** ((note - 69) / 12)
    wave_out = np.zeros(len(t))
    if instrument in {"guitar", "harmonic", "reverse", "piano"}:
        guitar = instrument != "piano"
        count = min(44 if guitar else 54, int(RATE * .44 / f))
        for harmonic in range(1, count + 1):
            dispersion = .000018 if guitar else .00012 * (f / 261.6) ** .35
            frequency = f * harmonic * np.sqrt(1 + dispersion * harmonic ** 2)
            if frequency >= RATE * .46:
                continue
            pluck = np.sin(np.pi * harmonic * .21) if guitar else 1
            amp = pluck / harmonic ** (1.18 if guitar else 1.35)
            if instrument == "harmonic":
                amp *= 1 if harmonic % 2 else .14
            decay = (4.8 if guitar else 7.5) * (261.6 / f) ** .30 / harmonic ** .46
            if instrument == "piano":
                env = .78 * np.exp(-t / decay) + .22 * np.exp(-t / (decay * 3.8))
                unison = (.56 * np.sin(2 * np.pi * frequency * t)
                          + .27 * np.sin(2 * np.pi * frequency * 1.00065 * t + .06)
                          + .17 * np.sin(2 * np.pi * frequency * .99945 * t - .04))
            else:
                env = np.exp(-t / decay)
                phase = 2 * np.pi * frequency * t + .014 * np.exp(-t * 12) * np.sin(2 * np.pi * 48 * t)
                unison = np.sin(phase + harmonic * .07)
            wave_out += amp * env * unison
        transient = colored_noise(len(t), rng, .6, 600, 7000)
        wave_out += transient * (.012 if guitar else .022) * np.exp(-t / .012)
        if guitar:
            for body_f, amp in [(108, .018), (212, .012), (420, .006)]:
                wave_out += amp * np.sin(2 * np.pi * body_f * t) * np.exp(-t / .1)
        wave_out *= 1 - np.exp(-t / .002)
        if instrument == "reverse":
            wave_out = wave_out[::-1].copy()
            wave_out *= np.sin(np.pi * np.minimum(t / t[-1], 1)) ** .6
    elif instrument == "rhodes":
        phase = 2 * np.pi * f * t
        modulation = 1.7 * np.exp(-t / .32) + .12
        wave_out = np.sin(phase + modulation * np.sin(phase * 2.001))
        wave_out *= .65 * np.exp(-t / 3.4) + .35 * np.exp(-t / 13)
        wave_out += .10 * np.sin(phase * 7.003) * np.exp(-t / .16)
        wave_out *= (1 - np.exp(-t / .003)) * (1 + .024 * np.sin(2 * np.pi * 4.2 * t))
    elif instrument == "bell":
        for ratio, amp, decay in [(1, 1, 3.4), (2.756, .25, 1.5), (5.404, .11, .75), (8.933, .04, .35)]:
            if ratio * f < RATE * .44:
                wave_out += amp * np.sin(2 * np.pi * ratio * f * t) * np.exp(-t / decay)
        wave_out *= 1 - np.exp(-t / .001)
    else:
        harmonics = {"bass": 12, "sub": 3, "pad": 10, "strings": 26, "cello": 24}[instrument]
        for harmonic in range(1, harmonics + 1):
            if harmonic * f > RATE * .42:
                continue
            brightness = {"bass": 2.1, "sub": 3.5, "pad": 2.2, "strings": 1.65, "cello": 1.7}[instrument]
            amp = harmonic ** -brightness
            if instrument in {"strings", "cello"}:
                resonance = (1 + 1.4 * np.exp(-((harmonic * f - 480) / 240) ** 2)
                             + .7 * np.exp(-((harmonic * f - 1250) / 420) ** 2))
                amp *= resonance
            vibrato = .20 * (1 - np.exp(-t / .9)) * np.sin(2 * np.pi * 4.8 * t) if instrument in {"strings", "cello"} else 0
            phase = 2 * np.pi * harmonic * f * t + vibrato
            voice = np.sin(phase)
            if instrument in {"pad", "strings"}:
                voice = (.50 * voice + .26 * np.sin(phase * 1.0012 + .08)
                         + .24 * np.sin(phase * .9988 - .09))
            wave_out += amp * voice
        if instrument == "bass":
            wave_out *= .56 * np.exp(-t / 1.2) + .44 * np.exp(-t / 16)
        if instrument == "cello":
            wave_out += colored_noise(len(t), rng, 1.7, 180, 2800) * .011
        wave_out *= 1 - np.exp(-t / (.008 if instrument in {"bass", "sub"} else .05))
    return wave_out


def synth(instrument, note):
    seed = int.from_bytes(hashlib.sha256(f"almost-us:{VERSION}:{instrument}:{note}".encode()).digest()[:8], "little")
    rng = np.random.default_rng(seed)
    count = round(LENGTHS[instrument] * RATE)
    t = np.arange(count) / RATE
    if instrument == "kick":
        phase = 2 * np.pi * (49 * t + 2.2 * (1 - np.exp(-t * 40)))
        out = np.sin(phase) * np.exp(-t * 8) + .012 * rng.normal(size=count) * np.exp(-t * 180)
    elif instrument in {"snare", "hat", "brush"}:
        hp, lp, decay = {"snare": (900, 8200, .095), "hat": (4800, 12500, .035), "brush": (1100, 8500, .21)}[instrument]
        out = colored_noise(count, rng, .3, hp, lp) * np.exp(-t / decay)
        if instrument == "snare":
            out += .48 * np.sin(2 * np.pi * 185 * t) * np.exp(-t / .052)
        if instrument == "brush":
            out *= (1 - np.exp(-t / .018)) * (.7 + .3 * np.sin(2 * np.pi * 21 * t) ** 2)
    elif instrument in {"room", "noise"}:
        out = colored_noise(count, rng, 1.6 if instrument == "room" else .8, 65, 4300)
        out *= .86 + .09 * np.sin(2 * np.pi * .19 * t) + .05 * np.sin(2 * np.pi * .71 * t)
    else:
        out = pitched(instrument, note, t, rng)
    fade = min(round(.018 * RATE), count // 10)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    out /= max(np.max(np.abs(out)), 1e-8)
    out *= .80 if instrument not in {"room", "noise"} else .38
    return np.rint(out * 32767).astype("<i2")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--proof", action="store_true")
    args = parser.parse_args()
    requests = set()
    if args.proof:
        requests |= {(i, 60) for i in LENGTHS}
        requests |= {("guitar", n) for n in [69, 72, 74, 76]}
        requests |= {("rhodes", n) for n in [57, 60, 64, 71]}
    else:
        scores = sorted(ROOT.glob("* - */score.json"))
        if len(scores) != 13:
            raise ValueError(f"Expected13 compiled scores, found {len(scores)}")
        for path in scores:
            for event in json.loads(path.read_text(encoding="utf8"))["events"]:
                requests.add((event["instrument"], event["midi"]))
    outdir = ROOT / "samples"
    outdir.mkdir(exist_ok=True)
    manifest_path = outdir / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {
        "version": VERSION, "sample_rate": RATE, "provenance": "Original deterministic mathematical synthesis, no recordings or third-party sample inputs.",
        "generator": "tools/make_samples.py", "samples": {},
    }
    requests |= {(sample["instrument"], sample["midi"]) for sample in manifest["samples"].values()}
    provenance = bank_sources()
    synthesis_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    recording_hash = hashlib.sha256(Path(__file__).read_bytes()
        + (ROOT / "tools" / "acoustic_bank.py").read_bytes()
        + json.dumps(provenance, sort_keys=True).encode()).hexdigest()
    manifest.update({
        "version": 2, "sample_rate": None, "sample_rates": [RATE, 48000],
        "provenance": "Recorded CC0 nylon-string guitar, upright piano and bowed sections, plus original synthesized supporting textures. See each asset's origin.",
        "source_libraries": provenance,
    })
    for instrument, note in sorted(requests):
        generator_hash = recording_hash if instrument in RECORDED else synthesis_hash
        key = f"au_{instrument}_{note}"
        filename = f"{instrument}-{note}.wav"
        destination = outdir / filename
        old = manifest["samples"].get(key)
        if old and old.get("generator_sha256") == generator_hash and destination.exists():
            if hashlib.sha256(destination.read_bytes()).hexdigest() == old["sha256"]:
                continue
        if instrument in RECORDED:
            pcm, metadata = recorded_sample(instrument, note)
        else:
            pcm = synth(instrument, note)
            metadata = {"origin": "original-synthesis", "sample_rate": RATE, "channels": 1,
                        "bits": 16, "decay_policy": "generated-sustain"}
        with wave.open(str(destination), "wb") as wav:
            wav.setnchannels(metadata["channels"])
            wav.setsampwidth(2)
            wav.setframerate(metadata["sample_rate"])
            wav.writeframes(pcm.tobytes())
        manifest["samples"][key] = {"file": filename, "instrument": instrument, "midi": note,
            "seconds": len(pcm) / metadata["sample_rate"], "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
            "generator_sha256": generator_hash, **metadata}
        print(f"{key}: {len(pcm) / metadata['sample_rate']:.2f}s, {metadata['origin']}", flush=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    sample_map = {key: item["file"] for key, item in sorted(manifest["samples"].items())}
    (outdir / "strudel.json").write_text(json.dumps(sample_map, indent=2) + "\n", encoding="utf8")
    print(f"Sample bank: {len(sample_map)} local assets; recorded acoustic foreground and generated support.")


if __name__ == "__main__":
    main()
