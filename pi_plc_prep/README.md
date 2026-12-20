# Raspberry Pi camera-to-PLC preparation

This is an isolated, read-only Pi-side preparation for a future S7-1200 G2
CPU 1214C DC/DC/DC simulation. It does not change the PC TIA project, camera
capture process, 720p stream, or video web entries 8089/8090/8091. It does not
start motors, spray glue, write GPIO, or claim physical PLC integration.

## Why this boundary

The existing video processor owns the USB camera. This service reads the same
coherent JPEG shared memory through the existing observer `Capture` helper, so
it does not open the camera a second time. The initial motion metric is a
downsampled grayscale frame difference inside one configured ROI; it does not
identify a part, prove a manufacturing operation, or provide a safety signal.
The ROI defaults to the central half of the image but `roi_verified` is false.
Therefore `VisionValid` and `MotionCandidate` remain zero until the user has
validated the camera position, ROI, lighting, and false-positive behavior.

## Protocol contract

The service listens only at `127.0.0.1:15021`, Modbus TCP unit ID 1, function
03 (read holding registers). Every write is rejected. Addresses below are
zero-based Modbus PDU offsets; some software labels offset 0 as 40001. Verify
TIA's MB_DATA_ADDR convention when the PC-side project is ready.

| Offset | Meaning | Encoding |
| --- | --- | --- |
| 0 | schema version | 1 |
| 1 | quality | 0 no data, 1 good, 2 stale, 3 unavailable, 4 decode error, 5 lighting change |
| 2 | CameraReady | 0 or 1 |
| 3 | VisionValid | 0 or 1; requires verified ROI and fresh frame |
| 4 | MotionCandidate | 0 or 1; debounced ROI movement only |
| 5 | FrameAgeMs | integer milliseconds, capped at 65535; 65535 when unknown |
| 6 | MotionScorePermille | 0 to 1000 changed pixels per 1000 ROI pixels |
| 7-8 | FrameId | 32-bit unsigned, high word first |
| 9-10 | SampleSeq | 32-bit unsigned, increments on new decoded frames |
| 11 | RoiVerified | 0 or 1 |
| 12 | BootTag | random nonzero 16-bit value generated at service start |

`CameraReady=1` means a fresh decodable camera frame is available. A large
lighting change can leave `CameraReady=1` while forcing `VisionValid=0`.
The 16-bit boot tag has a small collision probability across restarts, so it
is a diagnostic hint, not a guaranteed unique process identity or a safety
credential. `SampleSeq=0` is an invalid/uninitialized sample.

The PLC must treat zero validity, stale age, frozen sequence, protocol timeout,
or a changed boot tag as **no trustworthy vision information**. Any real
actuator needs separately engineered physical guards, independent sensors,
hardwired stop functions, and PLC-side timeouts/interlocks. A vision result
must not be wired directly to a physical output.

## Pi deployment and test

Create `/opt/pi-plc-vision`, put this package and `config.json` there, and
create a dedicated virtualenv with `--system-site-packages` to reuse the Pi's
installed OpenCV/Numpy. Install only pinned `pymodbus==3.15.0` in that venv.
Keep the observer source at `/opt/observer-unified-v1`; the service imports
its `monitoring.sensors.Capture` instead of duplicating the shared-memory
format. Run `python -m unittest pi_plc_prep.test_bridge` using that venv and
`PYTHONPATH=/opt/pi-plc-vision:/opt/observer-unified-v1`.

Run `python -m pi_plc_prep.bridge --config /opt/pi-plc-vision/config.json
--once` for a single no-image JSON status check. The systemd unit is optional;
it remains loopback-only even if enabled. Nothing in this package modifies the
existing video services or publishes images.

## Later PC integration

The PC-side `pc_probe.py` is a read-only diagnostic client for this 13-register
contract. After the Pi service is deployed and authenticated SSH access works,
keep the Pi listener on loopback and forward it to PC loopback:

```text
ssh -o ExitOnForwardFailure=yes -N -L 127.0.0.1:15021:127.0.0.1:15021 pi-user@pi-host.example.invalid
```

In another terminal with this package and `pymodbus==3.15.0` on `PYTHONPATH`,
run `python -m pi_plc_prep.pc_probe --once` or omit `--once` to observe a stream.
Do not run the SSH command until access has been authorized and the Pi service
has been checked. The probe never writes registers or PLC values, does not
listen on a web port, and does not save camera images. It reports
`vision_usable=false` until the sample sequence advances after connection; it
also rejects stale frames, an unverified ROI, a frozen or regressed sequence,
a zero sequence or boot tag, a changed boot tag, and a broken link.
`motion_candidate_observed` is only a diagnostic
movement hint, not `PartPresent` or an actuator command.

The current workspace source and tests include the nonzero boot-tag generation
and sequence-regression checks. These source changes have **not** been deployed
to the running Pi service; they do not alter its present behavior. The
synthetic PC/PLC contract test compares the probe with the simulation-only
PLC reference model; it does not read a live camera or write PLCSIM data.

For PLC simulation, use a separately reviewed PC bridge or a verified PLCSIM
Advanced network route. Standard PLCSIM Softbus does not expose a Pi-reachable
network CPU. Do not assume an Advanced virtual switch can reach the Pi over
the current Wi-Fi adapter. No Siemens runtime is installed on the Pi.
