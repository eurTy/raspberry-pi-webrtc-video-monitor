# 树莓派 5 · 语义自适应视频研究 · 换机接续

[项目首页](README.md) · [项目交接](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/blob/main/process/PROJECT_HANDOVER.md) · [加密原件恢复](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/tree/migration/encrypted-20261220)

这条分支从 [2026-11-10 研究封存标签](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/tree/thesis-archive-2026-11-10) 的 `d035c0d` 接续。它保留当时的 v0.4 至 v0.7 实现，补齐两个工作区中可公开的实验结果、工程配置、PC 仿真样例、视觉桥接代码和后续方案。`main` 仍用于原监测版。项目沿革与各分支职责见 [主线交接文档](https://github.com/eurTy/raspberry-pi-webrtc-video-monitor/blob/main/process/PROJECT_HANDOVER.md)。

优先从第 1 节验证离线环境，随后按第 2 节选研究入口。目录里的部署记录只描述对应日期的状态。换机、拉取或运行测试都不需要重启设备、获取相机控制权或打开 PLC 工程。

## 1. 恢复 Python 环境

以下命令适用于 Windows PowerShell 和 64 位 CPython 3.12。若已经检出本分支，从创建虚拟环境开始。安装依赖时需要访问 Python 包源，测试数据和回环服务器在本机运行。

```powershell
git clone --branch continuation/semantic-adaptive-20261220 https://github.com/eurTy/raspberry-pi-webrtc-video-monitor.git video-research
Set-Location video-research
git rev-parse --short thesis-archive-2026-11-10
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt -r experiment_v06/requirements.txt -r pi_plc_prep/requirements.txt Pillow
& $python -m pip check
& $python -B -m unittest discover -s tests -p 'test_*.py'
& $python -B -m unittest discover -s pc_inspection -p 'test_*.py'
& $python -B -m unittest discover -s pi_plc_prep -p 'test_*.py'
```

若系统没有 `py` 启动器，可将 `py -3.12` 换成已安装的 Python 3.12 可执行文件路径。Linux 和 macOS 使用 `python3.12 -m venv .venv` 和 `.venv/bin/python`。不要拷贝旧虚拟环境，解释器位置、平台和编译扩展会变化。

本次从标签独立解包、叠加此分支增量，在 Windows 的 Python 3.12.10 上复用了本机依赖。三组测试依次通过 **99、28、17 项，共 144 项**。测试仅允许本机回环通信，覆盖合成视频、编解码和传输、统计工具、虚拟工位、寄存器协议和故障处理。测试中的断连与超时日志来自故障场景，按每组末尾的 `OK` 判断。没有在空环境重新下载依赖，未验证实机、容器部署、真实蜂窝网络和 TIA 在线联调。

先看一个无需摄像头的示例。在本机没有占用 8089 的情况下启动合成输入，在浏览器打开 `http://127.0.0.1:8089/`。观察区域、全帧更新和帧龄，完成后按 Ctrl+C 退出。

```powershell
& $python -m experiment_v04.server --host 127.0.0.1 --port 8089 --source fixture
```

## 2. 按目标找文件

| 目标 | 先打开 | 下一步 |
| --- | --- | --- |
| 继续论文的 JPEG 对比实验 | [v0.4 说明](experiment_v04/README.md)、[策略](experiment_v04/policy.py)、[分块](experiment_v04/pieces.py)、[浏览器](experiment_v04/web/app.js) | 固定同一输入、网络预算和区域，先比较全帧 JPEG 与任务区域优先更新。记录浏览器实际呈现，不用发送成功替代显示成功。 |
| 理解手机入口与后续传输试验 | [v0.5](experiment_v05/README.md)、[v0.6](experiment_v06/README.md)、[v0.7](experiment_v07/README.md)、[指标字段](docs/mobile-metrics-schema8.md) | 先区分 WebRTC、WebSocket 与编码方式，再按会话读数据。历史软件 H.264 延迟较高，保留作对照。 |
| 验证虚拟工位与输入逻辑 | [PC 说明](pc_inspection/README.md)、[验收样例](pc_inspection/plcsim_acceptance_v1.json)、[工位验收样例](pc_inspection/plcsim_station_acceptance_v1.json) | 用离线 Python 测试核对 SCL 参考逻辑。需要带界面的 PC 演示时，另建带 Tkinter、Pillow 和 GUI 版 OpenCV 的环境，避免在同一环境混装两种 OpenCV。 |
| 检查视觉桥接与寄存器契约 | [桥接说明](pi_plc_prep/README.md)、[协议](pi_plc_prep/protocol.py)、[配置](pi_plc_prep/config.json)、[合成序列测试](pi_plc_prep/test_pc_plc_contract.py) | 保持 `roi_verified=false`，先跑回环测试。默认 ROI 未经现场验证，历史仿真说明不能作为自动控制或执行器的放行依据。 |
| 查看旧运行方式和恢复思路 | [端口说明](docs/port-policy-20261018.md)、[记录升级](docs/deploy-metrics8-20261018.md)、[交付改动](docs/deploy-delivery-20261018.md)、[恢复试验](docs/deploy-recovery-20261018.md) | 结合 `Dockerfile.*`、`compose.*.yml` 和 `ops/` 阅读。先核实当前主机和已有镜像，旧部署脚本不能直接当成新机安装程序。 |

桥接服务运行时要导入 `monitoring.sensors.Capture`。该模块位于独立的观察服务整合版，测试使用替代输入，不需要在 PC 上启动该服务。需要阅读实现时可另建只读对照目录，在研究仓库根目录执行下列命令。

```powershell
git worktree add --detach ../video-observer 83247e7e7cd450f2369320e7fa4500ca722ea4e1
```

参考 [systemd 单元](pi_plc_prep/pi-plc-vision.service) 的目录约定。设备上如需使用，`/opt/pi-plc-vision/` 下需同时存在包目录 `pi_plc_prep/`、审核过的 `config.json` 和独立的 `.venv/`。`/opt/observer-unified-v1/` 是包含 `monitoring/` 的另一棵源树。服务账户和访问地址为示例，须在目标环境单独配置。此次换机没有启动服务。

## 3. 复用数据时保留实验边界

| 目录 | 可检查的内容 |
| --- | --- |
| [mobile-20261015](results/mobile-20261015/) 与 [rtc-20261015](results/rtc-20261015/) | 不同链路、浏览器与探针的数值结果。保留被否决的时序样本和空闲样本，区分合成场景与手机现场。 |
| [mobile-20261018](results/mobile-20261018/) | 三份历史导出的离线统计、笔记本及 [时间序列图](results/mobile-20261018/phone-timelines.png)。运行长度不同。累计导出共有的前缀不能重复计入。 |
| [mobile-metrics8-20261018](results/mobile-metrics8-20261018/) | 手机指标第 8 版的分析和来源凭据。查看前台与后台、重连和编码切换的分段。 |
| [delivery-retest-20261018](results/delivery-retest-20261018/) | 交付修改前后对照及异常包证据。检查同一会话内的长度、CRC 和帧序号。 |
| [recovery-evaluation-20261018](results/recovery-evaluation-20261018/) | [关联结果](results/recovery-evaluation-20261018/correlation.json)、[决策证据](results/recovery-evaluation-20261018/decision-evidence.json)、[离线评估脚本](results/recovery-evaluation-20261018/evaluate.py)。 |

数值结果可直接读取。此次新增文件中的运行、启动和会话标识已做一致替换，便于在公开文件间关联。原始导出文件的 SHA-256 仍指向原始输入，不用于核验公开的统计文件。重新处理原始导出时，标识字符串会与此处分发的值不同。浏览器帧龄按采样计算，不能直接解读成光学端到端时延。

笔记本和评估脚本需要历史手机导出的原始 JSON。整理时从历史附件中找回 11 份原始 JSON（10,000,376 字节），与留存的 SHA-256 逐一吻合。它们在单独的非公开迁移清单中归入 `phone-exports/2026-10-18/`。恢复后先核对 `source-receipt.json`，在独立工作副本中设置笔记本输入目录。恢复试验还需按脚本的 `NAMES` 准备五份输入，再从仓库根目录运行 `python -m results.recovery-evaluation-20261018.evaluate <输入目录>`。脚本会向所在结果目录写入统计文件。保留原始数据和本次结果，避免覆盖后失去对照。

## 4. 继续论文与制图

1. [早期进度与实验计划](thesis_restart/DETAILED_PLAN.md)、[文献阅读矩阵](thesis_restart/文献阅读矩阵_2026-11-23.md)、[扩展检索](thesis_restart/扩展文献与开源项目检索_2026-11-23.md)、[架构参考](thesis_restart/算法架构参考阅读图谱_2026-11-23.md) 与 [架构方案](thesis_restart/算法架构方案_2026-11-23.md) 记录 11 月的候选路线。新一轮先固定全帧与区域优先两组，保留其他候选作后续消融对照。
2. 12 月 3 日送审修订稿对应的 [简化流程图](thesis_restart/_build_opening_20261202/figure_algorithm.png) 和 [制图源码](thesis_restart/_build_opening_20261202/make_figure.py) 可独立阅读。正文和表格以个人留存的送审文件为准。旧标签中的 `thesis/` 是历史版本。
3. [扩展图集](thesis_restart/_figures_v3/) 包括架构、双环、封包同步及 12 月 4 日的 YOLOv8 与 Kalman 候选设计。尚无足够代码或测试结果证明后者已经实现或获批。`thesis_restart/generate_*.py` 的输出按脚本目录定位，运行需 Pillow 和 Windows 微软雅黑字体，重绘会覆盖同名图。其他平台可直接查看现有 PNG。
4. 新实验逐次保存提交号、运行环境、合成输入种子、ROI、带宽预算、时长、前后台事件和失败样本。两组共用同一段输入并按同一统计口径比较关键区域帧龄、更新率、字节数及编码开销。先检查页面确认与时间基准，再解释差异。

## 5. 单独恢复的内容

- 设备原有端口约定为 8089 基线、8090 手机入口、8091 单一实验入口，8092 只作诊断。v0.6 和 v0.7 复用 8091，不能并行占用。摄像头由原采集进程持有，研究侧只读共享内存。
- 旧 `compose.mobile.yml` 默认向宿主机所有网络接口发布 8090。`compose.rtc.yml` 涉及 VPN、TURN、设备和 UDP 映射。不要在新机直接执行旧编排。先核对端口范围、授权网络、共享目录读取组、基础镜像和回退材料。`ops/deploy-*.sh` 依赖特定旧镜像、归档包和时间戳，路径已替换为示例值。
- ARM64 离线依赖包、镜像与历史补丁包要按目标系统恢复。`wheelhouse/rtc/` 应与 Python 3.12、设备架构及 [版本清单](experiment_v06/requirements.txt) 匹配。桌面版依赖和容器镜像分开管理。
- 身份配置、密钥、VPN 状态与 TURN 配置需要单独配置。TIA/PLCSIM 原工程、现场截图、原始记录、论文个人文件和大快照仅通过获准的非公开渠道迁移。保留旧机副本，先在新机独立目录核验快照大小与 [SHA-256](PUBLIC_ARCHIVE.md)，再解包。

## 原件恢复

使用新目录单独克隆加密分支。按该分支的 `README.md` 和线下保存的恢复工具操作。解压目标应在 Git 仓库外，密钥单独保管。日常构建不需要恢复全部原件。
