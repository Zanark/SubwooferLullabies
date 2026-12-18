import unittest
from pathlib import Path

import numpy as np

from acoustic_bank import (LIBRARIES, SOURCES, bowed_mapping, extend_loop, parse_sfz, read_pcm,
                           recorded_sample, resample, select_region)


class AcousticBankTests(unittest.TestCase):
    def test_bandlimited_resampling_preserves_amplitude_and_pitch(self):
        signal = np.sin(2 * np.pi * 128 * np.arange(4096) / 4096)[:, None]
        for count in [2048, 8192]:
            output = resample(signal, count)[:, 0]
            self.assertAlmostEqual(float(np.max(output)), 1, places=10)
            self.assertEqual(int(np.argmax(np.abs(np.fft.rfft(output)))), 128)

    def test_real_nyquist_split(self):
        signal = (-1.0) ** np.arange(1024)
        output = resample(signal[:, None], 2048)[:, 0]
        np.testing.assert_allclose(output[::2], signal, atol=1e-12)
        np.testing.assert_allclose(output[1::2], 0, atol=1e-12)

    def test_sfz_uses_explicit_key_centers_and_soft_velocity(self):
        library = LIBRARIES["piano"]
        regions = parse_sfz(SOURCES / library["folder"] / library["sfz"])
        region = select_region(regions, 62)
        self.assertEqual(region["pitch_keycenter"], "63")
        self.assertTrue(region["sample"].endswith("D#4vL.wav"))
        self.assertEqual(region["loop_start"], "111422")
        self.assertTrue(select_region(regions, 62, 110)["sample"].endswith("D#4vH.wav"))

    def test_actual_stereo_24_bit_recording_decodes(self):
        path = SOURCES / LIBRARIES["piano"]["folder"] / "samples" / "A4vL.wav"
        data, rate = read_pcm(path)
        self.assertEqual(data.shape, (94541, 2))
        self.assertEqual(rate, 44100)
        self.assertGreater(float(np.max(np.abs(data))), .01)
        self.assertLessEqual(float(np.max(np.abs(data))), 1)

    def test_loop_keeps_attack_and_rejects_invalid_points(self):
        data = np.sin(np.arange(12000)[:, None] * .1)
        output = extend_loop(data, 2000, 11000, 30000, 44100)
        np.testing.assert_array_equal(output[:9000], data[:9000])
        self.assertEqual(len(output), 30000)
        with self.assertRaises(ValueError):
            extend_loop(data, 100, 14000, 30000, 44100)

    def test_guitar_keeps_natural_decay_and_piano_uses_published_loop(self):
        guitar, guitar_meta = recorded_sample("guitar", 69)
        piano, piano_meta = recorded_sample("piano", 62)
        self.assertEqual(guitar_meta["decay_policy"], "recorded-natural-decay")
        self.assertAlmostEqual(len(guitar) / 48000, guitar_meta["source_seconds"], places=4)
        self.assertEqual(piano_meta["decay_policy"], "published-sustain-loop")
        self.assertEqual(piano_meta["transpose_semitones"], -1)
        self.assertAlmostEqual(len(piano) / 48000, 16, places=4)
        self.assertEqual(guitar_meta["origin"], "recorded-instrument")
        self.assertEqual(piano_meta["channels"], 2)
        self.assertTrue(np.all(piano[-1] == 0))
        self.assertTrue(Path(SOURCES.parent.parent / piano_meta["source_file"]).is_file())

    def test_bowed_sections_have_documented_prepared_sustain(self):
        for instrument, note in [("strings", 43), ("strings", 60), ("strings", 79), ("cello", 45)]:
            pcm, meta = recorded_sample(instrument, note)
            self.assertEqual(pcm.shape, (16 * 48000, 2))
            self.assertFalse(meta["created_sustain_loop"]["published_by_library"])
            self.assertEqual(meta["created_sustain_loop"]["crossfade_seconds"], .35)
            self.assertLessEqual(abs(meta["transpose_semitones"]), 2)
            self.assertTrue(meta["ensemble_not_solo"])
            self.assertTrue(np.all(pcm[-1] == 0))

    def test_additional_bowed_accidentals_follow_archived_sfz(self):
        for instrument, note, root in [("cello", 61, 60), ("cello", 51, 50),
                                       ("strings", 63, 62), ("strings", 70, 69)]:
            mapping = bowed_mapping(instrument, note)
            self.assertEqual(mapping["source_root_midi"], root)
            self.assertLessEqual(mapping["source_region_lokey"], note)
            self.assertGreaterEqual(mapping["source_region_hikey"], note)
            self.assertEqual(mapping["transpose_semitones"], note - root)
            self.assertIn("source_sfz_sha256", mapping)
            self.assertIn("hash-verified", mapping["mapping_policy"])

    def test_unacquired_bowed_sources_do_not_become_synthetic_fallbacks(self):
        with self.assertRaisesRegex(ValueError, "not acquired"):
            bowed_mapping("cello", 71)
        with self.assertRaisesRegex(ValueError, "Not a bowed instrument"):
            bowed_mapping("piano", 61)

    def test_existing_bowed_mapping_remains_unchanged(self):
        mapping = bowed_mapping("strings", 55)
        self.assertEqual(mapping["source_root_midi"], 57)
        self.assertEqual(mapping["transpose_semitones"], -2)
        self.assertEqual(mapping["mapping_policy"], "preserved archived explicit mapping")


if __name__ == "__main__":
    unittest.main()
