"""Generate crisp high-DPI academic diagrams for Section 3 of the opening report."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


OUT_DIR = Path(__file__).resolve().parent / "_figures_v3"
FONT_REG = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")


def load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold and FONT_BOLD.exists() else FONT_REG
    return ImageFont.truetype(str(path), size=size)


def draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    fill: str = "#000000",
    line_gap: int = 8,
):
    x1, y1, x2, y2 = box
    cx = (x1 + x2) / 2
    heights = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        heights.append(bbox[3] - bbox[1])
    total_h = sum(heights) + line_gap * (len(lines) - 1)
    y = y1 + (y2 - y1 - total_h) / 2
    for line, h in zip(lines, heights):
        bbox = draw.textbbox((0, 0), line, font=font)
        w = bbox[2] - bbox[0]
        draw.text((cx - w / 2, y - bbox[1]), line, font=font, fill=fill)
        y += h + line_gap


def draw_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    *,
    fill: str = "#FFFFFF",
    outline: str = "#000000",
    text_fill: str = "#000000",
    width: int = 3,
    radius: int = 12,
):
    draw.rounded_rectangle(box, radius=radius, fill="#FFFFFF", outline="#000000", width=width)
    draw_centered_lines(draw, box, lines, font, fill="#000000")


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    p1: tuple[float, float],
    p2: tuple[float, float],
    *,
    fill: str = "#000000",
    width: int = 4,
    head_len: float = 16,
    head_w: float = 8,
    dashed: bool = False,
):
    fill = "#000000"
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    dist = (dx * dx + dy * dy) ** 0.5
    if dist < 1e-6:
        return
    ux, uy = dx / dist, dy / dist
    end_x, end_y = x2 - ux * (head_len * 0.7), y2 - uy * (head_len * 0.7)
    if not dashed:
        draw.line((x1, y1, end_x, end_y), fill=fill, width=width)
    else:
        seg = 14
        gap = 9
        pos = 0.0
        total = max(0.0, dist - head_len * 0.7)
        while pos < total:
            s_end = min(pos + seg, total)
            draw.line(
                (x1 + ux * pos, y1 + uy * pos, x1 + ux * s_end, y1 + uy * s_end),
                fill=fill,
                width=width,
            )
            pos += seg + gap

    px, py = -uy, ux
    tip = (x2, y2)
    base_l = (x2 - ux * head_len + px * head_w, y2 - uy * head_len + py * head_w)
    base_r = (x2 - ux * head_len - px * head_w, y2 - uy * head_len - py * head_w)
    draw.polygon([tip, base_l, base_r], fill=fill)


def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p1: tuple[float, float],
    p2: tuple[float, float],
    *,
    fill: str = "#000000",
    width: int = 3,
    seg: float = 12,
    gap: float = 8,
):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    dist = (dx * dx + dy * dy) ** 0.5
    if dist < 1e-6:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        s_end = min(pos + seg, dist)
        draw.line(
            (x1 + ux * pos, y1 + uy * pos, x1 + ux * s_end, y1 + uy * s_end),
            fill=fill,
            width=width,
        )
        pos += seg + gap


def make_fig3_1() -> Path:
    W, H = 1800, 680
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    f_stage = load_font(28, bold=True)
    f_sub = load_font(22)
    f_lbl = load_font(23, bold=True)

    stages = [
        ("1. 语义定义", "TaskProfile\n区域与底线规范"),
        ("2. 特征检测", "异构特征与\n噪声底标定"),
        ("3. 预算调度", "快慢双环决策\n与预测参数表"),
        ("4. 防积压传输", "自描述报文与\n双层队列控制"),
        ("5. 绘制确认闭环", "代次同步合成\n与真实绘制 ACK"),
        ("6. 同源对照验证", "L1–L3 实验矩阵\n与边界结论"),
    ]

    margin_x = 55
    gap = 46
    box_w = (W - 2 * margin_x - 5 * gap) // 6
    top_y, top_h = 85, 115
    sub_y, sub_h = 265, 130

    centers = []
    for i, (title, sub) in enumerate(stages):
        x1 = margin_x + i * (box_w + gap)
        x2 = x1 + box_w
        cx = (x1 + x2) // 2
        centers.append(cx)
        draw_box(
            d,
            (x1, top_y, x2, top_y + top_h),
            [title],
            f_stage,
            fill="#FFFFFF",
            outline="#000000",
            text_fill="#000000",
            width=3,
        )
        draw_box(
            d,
            (x1, sub_y, x2, sub_y + sub_h),
            sub.split("\n"),
            f_sub,
            fill="#FFFFFF",
            outline="#000000",
            text_fill="#000000",
            width=2,
            radius=10,
        )
        draw_arrow(d, (cx, top_y + top_h), (cx, sub_y), fill="#000000", width=3, head_len=13, head_w=6)
        if i < len(stages) - 1:
            draw_arrow(
                d,
                (x2, top_y + top_h // 2),
                (x2 + gap, top_y + top_h // 2),
                fill="#000000",
                width=4,
            )

    # Feedback loop from stage 6 back to stages 2 and 3
    fb_y = 535
    x6 = centers[5]
    x3 = centers[2]
    x2 = centers[1]
    y_start = sub_y + sub_h
    d.line((x6, y_start, x6, fb_y), fill="#000000", width=4)
    d.line((x6, fb_y, x2, fb_y), fill="#000000", width=4)
    draw_arrow(d, (x3, fb_y), (x3, y_start), fill="#000000", width=4)
    draw_arrow(d, (x2, fb_y), (x2, y_start), fill="#000000", width=4)

    pill = (680, 560, 1280, 616)
    draw_box(
        d,
        pill,
        ["验证反哺设定：依据实测调整噪声底、λ 系数与预测档位表"],
        f_lbl,
        fill="#FFFFFF",
        outline="#000000",
        text_fill="#000000",
        width=2,
        radius=20,
    )

    out = OUT_DIR / "fig3_1_roadmap.png"
    img.save(out, dpi=(300, 300))
    return out


def make_fig3_2() -> Path:
    W, H = 1800, 860
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    f_hdr = load_font(26, bold=True)
    f_box = load_font(24, bold=True)
    f_sub = load_font(20)

    # Left: Capture & Shared Memory
    draw_box(d, (60, 210, 330, 315), ["USB 摄像头", "(/dev/video0)"], f_box, fill="#FFFFFF", outline="#000000")
    draw_box(d, (60, 375, 330, 485), ["既有采集进程", "独占采集并提交"], f_box, fill="#FFFFFF", outline="#000000")
    draw_box(d, (60, 545, 330, 665), ["共享内存 /dev/shm", "MJPG 最新完整帧"], f_box, fill="#FFFFFF", outline="#000000")
    draw_arrow(d, (195, 315), (195, 375), fill="#000000", width=4)
    draw_arrow(d, (195, 485), (195, 545), fill="#000000", width=4)

    # Read-only boundary line
    bx = 425
    draw_dashed_line(d, (bx, 70), (bx, 790), fill="#000000", width=4, seg=14, gap=10)
    draw_box(
        d,
        (335, 25, 515, 78),
        ["只读边界线"],
        f_sub,
        fill="#FFFFFF",
        outline="#000000",
        text_fill="#000000",
        width=2,
        radius=8,
    )
    draw_box(
        d,
        (70, 700, 360, 770),
        ["禁止反向控制 PLC / 执行器"],
        f_sub,
        fill="#FFFFFF",
        outline="#000000",
        text_fill="#000000",
        width=2,
        radius=8,
    )

    # Middle: 6 decoupled layers inside 8091 container
    d.rounded_rectangle((515, 70, 1235, 790), radius=18, fill="#FFFFFF", outline="#000000", width=3)
    draw_centered_lines(d, (515, 80, 1235, 130), ["树莓派 5 六层解耦原型（8091 实验入口）"], f_hdr, fill="#000000")

    layers = [
        ("帧源层 (source)", "共享内存只读源 / 回放源 / 合成源"),
        ("特征层 (features)", "DCT 缩放提取异构特征与噪声底标定"),
        ("调度层 (scheduler)", "全帧 / 固定 ROI / 语义 / 消融策略互换"),
        ("编解码层 (codec)", "DCT 域按需缩放 + JPEG 单次编码与预测"),
        ("传输层 (server)", "RFC 6455 二进制帧 + 应用/TCP 双层防积压"),
        ("前端适配层 (web)", "配置下发、状态遥测与 ACK 解析"),
    ]
    lx1, lx2 = 555, 1195
    ly0 = 148
    lh = 84
    lgap = 18
    layer_boxes = []
    for idx, (t, s) in enumerate(layers):
        y1 = ly0 + idx * (lh + lgap)
        y2 = y1 + lh
        layer_boxes.append((lx1, y1, lx2, y2))
        draw_box(
            d,
            (lx1, y1, lx2, y2),
            [f"{t}：{s}"],
            f_sub,
            fill="#FFFFFF" if idx in (2, 3, 4) else "#FFFFFF",
            outline="#000000",
            text_fill="#000000",
            width=2,
            radius=10,
        )
        if idx < len(layers) - 1:
            draw_arrow(d, (875, y2), (875, y2 + lgap), fill="#000000", width=3, head_len=10, head_w=5)

    # SHM -> 帧源层 arrow across read-only boundary
    src_cy = (layer_boxes[0][1] + layer_boxes[0][3]) // 2
    d.line((330, 605, 425, 605), fill="#000000", width=4)
    d.line((425, 605, 470, 605), fill="#000000", width=4)
    d.line((470, 605, 470, src_cy), fill="#000000", width=4)
    draw_arrow(d, (470, src_cy), (lx1, src_cy), fill="#000000", width=4)
    d.text((345, 565), "只读帧", font=f_sub, fill="#000000")

    # Right: Mobile browser
    rx1, rx2 = 1425, 1745
    draw_box(
        d,
        (rx1, 310, rx2, 560),
        ["手机浏览器", "Safari Canvas", "分层合成与绘制", "计算与回传 ACK"],
        f_box,
        fill="#FFFFFF",
        outline="#000000",
        text_fill="#000000",
        width=3,
    )

    # Downlink media stream (solid) from server layer (index 4) to browser
    srv_cy = (layer_boxes[4][1] + layer_boxes[4][3]) // 2
    d.line((lx2, srv_cy, 1330, srv_cy), fill="#000000", width=4)
    d.line((1330, srv_cy, 1330, 395), fill="#000000", width=4)
    draw_arrow(d, (1330, 395), (rx1, 395), fill="#000000", width=4)
    draw_box(d, (1248, 295, 1412, 345), ["下行媒体流"], f_sub, fill="#FFFFFF", outline="#000000", text_fill="#000000", width=2, radius=8)

    # Uplink ACK loop (dashed) from browser to web/scheduler
    web_cy = (layer_boxes[5][1] + layer_boxes[5][3]) // 2
    d.line((rx1, 485, 1345, 485), fill="#000000", width=4)
    d.line((1345, 485, 1345, web_cy), fill="#000000", width=4)
    draw_arrow(d, (1345, web_cy), (lx2, web_cy), fill="#000000", width=4, dashed=True)
    draw_box(d, (1245, 515, 1415, 575), ["上行绘制 ACK", "反馈闭环"], f_sub, fill="#FFFFFF", outline="#000000", text_fill="#000000", width=2, radius=8)

    out = OUT_DIR / "fig3_2_architecture.png"
    img.save(out, dpi=(300, 300))
    return out


def make_fig3_3() -> Path:
    W, H = 1800, 700
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    f_hdr = load_font(26, bold=True)
    f_box = load_font(23, bold=True)
    f_sub = load_font(21)

    # Top swimlane: Fast Loop
    d.rounded_rectangle((50, 50, 1750, 290), radius=16, fill="#FFFFFF", outline="#000000", width=3)
    d.text((80, 68), "快环（源帧节拍 T_f = 50 ms：只执行“选—编—发”，不改预算参数）", font=f_hdr, fill="#000000")

    fast_steps = [
        "读共享内存\n最新完整帧",
        "异构特征提取\n与可读帧龄计算",
        "式(3-5)择优\n收益/代价最大化",
        "单次 JPEG 编码\n(最多降档重试1次)",
        "经双层防积压\n窗口下发报文",
    ]
    fx0 = 85
    fw = 285
    fgap = 46
    fy1, fy2 = 135, 255
    for i, txt in enumerate(fast_steps):
        x1 = fx0 + i * (fw + fgap)
        x2 = x1 + fw
        draw_box(d, (x1, fy1, x2, fy2), txt.split("\n"), f_sub, fill="#FFFFFF", outline="#000000", text_fill="#000000", width=2)
        if i < len(fast_steps) - 1:
            draw_arrow(d, (x2, (fy1 + fy2) // 2), (x2 + fgap, (fy1 + fy2) // 2), fill="#000000", width=4)

    # Bottom swimlane: Slow Loop
    d.rounded_rectangle((50, 440, 1750, 650), radius=16, fill="#FFFFFF", outline="#000000", width=3)
    d.text((80, 458), "慢环（调节周期 T_s ≈ 1 s：依据 ACK 与队列状态做收敛调节）", font=f_hdr, fill="#000000")

    draw_box(
        d,
        (110, 515, 760, 615),
        ["汇总回传绘制 ACK 分布、可读帧龄 P95、", "发送窗口深度及实测包长偏差"],
        f_sub,
        fill="#FFFFFF",
        outline="#000000",
        text_fill="#000000",
        width=2,
    )
    draw_box(
        d,
        (850, 515, 1690, 615),
        ["状态机转移（NORMAL → CONGESTED → RESYNC / SOURCE_STALE）", "乘性降载保关键区 / 平稳加性恢复"],
        f_sub,
        fill="#FFFFFF",
        outline="#000000",
        text_fill="#000000",
        width=2,
    )
    draw_arrow(d, (760, 565), (850, 565), fill="#000000", width=4)

    # Three upward control arrows from slow loop to fast loop
    arrows = [
        (560, "令牌桶速率"),
        (900, "底图刷新节奏"),
        (1240, "拥塞重同步状态"),
    ]
    for ax, label in arrows:
        draw_arrow(d, (ax, 440), (ax, 290), fill="#000000", width=4)
        draw_box(
            d,
            (ax - 115, 340, ax + 115, 392),
            [label],
            f_box,
            fill="#FFFFFF",
            outline="#000000",
            text_fill="#000000",
            width=2,
            radius=10,
        )

    out = OUT_DIR / "fig3_3_dual_loop.png"
    img.save(out, dpi=(300, 300))
    return out


def make_fig3_4() -> Path:
    W, H = 1800, 760
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    f_hdr = load_font(26, bold=True)
    f_box = load_font(22, bold=True)
    f_sub = load_font(20)

    # Top half: Packet structure
    d.rounded_rectangle((45, 35, 1755, 345), radius=16, fill="#FFFFFF", outline="#000000", width=3)
    d.text((75, 52), "（a）单消息自描述二进制报文头结构（基于 RFC 6455）", font=f_hdr, fill="#000000")

    fields = [
        ("可校验", "version / session_id / seq", 320, "#FFFFFF", "#000000"),
        ("可同步", "type / base_generation", 280, "#FFFFFF", "#000000"),
        ("可溯源", "source_frame_id /\nsource_published_ms", 320, "#FFFFFF", "#000000"),
        ("定位与底线", "rect / quality", 240, "#FFFFFF", "#000000"),
        ("完整性", "payload_length /\ncrc32", 250, "#FFFFFF", "#000000"),
        ("载荷", "JPEG 数据载荷\n(单帧单区)", 230, "#FFFFFF", "#000000"),
    ]
    fx = 75
    for grp, txt, fw, bg, bd in fields:
        draw_box(d, (fx, 112, fx + fw, 162), [grp], f_box, fill=bg, outline=bd, text_fill="#000000", width=2, radius=8)
        draw_box(d, (fx, 170, fx + fw, 295), txt.split("\n"), f_sub, fill="#FFFFFF", outline=bd, text_fill="#000000", width=2, radius=8)
        fx += fw + 6

    # Bottom half: 3-step generational sync
    d.rounded_rectangle((45, 390, 1755, 725), radius=16, fill="#FFFFFF", outline="#000000", width=3)
    d.text((75, 410), "（b）前端底图代次同步三步时序（消除“新底图配旧贴片”错位）", font=f_hdr, fill="#000000")

    steps = [
        ("步骤 1：新底图到达", "接收 type=base 消息\n检验 crc32 与代次\nbase_generation 递增"),
        ("步骤 2：清除旧贴片", "清空不兼容的旧代次贴片\n仅保留 source_frame_id 更新\n且坐标相容的 ROI 覆盖层"),
        ("步骤 3：重建覆盖层与确认", "Blob → createImageBitmap 异步解码\nrAF 离屏 Canvas 合成绘制\n立即回传同代绘制 ACK"),
    ]
    sx0 = 85
    sw = 490
    sgap = 75
    for i, (t, body) in enumerate(steps):
        x1 = sx0 + i * (sw + sgap)
        x2 = x1 + sw
        draw_box(d, (x1, 475, x2, 535), [t], f_box, fill="#FFFFFF", outline="#000000", text_fill="#000000", width=2, radius=10)
        draw_box(d, (x1, 545, x2, 685), body.split("\n"), f_sub, fill="#FFFFFF", outline="#000000", text_fill="#000000", width=2, radius=10)
        if i < 2:
            draw_arrow(d, (x2, 585), (x2 + sgap, 585), fill="#000000", width=4)

    out = OUT_DIR / "fig3_4_packet_sync.png"
    img.save(out, dpi=(300, 300))
    return out


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    paths = [make_fig3_1(), make_fig3_2(), make_fig3_3(), make_fig3_4()]
    for p in paths:
        im = Image.open(p)
        print(f"{p.name}: {im.size}")


if __name__ == "__main__":
    main()
