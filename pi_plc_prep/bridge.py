"""Read existing camera shared memory and expose diagnostic Modbus registers.

This process has no actuator outputs. The Modbus server binds to loopback only.
"""

import argparse
import asyncio
import contextlib
import datetime as dt
import json
import math
import signal
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from pymodbus.constants import ExcCodes
from pymodbus.server import ModbusTcpServer
from pymodbus.simulator import DataType, SimData, SimDevice

from .protocol import (
    REGISTER_COUNT, QUALITY_DECODE_ERROR, QUALITY_GOOD,
    QUALITY_LIGHTING_CHANGE, QUALITY_NO_DATA, QUALITY_STALE,
    QUALITY_UNAVAILABLE,
)

@dataclass(frozen=True)
class Config:
    roi: tuple[float, float, float, float] = (0.25, 0.25, 0.5, 0.5)
    roi_verified: bool = False
    pixel_threshold: int = 25
    motion_permille: int = 30
    debounce_frames: int = 2
    max_frame_age_ms: int = 500

    @classmethod
    def load(cls, filename):
        data = json.loads(Path(filename).read_text(encoding="utf-8"))
        roi = tuple(float(value) for value in data["roi"])
        if len(roi) != 4:
            raise ValueError("roi requires x, y, width, height")
        x, y, width, height = roi
        if not (0 <= x < 1 and 0 <= y < 1 and width > 0 and height > 0
                and x + width <= 1 and y + height <= 1):
            raise ValueError("roi must fit within the normalized frame")
        verified = data.get("roi_verified", False)
        if not isinstance(verified, bool):
            raise ValueError("roi_verified must be a Boolean")
        threshold = int(data.get("pixel_threshold", 25))
        motion = int(data.get("motion_permille", 30))
        debounce = int(data.get("debounce_frames", 2))
        max_age = int(data.get("max_frame_age_ms", 500))
        if not (1 <= threshold <= 255 and 1 <= motion <= 1000
                and 1 <= debounce <= 20 and 50 <= max_age <= 5000):
            raise ValueError("invalid motion or freshness setting")
        return cls(roi, verified, threshold, motion, debounce, max_age)


