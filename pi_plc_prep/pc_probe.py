"""Read Pi vision diagnostics through a local SSH tunnel; never write PLC data."""

import argparse
import asyncio
import json
import time

from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from .protocol import QUALITY_GOOD, REGISTER_COUNT


class ProbeTracker:
    def __init__(self, max_frame_age_ms=500, freeze_timeout_ms=1000):
        self.max_frame_age_ms = max_frame_age_ms
        self.freeze_timeout_ms = freeze_timeout_ms
        self.boot_tag = None
        self.sample_seq = None
        self.last_change_ms = None
        self.saw_advance = False

    def disconnect(self, reason):
        self.boot_tag = None
        self.sample_seq = None
        self.last_change_ms = None
        self.saw_advance = False
        return {"link_ok": False, "vision_usable": False,
                "motion_candidate_observed": False, "error": reason,
                "control": "READ_ONLY_NO_ACTUATOR"}

    def observe(self, registers, now_ms):
        if (not isinstance(registers, (list, tuple))
                or len(registers) != REGISTER_COUNT
                or any(not isinstance(value, int) or not 0 <= value <= 65535
                       for value in registers)
                or registers[0] != 1
                or any(registers[index] not in (0, 1) for index in (2, 3, 4, 11))):
            return self.disconnect("INVALID_REGISTER_BLOCK")

        quality, camera_ready, vision_valid, candidate = registers[1:5]
        age = None if registers[5] == 65535 else registers[5]
        frame_id = registers[7] << 16 | registers[8]
        sample_seq = registers[9] << 16 | registers[10]
        roi_verified, boot_tag = registers[11:13]

        if boot_tag == 0:
            return self.disconnect("INVALID_BOOT_TAG")

        if sample_seq == 0:
            self.boot_tag = boot_tag
            self.sample_seq = None
            self.last_change_ms = None
            self.saw_advance = False
        elif self.boot_tag != boot_tag or self.sample_seq is None:
            self.boot_tag = boot_tag
            self.sample_seq = sample_seq
            self.last_change_ms = now_ms
            self.saw_advance = False
        elif sample_seq > self.sample_seq:
            self.sample_seq = sample_seq
            self.last_change_ms = now_ms
            self.saw_advance = True
        elif sample_seq < self.sample_seq:
            self.last_change_ms = None
            self.saw_advance = False

        stream_live = (self.saw_advance and self.last_change_ms is not None
                       and 0 <= now_ms - self.last_change_ms <= self.freeze_timeout_ms)
        usable = (quality == QUALITY_GOOD and camera_ready == 1
                  and vision_valid == 1 and roi_verified == 1
                  and age is not None and age <= self.max_frame_age_ms
                  and stream_live)
        return {
            "link_ok": True,
            "quality_code": quality,
            "frame_age_ms": age,
            "frame_id": frame_id,
            "sample_seq": sample_seq,
            "boot_tag": boot_tag,
            "roi_verified": bool(roi_verified),
            "stream_live": stream_live,
            "vision_usable": usable,
            "motion_candidate_observed": usable and candidate == 1,
            "control": "READ_ONLY_NO_ACTUATOR",
        }


async def read_registers(port):
    client = AsyncModbusTcpClient("127.0.0.1", port=port, timeout=1, retries=0)
    try:
        if not await client.connect():
            raise ConnectionError("LOCAL_TUNNEL_UNAVAILABLE")
        response = await client.read_holding_registers(
            address=0, count=REGISTER_COUNT, device_id=1)
        if response is None or response.isError():
            raise ConnectionError("MODBUS_READ_ERROR")
        return response.registers
    finally:
        client.close()


async def run(port, interval_ms, once, tracker):
    while True:
        try:
            state = tracker.observe(await read_registers(port), time.monotonic() * 1000)
        except (ConnectionError, OSError, asyncio.TimeoutError, ModbusException) as error:
            state = tracker.disconnect(type(error).__name__)
        print(json.dumps(state, ensure_ascii=True), flush=True)
        if once:
            return 0 if state["link_ok"] else 1
        await asyncio.sleep(interval_ms / 1000)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=15021)
    parser.add_argument("--interval-ms", type=int, default=500)
    parser.add_argument("--max-frame-age-ms", type=int, default=500)
    parser.add_argument("--freeze-timeout-ms", type=int, default=1000)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if not (1024 <= args.port <= 65535 and 200 <= args.interval_ms <= 10000
            and 50 <= args.max_frame_age_ms <= 5000
            and args.freeze_timeout_ms >= args.interval_ms * 2):
        parser.error("port, interval, age or freeze timeout out of range")
    tracker = ProbeTracker(args.max_frame_age_ms, args.freeze_timeout_ms)
    try:
        return asyncio.run(run(args.port, args.interval_ms, args.once, tracker))
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
