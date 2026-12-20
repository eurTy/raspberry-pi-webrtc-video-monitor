# 8091 两端关联诊断与恢复策略更新

## 状态与边界

部署时间：2026-10-18 22:45:04 +08:00。仅重建 `semantic-rtc-v06-viewer-1`，入口端口仍为 8091，用户访问根地址不添加参数。8089/8090、`video-processor` 和 Tailscale 接入容器的 ID、镜像及启动时间经部署前后逐项比较一致。没有切换网络、增加网页端口或抢占摄像头。

新镜像：`semantic-ws-h264-v07:recovery-20261018-2245`。

- 镜像 ID：`sha256:2f03962efa7923be1e9653640f48351ca5a8f7163076bcb95c4b35d97e38373d`。
- 应用源码聚合 SHA256：`9724ec5af4aaf174ca59cbfc18dbef320e7625200df5a470ac4ca3b1c19ff129`。
- 补丁包 SHA256：`a672ed85e82b9454f02603c3c491a0421438967aae807dfc3425334e0461908f`，电脑与树莓派核对一致。
- 保留镜像：`semantic-ws-h264-v07:before-recovery-20261018-2245`，对应上一版 `aad61e2356dbdcf17e4337653f5c6cce2e2f1bcc78a387b977ce1459b896fb16`。
- 私有归档：`/opt/version-archives/ws-recovery-20261018-2245`，包括旧源码、compose、更新前数值状态、保护容器身份和监听端口。
- 部署暂存：`/opt/semantic-v06-rtc/recovery-staging-20261018-2245`。宿主机历史源码目录未覆盖；重建应使用本次 overlay，不能误用较早的宿主机文件。

## 已发现与尚未确认

更新前只读检查发现，上一版累计有 `ack_deadline=14`、`stale_h264_restart=3`、`timeouts=17`。最后一次记录是在最老待确认包等待 1204.39 ms 后主动 abort，当时还有 3 帧、53532 bytes 待确认。普通容器日志未记录每次关闭细节，96 条内存 trace 又没有会话标识，不能与手机旧导出中的两个短包精确配对。

因此，已确认存在**主动超时断连和过期 H.264 引用链重启**，不能进一步宣称这两者已经解释全部短包，或认定 Safari/4G 是短包原因。上一轮短包的具体产生位置仍待新的真实手机关联记录。

可证伪假设：在不改变编码画质、分辨率与队列上界的前提下，短时 ACK 抖动优先暂停 admission 并在原连接恢复，能减少重连导致的观看空档。反例包括真实 4G 的 P95 帧龄/冻结恶化，或者相同短包继续发生；出现反例应记录并考虑回退，不能仅选顺畅帧展示。

## 具体改动

### 两端数值关联

1. 浏览器启动时携带当前测量会话 ID；服务端生成 `server_session_id` 和启动实例 `boot_id`，回传到 ready 和媒体包。
2. 服务端记录每帧发送前长度/CRC、包序号/源帧 ID、write 完成或超时、ACK 的实际长度/CRC，以及明确的关闭原因；不保存任何图像数据。
3. 浏览器在解析前计算实收 CRC，坏包通过同端口 HTTP 提交最小数值证据，避免仅依赖已经断开的媒体 WebSocket。上报可能因网络断开失败，客户端原记录仍保留。
4. 下载 JSON 自动附带 `server_diagnostics`。服务端 ring 上限 12000 条事件、64 个会话；响应选择会话边缘、故障前后以及同序号记录，降低下载流量。字段明确标记事件选择、保留数量和丢弃数量，不把片段伪装成全量日志。下载超时/失败会记录 `server_diagnostics_unavailable`。
5. 故障报告只接收允许的事件名和有限非负数值，每会话最多 64 次；不接收任意内容、图像、密码或用户路径。

### 发送与恢复

