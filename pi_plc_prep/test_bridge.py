"""Synthetic-frame checks; no real video is saved or used by these tests."""

import asyncio
import json
import socket
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np
from pymodbus.client import AsyncModbusTcpClient
from pymodbus.server import ModbusTcpServer

from pi_plc_prep.bridge import (
    Config, QUALITY_GOOD, QUALITY_STALE, QUALITY_UNAVAILABLE,
    VisionBridge, modbus_device,
)


class FakeCapture:
    def __init__(self, clock):
        self.clock = clock
        self.frame_id = 0
        self.jpeg = None

    def set_frame(self, frame):
        self.frame_id += 1
        self.jpeg = cv2.imencode(".jpg", frame)[1].tobytes()

    def read(self, with_image=False):
        return {"quality": "GOOD", "frame_id": self.frame_id,
                "published_ms": self.clock[0], "bytes": len(self.jpeg)}, self.jpeg


def frame(shift=None):
    image = np.zeros((240, 320), dtype=np.uint8)
    if shift is not None:
        cv2.rectangle(image, (115 + shift, 90), (175 + shift, 150), 255, -1)
    return image


class BridgeTests(unittest.TestCase):
    def test_boot_tag_never_uses_zero(self):
        clock = [1000]
        with patch("pi_plc_prep.bridge.uuid.uuid4", side_effect=(
            SimpleNamespace(int=0), SimpleNamespace(int=7),
        )) as generate:
            bridge = VisionBridge(Config(), FakeCapture(clock), lambda: clock[0])
        self.assertEqual(bridge.boot_tag, 7)
        self.assertEqual(generate.call_count, 2)

    def test_config_requires_explicit_roi_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "config.json"
            filename.write_text(json.dumps({"roi": [0.25, 0.25, 0.5, 0.5]}))
            self.assertFalse(Config.load(filename).roi_verified)
            filename.write_text(json.dumps({"roi": [0.8, 0.8, 0.5, 0.5]}))
            with self.assertRaises(ValueError):
                Config.load(filename)

    def test_motion_needs_fresh_verified_roi_and_debounce(self):
        clock = [1000]
        source = FakeCapture(clock)
        bridge = VisionBridge(Config(roi_verified=True), source, lambda: clock[0])
        for image in (frame(), frame(0), frame(20)):
            source.set_frame(image)
            bridge.step()
            clock[0] += 20
        state = bridge.snapshot()
        self.assertEqual(state["quality_code"], QUALITY_GOOD)
        self.assertTrue(state["motion_candidate"])
        self.assertGreater(state["motion_score_permille"], 30)
        self.assertEqual(state["sample_seq"], 3)
        bridge.step()
        self.assertEqual(bridge.snapshot()["sample_seq"], 3)
        clock[0] += 600
        self.assertEqual(bridge.snapshot()["quality_code"], QUALITY_STALE)
        self.assertFalse(bridge.snapshot()["motion_candidate"])

    def test_unverified_roi_cannot_assert_motion(self):
        clock = [1000]
        source = FakeCapture(clock)
        bridge = VisionBridge(Config(), source, lambda: clock[0])
        for image in (frame(), frame(0), frame(20)):
            source.set_frame(image)
            bridge.step()
            clock[0] += 20
        self.assertTrue(bridge.snapshot()["camera_ready"])
        self.assertFalse(bridge.snapshot()["vision_valid"])
        self.assertFalse(bridge.snapshot()["motion_candidate"])
        self.assertEqual(bridge.registers()[3:5], [0, 0])

    def test_capture_loss_clears_existing_motion_candidate(self):
        clock = [1000]
        source = FakeCapture(clock)
        bridge = VisionBridge(Config(roi_verified=True), source, lambda: clock[0])
        for image in (frame(), frame(0), frame(20)):
            source.set_frame(image)
            bridge.step()
            clock[0] += 20
        self.assertTrue(bridge.snapshot()["motion_candidate"])
        source.read = lambda with_image=False: ({"quality": "UNAVAILABLE"}, None)
        bridge.step()
        state = bridge.snapshot()
        self.assertEqual(state["quality_code"], QUALITY_UNAVAILABLE)
        self.assertFalse(state["camera_ready"])
        self.assertFalse(state["vision_valid"])
        self.assertFalse(state["motion_candidate"])
        self.assertIsNone(state["frame_age_ms"])
        self.assertEqual(state["motion_score_permille"], 0)

    def test_full_frame_lighting_change_is_rejected(self):
        clock = [1000]
        source = FakeCapture(clock)
        bridge = VisionBridge(Config(roi_verified=True), source, lambda: clock[0])
        source.set_frame(frame())
        bridge.step()
        source.set_frame(np.full((240, 320), 120, dtype=np.uint8))
        bridge.step()
        self.assertTrue(bridge.snapshot()["lighting_change"])
        self.assertTrue(bridge.snapshot()["camera_ready"])
        self.assertFalse(bridge.snapshot()["vision_valid"])

    def test_invalid_publication_time_cannot_validate_vision(self):
        clock = [1000]
        source = FakeCapture(clock)
        source.set_frame(frame())
        bridge = VisionBridge(Config(roi_verified=True), source, lambda: clock[0])
        for published in (1100, float("nan"), -1):
            source.read = lambda with_image=False, value=published: (
                {"quality": "GOOD", "frame_id": 1, "published_ms": value}, source.jpeg
            )
            bridge.step()
            state = bridge.snapshot()
            self.assertFalse(state["camera_ready"])
            self.assertFalse(state["vision_valid"])
            self.assertFalse(state["motion_candidate"])
            self.assertEqual(state["sample_seq"], 0)


class ModbusTests(unittest.IsolatedAsyncioTestCase):
    async def test_read_only_registers(self):
        clock = [time.monotonic() * 1000]
        source = FakeCapture(clock)
        source.set_frame(frame())
        bridge = VisionBridge(Config(), source, lambda: clock[0])
        bridge.step()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = ModbusTcpServer(modbus_device(bridge), address=("127.0.0.1", port))
        client = AsyncModbusTcpClient("127.0.0.1", port=port, timeout=1, retries=0)
        try:
            await server.serve_forever(background=True)
            self.assertTrue(await client.connect())
            read = await client.read_holding_registers(address=0, count=13, device_id=1)
            self.assertFalse(read.isError())
            self.assertEqual(read.registers[0:5], [1, QUALITY_GOOD, 1, 0, 0])
            write = await client.write_register(address=4, value=1, device_id=1)
            self.assertTrue(write.isError())
            reread = await client.read_holding_registers(address=4, count=1, device_id=1)
            self.assertEqual(reread.registers, [0])
        finally:
            client.close()
            await server.shutdown()


if __name__ == "__main__":
    unittest.main()
