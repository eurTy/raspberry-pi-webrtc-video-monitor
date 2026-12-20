# 树莓派 5 · WebRTC 视频监测 · 换机接续

[项目首页](../README.md) · [项目交接](PROJECT_HANDOVER.md) · [加密原件恢复](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/tree/migration/encrypted-20261220)

[研究分支的换机指南](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/blob/continuation/semantic-adaptive-20261220/RESUME.md) 包含安装命令、离线测试、合成视频演示、仿真样例、论文方案和实验结果索引。[项目交接文档](PROJECT_HANDOVER.md) 记录早期需求、版本选择与已有结论。交接文档中的本机状态对应整理前的时间点，后续公开增量请以研究分支为准。

| 接下来要做什么 | 从哪里继续 |
| --- | --- |
| 做 JPEG 全帧和任务区域优先更新的对照，复用手机结果或验证 PLC 模拟数据 | [continuation/semantic-adaptive-20261220](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/tree/continuation/semantic-adaptive-20261220) |
| 阅读采集、监测、历史事件及诊断接口 | [原始监测基线](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/tree/observer-v1-frozen-20261011) 或 [观察服务整合版](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/tree/release/observer-integrated-v1) |
| 核对 11 月封存时已有的源码、方法与结果 | [thesis-archive-2026-11-10](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/tree/thesis-archive-2026-11-10) |

## 第一次打开

在新电脑用独立目录克隆研究版。该分支以 `d035c0d` 为起点，保留原标签，不与监测版工作树混用。

```powershell
git clone --branch continuation/semantic-adaptive-20261220 https://github.com/eurTy/raspberry-pi-webrtc-video-monitor.git video-research
Set-Location video-research
Get-Content -Encoding UTF8 RESUME.md
```

已有完整克隆时，在该克隆根目录执行下面两条命令，在相邻目录打开研究分支。确保 `../video-research` 尚未被占用。

```powershell
git fetch origin --tags
git worktree add --track -b continuation/semantic-adaptive-20261220 ../video-research origin/continuation/semantic-adaptive-20261220
```

## 验证范围

本次研究工作树在 Windows 的 Python 3.12.10 上通过 144 项离线和回环测试。未连接树莓派或 PLC。原始快照和已收集的个人研究资料从加密分支恢复。设备凭据和 TIA/PLCSIM 实际工程请按现场情况另行核对。11 份历史手机 JSON 输入已逐一核对 SHA-256，已放在加密分支的 `phone/` 补包内。公开分支保留统计、图表和评估脚本。

监测版的 `project_0321plus/webrtc-gateway/libdatachannel/` 缺少 CMake 入口、头文件和依赖目录。研究版可先复验，监测版重新构建前请补齐匹配版本并单独验证。

## 原件恢复

使用新目录单独克隆加密分支。按该分支的 `README.md` 和线下保存的恢复工具操作。解压目标应在 Git 仓库外，密钥单独保管。日常构建不需要恢复全部原件。