class VisionBridge:
    def __init__(self, config, source, now_ms=None):
        self.config = config
        self.source = source
        self.now_ms = now_ms or (lambda: time.monotonic() * 1000)
        self.boot_tag = 0
        while self.boot_tag == 0:
            self.boot_tag = uuid.uuid4().int & 0xFFFF
        self.frame_id = None
        self.published_ms = None
        self.sample_seq = 0
        self.previous = None
        self.debounce = 0
        self.score_permille = 0
        self.quality = QUALITY_NO_DATA
        self.lighting_change = False

    def _clear_motion(self):
        self.previous = None
        self.debounce = 0
        self.score_permille = 0
        self.lighting_change = False

    def step(self):
        metadata, jpeg = self.source.read(with_image=True)
        quality = metadata.get("quality")
        if quality not in ("GOOD", "STALE") or jpeg is None:
            self.quality = QUALITY_UNAVAILABLE
            self.published_ms = None
            self._clear_motion()
            return
        published = metadata.get("published_ms")
        frame_id = metadata.get("frame_id")
        if (not isinstance(published, (int, float))
                or not math.isfinite(published) or published < 0
                or not isinstance(frame_id, int)):
            self.quality = QUALITY_UNAVAILABLE
            self.published_ms = None
            self._clear_motion()
            return
        age_ms = self.now_ms() - published
        if age_ms < 0:
            self.quality = QUALITY_UNAVAILABLE
            self.published_ms = None
            self._clear_motion()
            return
        self.published_ms = published
        if age_ms > self.config.max_frame_age_ms:
            self.quality = QUALITY_STALE
            self._clear_motion()
            return
        if frame_id == self.frame_id:
            return
        self.frame_id = frame_id
        frame = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if frame is None:
            self.quality = QUALITY_DECODE_ERROR
            self._clear_motion()
            return
        height, width = frame.shape
        x, y, roi_width, roi_height = self.config.roi
        x0, y0 = int(x * width), int(y * height)
        x1, y1 = int((x + roi_width) * width), int((y + roi_height) * height)
        area = frame[y0:y1, x0:x1]
        if area.size == 0:
            self.quality = QUALITY_DECODE_ERROR
            self._clear_motion()
            return
        current = cv2.GaussianBlur(cv2.resize(area, (160, 90)), (5, 5), 0)
        self.quality = QUALITY_GOOD
        self.lighting_change = False
        self.score_permille = 0
        if self.previous is not None:
            delta = cv2.absdiff(current, self.previous)
            self.score_permille = round(1000 * np.count_nonzero(
                delta > self.config.pixel_threshold) / delta.size)
            if float(np.median(delta)) > self.config.pixel_threshold:
                self.quality = QUALITY_LIGHTING_CHANGE
                self.lighting_change = True
                self.debounce = 0
            elif self.score_permille >= self.config.motion_permille:
                self.debounce = min(self.debounce + 1, self.config.debounce_frames)
            else:
                self.debounce = 0
        self.previous = current
        self.sample_seq = (self.sample_seq + 1) & 0xFFFFFFFF

    def snapshot(self):
        age = None if self.published_ms is None else max(0, self.now_ms() - self.published_ms)
        quality = self.quality
        if age is not None and age > self.config.max_frame_age_ms:
            quality = QUALITY_STALE
        ready = quality in (QUALITY_GOOD, QUALITY_LIGHTING_CHANGE)
        valid = (quality == QUALITY_GOOD and self.config.roi_verified
                 and self.previous is not None)
        return {
            "source": "PI_CAMERA_MEASURED",
            "utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "quality_code": quality,
            "camera_ready": ready,
            "vision_valid": valid,
            "motion_candidate": valid and self.debounce >= self.config.debounce_frames,
            "frame_age_ms": None if age is None else round(age),
            "motion_score_permille": self.score_permille,
            "frame_id": self.frame_id,
            "sample_seq": self.sample_seq,
            "roi_verified": self.config.roi_verified,
            "lighting_change": self.lighting_change,
            "boot_tag": self.boot_tag,
            "control": "READ_ONLY_NO_ACTUATOR",
        }

    def registers(self):
        state = self.snapshot()
        frame_id = (state["frame_id"] or 0) & 0xFFFFFFFF
        seq = state["sample_seq"]
        age = state["frame_age_ms"]
        return [
            1, state["quality_code"], int(state["camera_ready"]),
            int(state["vision_valid"]), int(state["motion_candidate"]),
            65535 if age is None else min(65535, age),
            state["motion_score_permille"],
            frame_id >> 16, frame_id & 0xFFFF,
            seq >> 16, seq & 0xFFFF,
            int(state["roi_verified"]), state["boot_tag"],
        ]


def modbus_device(bridge):
    async def access(function, start, address, count, registers, values):
        if values is not None or function != 3:
            return ExcCodes.ILLEGAL_FUNCTION
        if address < 0 or count < 1 or address + count > REGISTER_COUNT:
            return ExcCodes.ILLEGAL_ADDRESS
        current = bridge.registers()
        registers[-start:REGISTER_COUNT - start] = current
        return None

    return SimDevice(id=1, simdata=[
        SimData(0, count=REGISTER_COUNT, datatype=DataType.REGISTERS, readonly=True),
    ], action=access)


async def run(bridge, interval_ms, port):
    async def sampler():
        while True:
            bridge.step()
            await asyncio.sleep(interval_ms / 1000)

    server = ModbusTcpServer(modbus_device(bridge), address=("127.0.0.1", port))
    task = asyncio.create_task(sampler())
    stopped = asyncio.Event()
    with contextlib.suppress(NotImplementedError):
        asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, stopped.set)
    try:
        await server.serve_forever(background=True)
        print(json.dumps({"service": "pi-plc-vision", "bind": "127.0.0.1",
                          "port": port, "control": "READ_ONLY_NO_ACTUATOR"}), flush=True)
        await stopped.wait()
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
        await server.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--shm", default="/dev/shm/pi-video/video_shm")
    parser.add_argument("--port", type=int, default=15021)
    parser.add_argument("--interval-ms", type=int, default=200)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if not 100 <= args.interval_ms <= 2000 or not 1024 <= args.port <= 65535:
        parser.error("interval or port out of range")
    from monitoring.sensors import Capture

    bridge = VisionBridge(Config.load(args.config), Capture(args.shm))
    if args.once:
        bridge.step()
        print(json.dumps(bridge.snapshot(), ensure_ascii=True))
    else:
        asyncio.run(run(bridge, args.interval_ms, args.port))


if __name__ == "__main__":
    main()