- 仍最多 4 帧，2400 kbps 时字节 admission 上限 54000 bytes；超大关键帧可单独发送。编码预算未改变，最多保留一个已编码但未发出的包。
- 保留软 ACK 年龄门限暂停新发送；硬失活门限由原最低 1200 ms 调整为 `clamp(8×最低ACK, 4000, 8000)` ms。该门限不是目标播放延迟，不承诺所有画面能在门限内恢复。
- 同一反馈波动窗口内最多降速一次，避免一批迟到 ACK 导致连续多次乘法降速。调整仅影响 pacing，不修改编码器质量参数。
- 写超时从 750 ms 调整为 2500 ms；超时仍终止连接，不能在取消一半的 WebSocket 写之后继续发送下一帧。
- 对超过 1000 ms 的未发送 JPEG，仍丢弃并取新输入。
- 对超过 1000 ms 的未发送 H.264，等待已发送片段全部确认，再在原 WebSocket 内创建新的编码/封装及解码 generation，发送新的 init 和关键帧。不是任意丢弃 P 帧后沿用旧参考链，也没有修改编码参数。
- 真正断连后第一次重试等待 250 ms，连续失败逐步退避到 2000 ms；稳定呈现 5 秒后恢复快速重试。客户端失活 watchdog 相应放宽，避免在服务器仍容忍的短抖动窗口抢先断开。

代价与风险：放宽硬超时可能在真正坏链路上延长等待，必须连同冻结时间一起验证；原连接 MSE 重建在桌面浏览器已测试，但 iPhone Safari 真机行为尚待验证。坏 H.264 仍必须重新同步，短包本身未被假定已修复。

## 编码没有改变

`experiment_v05/codec.py` SHA256 仍为 `3bf3d20f8b0db07e546368019e9437c2039458c4017efda1e14236a2a457a269`，构建时有断言检查。

H.264 使用树莓派 CPU 上的 PyAV/libx264 软件编码，不是硬件 H.264 编码。参数仍为 1280×720、目标 20 fps、两条编码线程、`veryfast`、`zerolatency`、baseline、无 B 帧；JPEG 仍使用原有底图和重点贴片质量策略。没有调用电脑 RTX 3060。[树莓派官方文档](https://github.com/raspberrypi/documentation/blob/master/documentation/asciidoc/computers/camera/rpicam_vid.adoc)也说明 Pi 5 使用软件视频编码器。

## 验证记录

- 本地 Python：9 个 delivery 测试、4 个 H.264 服务测试、5 个 JPEG 服务测试、10 个共享 mobile 测试通过，共 28 项。
- JS：标准 CRC32 测试向量和六条拒绝路径通过。
- 离线关联工具 `tools/correlate_delivery.py` 的两项测试通过，检查跨会话同序号不会误关联、缺少服务端证据不会误报为零故障；合成浏览器导出的 71 bytes 短包已正确关联。
- 浏览器：390×844 和 1440×1000 两种视口，通过 1600 ms ACK 延迟后原连接 H.264 generation 恢复；0 次重连，输出 1280×720，画面非空，无页面错误、横向溢出或 URL 查询参数。
- 注入 JPEG 少 71 bytes 后，导出包含同一服务端会话/帧的原始长度、CRC、实收长度、实收 CRC；拒绝坏帧后继续呈现。同版额外回归了短包、CRC 错误、JPEG 分块长度错误各一例，均拒绝并继续播放。
- 树莓派只读共享输入：H.264 16 帧完整解码为 1280×720，JPEG 16 帧底图及每个重点贴片均完整解码；CRC 全部匹配。JPEG 本场景底图为 640×360，与此前策略相同。
- 树莓派延迟 ACK 1600 ms：同一 socket 恢复新 generation，随后 16 帧 H.264 全部解码为 1280×720，未记录 abort。未保存真实画面。

这些是局部验证，不代表手机 4G 延迟达标，更不是光学端到端测量。真正验收应使用固定 ROI/场景、交替次序的重复手机测试，同时报告帧龄 P50/P95、最长无帧间隔、重连率、完整性异常和实际帧率。

用户已回复“已刷新，正在复测”。此后停止所有部署和参数调整，只读取数值状态；最终手机结论以该轮完整导出为准。可以离线运行 `python -m tools.correlate_delivery <PHONE_JSON> --output <RESULT_JSON>`，与帧龄/冻结统计一起复核。

## 回退

仅恢复 8091，不停止整个 compose 项目，不删除镜像或其他容器：

```sh
docker tag semantic-ws-h264-v07:before-recovery-20261018-2245 semantic-ws-h264-v07:local
SHM_READER_GID=1000 docker compose -f /opt/semantic-v06-rtc/compose.ws.yml up -d --no-deps --no-build viewer
```

协议设计参考：[RFC 6455](https://datatracker.ietf.org/doc/html/rfc6455)、[aiohttp WebSocketResponse 文档](https://docs.aiohttp.org/en/stable/web_reference.html#aiohttp.web.WebSocketResponse)。WebSocket 消息、应用层载荷与一次 write 完成是不同层次，不能把缓冲写入成功当成手机已完整收到。
