"""PC observer contract checks using synthetic register snapshots."""

import asyncio
import contextlib
import io
import json
import socket
import unittest

from pymodbus.server import ModbusTcpServer

from pi_plc_prep.bridge import modbus_device
from pi_plc_prep.pc_probe import ProbeTracker, read_registers, run


def registers(seq=1, boot=7, age=50, quality=1, roi=1, candidate=1):
    return [1, quality, 1, 1, candidate, age, 50, 0, seq,
            seq >> 16, seq & 0xFFFF, roi, boot]


class ProbeTests(unittest.TestCase):
    def test_requires_advancing_sequence_before_candidate_is_observed(self):
        tracker = ProbeTracker()
        self.assertFalse(tracker.observe(registers(1), 1000)["vision_usable"])
        state = tracker.observe(registers(2), 1200)
        self.assertTrue(state["stream_live"])
        self.assertTrue(state["vision_usable"])
        self.assertTrue(state["motion_candidate_observed"])

    def test_frozen_sequence_and_old_frame_are_rejected(self):
        tracker = ProbeTracker()
        tracker.observe(registers(1), 1000)
        tracker.observe(registers(2), 1200)
        self.assertFalse(tracker.observe(registers(2), 2301)["vision_usable"])
        self.assertFalse(tracker.observe(registers(3, age=600), 2400)["vision_usable"])

    def test_boot_change_and_disconnect_require_fresh_progress(self):
        tracker = ProbeTracker()
        tracker.observe(registers(1), 1000)
        tracker.observe(registers(2), 1200)
        self.assertFalse(tracker.observe(registers(1, boot=8), 1300)["vision_usable"])
        self.assertTrue(tracker.observe(registers(2, boot=8), 1400)["vision_usable"])
        self.assertFalse(tracker.disconnect("LINK_LOST")["vision_usable"])
        self.assertFalse(tracker.observe(registers(3, boot=8), 1500)["vision_usable"])

    def test_regressed_sequence_is_not_fresh_progress(self):
        tracker = ProbeTracker()
        tracker.observe(registers(10), 1000)
        self.assertTrue(tracker.observe(registers(11), 1200)["vision_usable"])
        self.assertFalse(tracker.observe(registers(3), 1300)["vision_usable"])
        self.assertFalse(tracker.observe(registers(4), 1400)["vision_usable"])
        self.assertFalse(tracker.observe(registers(11), 1500)["vision_usable"])
        self.assertTrue(tracker.observe(registers(12), 1600)["vision_usable"])

    def test_zero_sequence_or_boot_tag_needs_new_baseline(self):
        tracker = ProbeTracker()
        tracker.observe(registers(10), 1000)
        self.assertTrue(tracker.observe(registers(11), 1200)["vision_usable"])
        self.assertFalse(tracker.observe(registers(0), 1300)["vision_usable"])
        self.assertFalse(tracker.observe(registers(1), 1400)["vision_usable"])
        self.assertTrue(tracker.observe(registers(2), 1500)["vision_usable"])
        self.assertFalse(tracker.observe(registers(3, boot=0), 1600)["vision_usable"])
        self.assertFalse(tracker.observe(registers(4), 1700)["vision_usable"])
        self.assertTrue(tracker.observe(registers(5), 1800)["vision_usable"])

    def test_invalid_roi_quality_and_registers_fail_closed(self):
        tracker = ProbeTracker()
        tracker.observe(registers(1), 1000)
        self.assertFalse(tracker.observe(registers(2, roi=0), 1200)["vision_usable"])
        self.assertFalse(tracker.observe(registers(3, quality=5), 1300)["vision_usable"])
        self.assertFalse(tracker.observe(registers(4, age=65535), 1400)["vision_usable"])
        self.assertFalse(tracker.observe([1, 2], 1500)["link_ok"])
        self.assertFalse(tracker.observe(None, 1501)["link_ok"])
        self.assertFalse(tracker.observe(registers(5), 1600)["vision_usable"])


class ProbeNetworkTests(unittest.IsolatedAsyncioTestCase):
    async def test_probe_reads_local_modbus_registers(self):
        class Bridge:
            def registers(self):
                return registers(seq=42, roi=0, candidate=0)

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = ModbusTcpServer(modbus_device(Bridge()), address=("127.0.0.1", port))
        try:
            await server.serve_forever(background=True)
            result = await read_registers(port)
            self.assertEqual(result, registers(seq=42, roi=0, candidate=0))
        finally:
            await server.shutdown()

    async def test_closed_tunnel_fails_without_stale_vision(self):
        async def close_immediately(reader, writer):
            writer.close()
            await writer.wait_closed()

        server = await asyncio.start_server(close_immediately, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        output = io.StringIO()
        tracker = ProbeTracker()
        tracker.observe(registers(1), 1000)
        self.assertTrue(tracker.observe(registers(2), 1200)["vision_usable"])
        try:
            with contextlib.redirect_stdout(output):
                exit_code = await run(port, 500, True, tracker)
            self.assertEqual(exit_code, 1)
            status = json.loads(output.getvalue().strip().splitlines()[-1])
            self.assertFalse(status["link_ok"])
            self.assertFalse(status["vision_usable"])
            self.assertFalse(status["motion_candidate_observed"])
        finally:
            server.close()
            await server.wait_closed()


if __name__ == "__main__":
    unittest.main()
