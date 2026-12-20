# 8091 JSON 记录增强部署

2026-10-18 21:31（树莓派本地时间），经用户明确同意“只更新 8091 的记录功能”后部署。入口仍是 `http://pi-host.example.invalid:8091`，不添加查询后缀。

## 变更范围

- 新 JSON schema 8：端口、页面/记录器版本、服务器源码指纹、连接会话、实际配置、手动测试条件、分阶段时间、暂停/重连/前后台事件。
- 新增折叠“测试条件”，下载文件名包含端口、编码、UTC 时间和唯一标识。混合编码按会话关联，不把下载时的选择套用到全部历史帧。
- 仅替换 `semantic-rtc-v06-viewer-1`。1280×720 H.264、默认 2400 kbps/20 fps、窗口上限 8 和 3 秒确认超时不变。JPEG 对照算法、任务图像预处理、Tailscale、Wi-Fi 和 Compose 端口配置不变。
- 增量镜像直接基于部署前的 8091 镜像，只 COPY 诊断相关文件，没有安装依赖或修改基础系统。

## 验证

本地 17 项 Python 编码/服务器测试通过；记录器 JS 检查及两个入口的手机/桌面浏览器回归通过，含混合编码、实际文件下载、暂停恢复、模拟断线重连、模拟前后台和非空画面/无横向溢出。

树莓派构建后导入与源码指纹检查通过。同机 WebSocket 烟测收到 12 帧实时只读输入，分辨率 1280×720、窗口 8、配置 2400 kbps/20 fps，新的发送时间戳与版本信息有效。未保存媒体数据。烟测不是 iPhone 4G 延迟测试，也不证明延迟降低。

部署前后 `semantic-adaptive-v04-viewer-1`、`semantic-mobile-v05-viewer-1`、`semantic-mobile-access-tunnel-1`、`video-processor` 的容器 ID、镜像和启动时间相同。监听视频端口仍仅 8089、8090、8091；旧 8080/8088 未恢复。

手机需刷新原 8091 页面，展开“测试条件”填写网络/现象后下载。8089、8090 继续使用原导出格式；尚未收到本轮 iPhone 实际下载结果。

## 版本与归档

- 新镜像：`semantic-ws-h264-v07:metrics8-20261018-2126`；部署别名 `semantic-ws-h264-v07:local`。
- 新服务器应用文件聚合 SHA-256：`97da9499aff2311a1f076bd510ae3ae7fef00614664d00ed57aeea726fa3a4e6`。仅表示列出的应用源码，不表示整个镜像或依赖环境。
- 保留旧镜像：`semantic-ws-h264-v07:before-metrics8-20261018-2126`，镜像标识 `sha256:1a43849cee661efc8a70023079681207b17aa48c7ff9edc5d27e3ff67eb1e808`。
- 旧容器源码与 Compose 归档：`/opt/version-archives/ws-metrics8-20261018-2126`。
- 新增量文件：`/opt/semantic-v06-rtc/metrics8-staging-20261018-2126`。本轮没有用这份增量覆盖工作目录里的旧源码，后续重建应明确选用增量版本，不要把旧源码构建误当成新版本。
- 编码器 SHA-256 保持 `3bf3d20f8b0db07e546368019e9437c2039458c4017efda1e14236a2a457a269`；发送调度文件保持 `5ba0c5b523c70d8d8b295b628ec651ed0426120b800b142a593853f8be761370`。

## 回退

只重建 8091，不清理同一 Compose 项目下历史 TURN/VPN 容器，不执行 `down` 或 `--remove-orphans`：

```sh
docker tag semantic-ws-h264-v07:before-metrics8-20261018-2126 semantic-ws-h264-v07:local
SHM_READER_GID=1000 docker compose -f /opt/semantic-v06-rtc/compose.ws.yml up -d --no-deps --no-build viewer
```

本轮没有提交或推送 GitHub，也没有保存真实画面、密码、登录链接或 VPN 身份卷。
