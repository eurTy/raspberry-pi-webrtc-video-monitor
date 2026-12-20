"""Synthetic register trace shared by the PC observer and PLC references."""

from dataclasses import replace
import unittest

from pc_inspection.vision_sequence_sim import VisionSequenceSim
from pc_inspection.vision_sim import VisionSimInputs, evaluate
from pi_plc_prep.pc_probe import ProbeTracker


def registers(seq, boot=7, age=100, quality=1, roi=1, candidate=1):
    return [1, quality, 1, roi, candidate, age, 0, 0, seq & 0xFFFF,
            seq >> 16, seq & 0xFFFF, roi, boot]


class PcPlcContractTests(unittest.TestCase):
    def setUp(self):
        self.probe = ProbeTracker(max_frame_age_ms=250, freeze_timeout_ms=500)
        self.sequence = VisionSequenceSim()
        self.baseline = VisionSimInputs(
            simulated_source=True, link_ok=True, quality_code=1,
            camera_ready=True, roi_verified=True, frame_age_ms=100,
            max_frame_age_ms=250, motion_candidate=True,
        )

    def scan(self, now_ms, seq, boot=7, age=100, quality=1):
        block = registers(seq, boot=boot, age=age, quality=quality)
        observed = self.probe.observe(block, now_ms)
        freshness = self.sequence.scan(
            simulated_source=True, link_ok=observed["link_ok"],
            sample_seq=seq, boot_tag=boot, max_stall_ms=500, now_ms=now_ms,
        )
        diagnostic = evaluate(replace(
            self.baseline, link_ok=observed["link_ok"],
            quality_code=quality, frame_age_ms=age,
            sequence_advanced_within_window=
                freshness.sequence_advanced_within_window,
            boot_tag_stable=freshness.boot_tag_stable,
        ))
        self.assertEqual(observed["vision_usable"], diagnostic.sim_sample_qualified)
        return diagnostic.sim_fault_code

    def test_synthetic_progress_and_faults_agree(self):
        trace = (
            (0, 1, 7, 100, 1, 70),
            (10, 2, 7, 100, 1, 0),
            (20, 2, 7, 100, 1, 0),
            (520, 2, 7, 100, 1, 60),
            (530, 3, 7, 100, 1, 0),
            (540, 1, 7, 100, 1, 60),
            (550, 3, 7, 100, 1, 60),
            (560, 4, 7, 100, 1, 0),
            (570, 1, 8, 100, 1, 70),
            (580, 2, 8, 100, 1, 0),
            (590, 3, 8, 251, 1, 50),
            (600, 4, 8, 100, 5, 20),
            (610, 0, 8, 100, 1, 70),
            (620, 1, 8, 100, 1, 70),
            (630, 2, 8, 100, 1, 0),
            (640, 3, 0, 100, 1, 10),
            (650, 4, 8, 100, 1, 70),
            (660, 5, 8, 100, 1, 0),
        )
        for now_ms, seq, boot, age, quality, expected in trace:
            with self.subTest(now_ms=now_ms, seq=seq, boot=boot):
                self.assertEqual(self.scan(now_ms, seq, boot, age, quality), expected)


if __name__ == "__main__":
    unittest.main()
