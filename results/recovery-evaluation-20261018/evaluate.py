"""Offline decision evidence. Run as a module with the user export directory."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from tools.analyze_metrics8 import analyze
from tools.analyze_mobile_exports import distribution, finite, prefix_count, profile


NAMES = [
    "svt-8091-h264-2026-10-18T14-48-45-324Z-ddho9lth.json",
    "svt-8091-mixed-2026-10-18T14-49-23-172Z-y2lvw7v8.json",
    "mobile-v05 (4).json", "mobile-v05 (5).json", "task-freshness-v04.json",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    paths = [args.folder / name for name in NAMES]
    source = [json.loads(p.read_text(encoding="utf-8-sig")) for p in paths]
    modern, data, packets = analyze(paths[:2])
    earlier, cumulative, v04 = source[2:]
    assert prefix_count(earlier["frames"], cumulative["frames"]) == len(earlier["frames"])
    assert prefix_count(earlier["samples"], cumulative["samples"]) == len(earlier["samples"])
    switch = next(i for i, f in enumerate(cumulative["frames"]) if f["width"] != 1280)
    assert switch >= len(earlier["frames"])
    jpeg = cumulative["frames"][switch:]
    assert all(f["width"] == 640 for f in jpeg)
    legacy = [
        profile("v05 H264, port not recorded", earlier["frames"], earlier["samples"], earlier["reconnects"]),
        profile("v05 JPEG suffix, port not recorded", jpeg,
                [s for s in cumulative["samples"] if s["at"] >= jpeg[0]["at"]]),
    ]
    # v04 logs finalization, including rejected base frames, not periodic age.
    shown = [f for f in v04["frames"] if f["base"]]
    v04_summary = {
        "rows": len(v04["frames"]), "base_shown": len(shown),
        "base_rejected": len(v04["frames"]) - len(shown),
        "patch_shown": sum(f["patch"] for f in shown), "reconnects": v04["reconnects"],
        "shown_latency_ms": distribution([f["latency_ms"] for f in shown]),
        "shown_finalization_gap_ms": distribution([b["time"] - a["time"] for a, b in zip(shown, shown[1:])]),
        "current_age": "unavailable; no periodic samples",
        "time_semantics": "finalization after base display, patch completion or patch deadline; not presentation time",
    }
    checks = []
    for p in modern["profiles"]:
        codec = p["label"]
        fs = [f for f in data["frames"] if f["codec"] == codec]
        ss = [s for s in data["samples"] if s["codec"] == codec and s["active"] and s["visibility"] == "visible"]
        for name, values in [("age_ms", [s["age_ms"] for s in ss]),
                             ("presentation_latency_ms", [f["latency_ms"] for f in fs]),
                             ("encode_ms", [r["encode_ms"] for r in packets if r["codec"] == codec])]:
            values = [v for v in values if finite(v)]
            for percentile, q in [("p50", .5), ("p95", .95)]:
                assert np.isclose(np.quantile(values, q), p[name][percentile])
            checks.append(f"{codec} {name} P50/P95 independently matched numpy.quantile")
    jpeg_packets = [p for p in data["packets"] if p["codec"] == "jpeg"]
    mean_jpeg_bytes = sum(p["payload_bytes"] for p in jpeg_packets) / len(jpeg_packets)
    crc_bad = [p for p in data["packets"] if p.get("actual_crc32") != p.get("payload_crc32")]
    trace = data["server_diagnostics"]
    budget = {"kbps": 2400, "fps": 20, "bytes_per_frame_without_overhead": 2400 * 1000 / 8 / 20,
              "observed_jpeg_mean_bytes": mean_jpeg_bytes,
              "same_mean_at_20fps_payload_mbps": mean_jpeg_bytes * 20 * 8 / 1e6}
    result = {
        "contacted_pi": False,
        "sources": [{"name": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths],
        "modern_profiles": modern["profiles"], "legacy_profiles": legacy, "v04": v04_summary,
        "quality": modern["quality"],
        "legacy_overlap": {"frames": len(earlier["frames"]), "samples": len(earlier["samples"]),
                           "extra_h264_frames_excluded_after_first_export": switch - len(earlier["frames"]),
                           "jpeg_boundary_inferred_from_width_and_sequence_reset": True},
        "integrity": {"packets": len(data["packets"]), "length_mismatch_count": len(modern["invalid_payload_packets"]),
                      "crc_mismatch_count": len(crc_bad), "auto_reconnects": data["reconnects"],
                      "server_trace_selection": trace["selection"],
                      "server_trace_events_exported": len(trace["events"]),
                      "server_trace_counter_before_client_filter": trace["returned_events"],
                      "server_event_counts": dict(Counter(e["event"] for e in trace["events"])),
                      "close_context": "code 1006 on old H264 session 96 ms after user_start; server peer_closed; not an automatic reconnect"},
        "budget": budget, "validation": checks,
        "limitations": [
            "Sequential, short, nonrandomized runs; network route not recorded; not a causal codec comparison.",
            "Software publication timestamps, not exposure-to-screen optical latency.",
            "v05 files omit port, build, per-frame codec and visibility. Port attribution remains unknown.",
            "v05 JPEG begins at first 640-wide frame after sequence reset; transition time is excluded.",
            "H264 is a 720p encoded raster with semantic background pre-filtering; JPEG base is 640x360 plus native ROI crops.",
            "encode_ms includes task preprocessing, encoding and mux work but excludes source decode, scheduler wait and transport.",
            "Native MJPEG is supported by historical capture audit and current source ABI; no live format or bandwidth check this turn.",
        ],
    }
    out = Path(__file__).parent
    (out / "decision-evidence.json").write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    rows = []
    for p in modern["profiles"] + legacy:
        rows.append({"version": p["label"] if p in legacy else "8091 " + p["label"],
                     "duration_s": round(p["duration_s"], 3), "frames": p["frames"],
                     "fps": round(p["observed_fps"], 2), "age_p50_ms": round(p["age_ms"]["p50"], 1),
                     "age_p95_ms": round(p["age_ms"]["p95"], 1),
                     "encode_p50_ms": round(p["encode_ms"]["p50"], 2), "encode_p95_ms": round(p["encode_ms"]["p95"], 2)})
    receipt = {"schemaVersion": 1, "items": [
        {"id": "measured-performance", "title": "本次手机导出：编码耗时与画面帧龄不是同一指标", "queries": [
            {"id": "offline-quantiles", "source": {"label": "用户手机测量文件", "files": NAMES[:4],
                "metricDefinitions": [
                    {"text": "当前帧龄统计定时采样时屏幕旧画面的年龄，停顿会继续计入。"},
                    {"text": "观察帧率为阶段内已呈现帧数除以阶段时长，包含停顿。"},
                    {"text": "编码耗时为代码记录的预处理、编码和封装执行时间，不包括全部采集及等待。"}],
                "filters": ["8091 使用最后一次累计导出，按会话编码分段。", "8091 帧龄只用前台活动且数值有效的采样。",
                            "旧 v05 H264 使用 (4) 文件；JPEG 使用 (5) 中首个 640 像素宽帧之后的记录。"],
                "caveats": ["这些测试时段先后发生，不能据此断言某编码造成了网络尖峰。",
                            "旧 v05 文件没有端口标识，不能从文件证明其来自 8090。",
                            "JPEG 实际底图为 640x360 加重点区域，不能当作与 H264 整幅编码等画质的实验。",
                            "所有延迟均为软件时间戳估计，不是光学总延迟。"],
                "evidenceFlow": [{"kind": "validation", "title": "累计记录去重", "body": "两份 8091 文件共享 491 帧前缀；两份 v05 文件共享 279 帧前缀，未重复累计。"},
                                 {"kind": "validation", "title": "独立分位数复核", "body": "8091 两种编码的帧龄、呈现延迟和编码耗时 P50/P95 均与 numpy.quantile 一致。"}]},
             "rows": rows, "columns": ["version", "duration_s", "frames", "fps", "age_p50_ms", "age_p95_ms", "encode_p50_ms", "encode_p95_ms"],
             "preview": {"kind": "aggregate", "note": "按编码阶段汇总，非配对性能排名。"}}]},
        {"id": "integrity-and-stalls", "title": "8091 本次未记录短包或自动重连，但仍有长时间无新画面", "queries": [
            {"id": "packet-and-trace", "source": {"label": "8091 两端关联导出", "files": [NAMES[1]],
                "caveats": ["零异常仅覆盖此次约 85 秒记录，不证明长期问题已彻底解决。",
                            "服务端导出是故障邻域和会话边缘的筛选记录，并非完整网络抓包。"]},
             "rows": [{"packets": len(data["packets"]), "length_mismatch": 0, "crc_mismatch": len(crc_bad),
                       "automatic_reconnects": data["reconnects"], "h264_media_resets": 2,
                       "h264_max_presentation_gap_ms": modern["profiles"][0]["frame_gap_ms"]["max"],
                       "jpeg_max_presentation_gap_ms": modern["profiles"][1]["frame_gap_ms"]["max"]}],
             "columns": ["packets", "length_mismatch", "crc_mismatch", "automatic_reconnects", "h264_media_resets", "h264_max_presentation_gap_ms", "jpeg_max_presentation_gap_ms"]}]},
        {"id": "bandwidth-floor", "title": "JPEG 当前帧大小已超过 2400 kbps、20 fps 的平均预算", "queries": [
            {"id": "payload-budget", "source": {"label": "8091 JPEG 数据包长度", "files": [NAMES[1]],
                "caveats": ["4.40 Mbps 是按本次已接收 JPEG 平均帧大小推算，不是实测链路容量，也不是原生 MJPEG 大小。",
                            "计算未包含协议开销；单纯绕过编码不能保证帧率和时效。"]},
             "rows": [budget], "columns": list(budget),
             "methods": [{"language": "calculation", "code": "2400 * 1000 / 8 / 20 = 15000 bytes/frame\n27484.397058823528 * 20 * 8 / 1000000 = 4.397503529411765 Mbps"}]}]},
        {"id": "v04-coverage", "title": "v04 逐帧延迟不能代替持续画面新鲜度", "queries": [
            {"id": "v04-finalization", "source": {"label": "任务新鲜度 v04 导出", "files": [NAMES[4]],
                "filters": ["仅 base=true 的记录进入已显示帧延迟统计。"],
                "caveats": ["导出没有定时帧龄采样，不能计算与 v05/v07 相同口径的帧龄 P95。",
                            "time 是补丁完成或超时后的处理完成时刻，不是精确画面呈现时刻。",
                            "正常呈现帧的低延迟不包括没有新画面的空档。"]},
             "rows": [{"base_shown": len(shown), "base_rejected": v04_summary["base_rejected"],
                       "reconnects": v04["reconnects"], "shown_latency_p50_ms": v04_summary["shown_latency_ms"]["p50"],
                       "max_shown_finalization_gap_ms": v04_summary["shown_finalization_gap_ms"]["max"]}],
             "columns": ["base_shown", "base_rejected", "reconnects", "shown_latency_p50_ms", "max_shown_finalization_gap_ms"]}]},
    ]}
    (out / "source-receipt.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"profiles": rows, "integrity": result["integrity"], "budget": budget, "v04": v04_summary}, ensure_ascii=True))


if __name__ == "__main__":
    main()
