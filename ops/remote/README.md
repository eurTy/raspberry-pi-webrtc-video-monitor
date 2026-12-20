# 手机通过外网访问视频

本阶段为现有 `8089` 视频服务增加 Tailscale 私有接入。手机和树莓派都必须能访问互联网；仅连接没有互联网的 Wi-Fi 不能完成跨地点访问。Tailscale 负责设备连接，现有 JPEG/WebSocket 编码与单观众限制保持原样，因此接通不等于画质、帧率或超低延迟验收通过。

## 部署

树莓派独立目录为 `/opt/semantic-mobile-access`。将本目录的 `compose.yml` 上传到该目录，在其中运行：

```sh
docker compose config --quiet
docker compose up -d
docker compose exec tunnel tailscale up --hostname=pi-video-example --accept-dns=false --accept-routes=false --timeout=30s
```

最后一条命令输出一次性设备登录地址。机主用与 iPhone Tailscale 相同的账号打开并确认；不要将登录链接、认证密钥或状态卷加入 Git。未完成登录时健康检查失败是预期状态。

登录后仅为私有网络启用视频 TCP 转发：

```sh
docker compose exec tunnel tailscale serve --bg --tcp=8089 tcp://127.0.0.1:8089
docker compose exec tunnel tailscale ip -4
docker compose exec tunnel tailscale serve status
docker compose exec tunnel tailscale status
docker compose exec tunnel tailscale netcheck
```

手机开启 Tailscale 后，在 Safari 打开 `http://<上述私有 IPv4>:8089/`。浏览器地址是 HTTP，外网传输受到 Tailscale 加密保护；不要把这个地址解释成公开 HTTPS 网站。使用 TCP 转发保留浏览器的 Host、Origin 和 WebSocket 升级请求。

独立容器采用用户态网络，不创建主机 VPN 接口、不调整主机默认路由或 DNS、不发布子网路由或出口节点。没有配置 Funnel 公网发布或远程 SSH 服务。它共享主机网络以连接本机 `127.0.0.1:8089`，仅具备此处配置的私有转发入口。镜像固定为部署时官方镜像摘要，设备身份保存在独立 Docker 卷内。私有访问仍受账号的 tailnet 访问策略约束，当前视频程序没有额外的应用层登录。

## 手机验收

1. iPhone 安装官方 Tailscale，允许 VPN 配置并登录机主账号，确认设备列表出现 `pi-video-example`。
2. 关闭电脑上的 `8089` 视频页，释放唯一观看会话；手机先通过私有地址验证画面。
3. 在 iPhone 系统设置中关闭 Wi-Fi，使用蜂窝数据，确认 Tailscale 仍连接，再打开相同私有地址。
4. 连续观察至少三分钟，记录输入来源、显示帧率、软件帧龄、重连与冻结情况。手机网页出现实时画面才算完成跨网络功能验收。
5. 在树莓派运行 `tailscale status` 与 `tailscale ping <手机私有IP>`，区分 direct 与 relay；记录结果后再比较时延，不将中继成绩冒充直连成绩。
6. 测试手机切回 Wi-Fi、锁屏后重新打开页面，检查恢复。必要时刷新页面，不将浏览器后台暂停误记为摄像头故障。

`tailscale netcheck` 只能描述树莓派到网络的条件，不能替代手机蜂窝链路验收。当前软件时间戳估计依赖校时与路径假设，不是曝光到手机屏幕的光学总延迟。后续 H.264/WebRTC 实验仍需单独对比质量和稳定性。

## 停用

在此独立目录执行 `docker compose down`。这会停止私有接入，保留设备身份卷，不停止现有采集或视频容器。再次执行 `up -d` 可使用原身份与转发配置恢复。若需撤销设备访问，在 Tailscale 管理界面移除 `pi-video-example`；不要删除其他项目的卷或网络。

## 2026-10-15 现场记录

- 使用官方 Tailscale 1.104.1 镜像，Compose 配置校验通过；接入容器为 `running healthy`，重启策略为 `unless-stopped`。
- 树莓派可以不经过 shell HTTP 代理直接访问 Tailscale 登录服务；设备登录由用户自行完成。此步骤没有将用户登录凭据写入代码。
- 用户确认 iPhone 关闭 Wi-Fi、使用蜂窝数据后出现实时画面，并提供带 4G 标志的页面截图。截图没有复制到仓库。
- 截图中的单次读数：当前帧龄 480.5 ms、最近显示帧的软件延迟估计 67.5 ms、显示帧率 10.5 fps、有效负载 0.147 Mbps；两区域上次清晰显示距今分别 8769/8688 ms。它们不是统计分位数，也不能证明整段视频流畅或任务细节可用。
- 初次三次 Tailscale peer ping 经过香港中继，往返分别为 1253/476/741 ms，没有建立直连；后续状态也观察到东京中继。它们是隧道探测值，不是光学视频延迟，也不与页面最低 RTT 校时样本混用。
- `netcheck` 显示 UDP 可用、IPv4 可用、映射不随目的地址改变。这有利于尝试直连，但现场仍实际使用中继，不能用检测条件代替直连证据。
- 接入容器完成一次人工重启后，同一私有地址和 `8089` Serve 转发规则保持，身份未丢失；用户继续使用 4G 刷新同一地址后确认画面恢复。尚未进行整机重启或长期无人值守验证。
- 当前主机未提供可用的 Docker 内存 cgroup 限额，Compose 的 `256m` 限制被 Docker 忽略，不能宣称该资源上限在本机已强制生效。

后续重点为验证直连条件或较近的中继路径，并对 H.264/WebRTC 与当前 JPEG/WebSocket 做相同输入和外网条件下的比较。当前 JPEG 全景降档和逐帧确认会影响画质与连续性，私有接入工具本身不能解决这两个问题。

## 依据

- [Tailscale iOS 安装](https://tailscale.com/docs/install/ios)
- [用户态网络](https://tailscale.com/docs/concepts/userspace-networking)
- [Serve 私有 TCP 转发](https://tailscale.com/docs/reference/tailscale-cli/serve)
- [直连与中继](https://tailscale.com/docs/reference/device-connectivity)
