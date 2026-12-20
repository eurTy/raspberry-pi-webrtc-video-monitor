from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_PATH = Path(__file__).resolve().parent / "_figures_v3" / "fig3_1_system_overview.png"

FONT_REG_PATH = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD_PATH = r"C:\Windows\Fonts\msyhbd.ttc"

BG = (255, 255, 255)
FG = (0, 0, 0)


def load_font(bold: bool, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD_PATH if bold else FONT_REG_PATH, size)


def text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p1: tuple[int, int],
    p2: tuple[int, int],
    width: int = 3,
    dash: int = 12,
    gap: int = 8,
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    dx = x2 - x1
    dy = y2 - y1
    dist = (dx * dx + dy * dy) ** 0.5
    if dist == 0:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        sx, sy = x1 + ux * pos, y1 + uy * pos
        ex, ey = x1 + ux * end, y1 + uy * end
        draw.line([(sx, sy), (ex, ey)], fill=FG, width=width)
        pos += dash + gap


def draw_dashed_rect(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    width: int = 3,
    dash: int = 14,
    gap: int = 9,
) -> None:
    x1, y1, x2, y2 = box
    draw.rectangle([x1, y1, x2, y2], fill=BG)
    draw_dashed_line(draw, (x1, y1), (x2, y1), width=width, dash=dash, gap=gap)
    draw_dashed_line(draw, (x2, y1), (x2, y2), width=width, dash=dash, gap=gap)
    draw_dashed_line(draw, (x2, y2), (x1, y2), width=width, dash=dash, gap=gap)
    draw_dashed_line(draw, (x1, y2), (x1, y1), width=width, dash=dash, gap=gap)


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[int, int]],
    width: int = 3,
    dashed: bool = False,
    head_len: int = 14,
    head_half_w: int = 7,
) -> None:
    assert len(points) >= 2
    for i in range(len(points) - 1):
        p1, p2 = points[i], points[i + 1]
        if i == len(points) - 2:
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            dist = (dx * dx + dy * dy) ** 0.5
            if dist > head_len:
                ux, uy = dx / dist, dy / dist
                p2_line = (
                    int(round(p2[0] - ux * (head_len - 3))),
                    int(round(p2[1] - uy * (head_len - 3))),
                )
            else:
                p2_line = p2
        else:
            p2_line = p2

        if dashed:
            draw_dashed_line(draw, p1, p2_line, width=width, dash=11, gap=7)
        else:
            draw.line([p1, p2_line], fill=FG, width=width)

    p_prev, p_end = points[-2], points[-1]
    dx = p_end[0] - p_prev[0]
    dy = p_end[1] - p_prev[1]
    dist = (dx * dx + dy * dy) ** 0.5
    if dist == 0:
        return
    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux
    tip = p_end
    base_cx = p_end[0] - ux * head_len
    base_cy = p_end[1] - uy * head_len
    left = (base_cx + px * head_half_w, base_cy + py * head_half_w)
    right = (base_cx - px * head_half_w, base_cy - py * head_half_w)
    draw.polygon([tip, left, right], fill=FG)


def draw_node_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    title: str,
    bullets: list[str],
    font_title: ImageFont.FreeTypeFont,
    font_body: ImageFont.FreeTypeFont,
    *,
    border_width: int = 2,
    dashed: bool = False,
    line_step: int = 36,
) -> None:
    x1, y1, x2, y2 = box
    if dashed:
        draw_dashed_rect(draw, box, width=border_width, dash=12, gap=8)
    else:
        draw.rectangle([x1, y1, x2, y2], fill=BG, outline=FG, width=border_width)
    header_h = 46
    if dashed:
        draw_dashed_line(draw, (x1, y1 + header_h), (x2, y1 + header_h), width=2, dash=10, gap=6)
    else:
        draw.line([(x1, y1 + header_h), (x2, y1 + header_h)], fill=FG, width=border_width)

    tw, th = text_size(draw, title, font_title)
    max_w = (x2 - x1) - 24
    assert tw <= max_w, f"Title overflow: {title} ({tw} > {max_w})"
    draw.text(
        (x1 + ((x2 - x1) - tw) // 2, y1 + (header_h - th) // 2 - 2),
        title,
        fill=FG,
        font=font_title,
    )

    y_cur = y1 + header_h + 16
    for line in bullets:
        lw, lh = text_size(draw, line, font_body)
        assert lw <= max_w, f"Bullet overflow: {line} ({lw} > {max_w})"
        assert y_cur + lh <= y2 - 8, f"Vertical overflow: {line} ({y_cur + lh} > {y2 - 8})"
        draw.text((x1 + 16, y_cur), line, fill=FG, font=font_body)
        y_cur += line_step


def draw_label_pill(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    pad_x: int = 10,
    pad_y: int = 5,
    outline: bool = False,
) -> None:
    sizes = [text_size(draw, ln, font) for ln in lines]
    w = max(s[0] for s in sizes) + pad_x * 2
    line_h = max(s[1] for s in sizes) + 6
    h = line_h * len(lines) + pad_y * 2 - 4
    x1, y1 = cx - w // 2, cy - h // 2
    x2, y2 = x1 + w, y1 + h
    draw.rectangle([x1, y1, x2, y2], fill=BG, outline=FG if outline else None, width=1 if outline else 0)
    y_cur = y1 + pad_y - 2
    for ln, (lw, _) in zip(lines, sizes):
        draw.text((cx - lw // 2, y_cur), ln, fill=FG, font=font)
        y_cur += line_h


def build_figure() -> None:
    W, H = 1800, 920
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    f_group = load_font(True, 25)
    f_node_title = load_font(True, 21)
    f_node_body = load_font(False, 18)
    f_label = load_font(False, 17)
    f_label_bold = load_font(True, 18)

    # Top legend
    draw.line([(1030, 32), (1080, 32)], fill=FG, width=3)
    draw.text((1090, 19), "实线：本课题主传输链路", fill=FG, font=f_label)
    draw_dashed_line(draw, (1330, 32), (1380, 32), width=3, dash=10, gap=6)
    draw.text((1390, 19), "虚线：传统对比基线 / 上行确认反馈", fill=FG, font=f_label)

    # Three outer columns y=60..760
    col1_outer = (32, 60, 512, 760)     # w=480
    col2_outer = (624, 60, 1196, 760)   # w=572
    col3_outer = (1308, 60, 1768, 760)  # w=460

    draw.rectangle(col1_outer, fill=BG, outline=FG, width=3)
    draw.text((54, 74), "1. 工业现场与树莓派边缘端", fill=FG, font=f_group)

    draw.rectangle(col2_outer, fill=BG, outline=FG, width=2)
    draw.text((646, 74), "2. 弱网传输方式核心对比", fill=FG, font=f_group)

    draw.rectangle(col3_outer, fill=BG, outline=FG, width=3)
    draw.text((1330, 74), "3. 手机浏览器终端与闭环", fill=FG, font=f_group)

    # Col 1 nodes: x=52..492 (w=440, cx=272)
    l1 = (52, 124, 492, 304)
    l2 = (52, 344, 492, 488)
    l3 = (52, 528, 492, 732)

    draw_node_box(
        draw,
        l1,
        "工业控制柜 / 模拟状态面板",
        [
            "• 关键区：报警指示灯、数字读数栏",
            "• 干扰背景：传送带、风扇动态画面",
            "• 痛点：关键细节占比小、极易变糊",
        ],
        f_node_title,
        f_node_body,
    )
    draw_node_box(
        draw,
        l2,
        "现场摄像头与既有采集进程",
        [
            "• 独占物理摄像头连续采图（不改动）",
            "• 图像写入共享内存，供只读旁路接入",
        ],
        f_node_title,
        f_node_body,
    )
    draw_node_box(
        draw,
        l3,
        "树莓派 5 边缘端（只读接入）",
        [
            "• 只读抓取最新完整帧，源头丢弃旧帧",
            "• 人工预设 2~4 个关键监测区，不用大模型",
            "• 适配无硬件编码器的算力与温升边界",
        ],
        f_node_title,
        f_node_body,
        border_width=3,
    )
    draw_arrow(draw, [(272, l1[3]), (272, l2[1])], width=3)
    draw_arrow(draw, [(272, l2[3]), (272, l3[1])], width=3)

    # Col 2 boxes: x=644..1176 (w=532, cx=910)
    m_old = (644, 124, 1176, 368)
    m_new = (644, 424, 1176, 732)

    draw_node_box(
        draw,
        m_old,
        "对比基线：传统整帧统一压缩传输",
        [
            "• 整张画面统一编码，不区分区域重要度",
            "• 无关动态背景吃掉码率，整图被迫压糊",
            "• 弱网下旧帧在队列积压，滞后现场数秒",
            "• 后果：灯色与数字读数模糊且发现延迟",
        ],
        f_node_title,
        f_node_body,
        border_width=2,
        dashed=True,
    )
    draw_label_pill(draw, 910, 396, ["针对以上痛点进行优化对比"], f_label_bold, pad_x=14, pad_y=4)

    draw_node_box(
        draw,
        m_new,
        "本课题方案：区域拆分 + 防积压调度",
        [
            "• ① 低频低清全景底图：省流量维持全局视野",
            "• ② 高频高清关键贴片：集中预算保灯与数字",
            "• ③ 质量门控清晰计龄：底图不掩盖细节模糊",
            "• ④ 单槽覆写未发旧帧：有新帧即淘汰旧候选",
            "• ⑤ 拥塞时降背景保关键区，平稳后逐步恢复",
        ],
        f_node_title,
        f_node_body,
        border_width=4,
        dashed=False,
    )

    # Col 3 nodes: x=1328..1748 (w=420, cx=1538)
    r1 = (1328, 134, 1748, 392)
    r2 = (1328, 466, 1748, 732)

    draw_node_box(
        draw,
        r1,
        "手机浏览器接收与分层拼接",
        [
            "• 报文校验与异步解码，界面不卡",
            "• 将高清关键贴片精准叠回底图",
            "• 底图代次同步，防止撕裂与错位",
            "• 局部丢包保底图清晰并标局部陈旧",
        ],
        f_node_title,
        f_node_body,
        border_width=3,
    )
    draw_node_box(
        draw,
        r2,
        "远程观察效果与绘制确认",
        [
            "• 效果：全局位置可辨，关键区清晰",
            "• 效果：告别旧帧排队，紧跟现场变化",
            "• 闭环：上屏绘制即回传确认号与耗时",
            "• 实验：同源对比证明正确率与时效提升",
        ],
        f_node_title,
        f_node_body,
        border_width=3,
    )
    draw_arrow(draw, [(1538, r1[3]), (1538, r2[1])], width=3)

    # Inter-column arrows (Col 1 -> Col 2 -> Col 3)
    # 1) L3 -> Old baseline (dashed elbow cleanly below L3 header line at y=574)
    draw_arrow(
        draw,
        [(492, 602), (568, 602), (568, 246), (644, 246)],
        width=3,
        dashed=True,
    )
    draw_label_pill(draw, 568, 410, ["传统", "对比"], f_label, pad_x=8, pad_y=4, outline=True)

    # 2) L3 -> New proposal (solid thick arrow at y=676)
    draw_arrow(draw, [(492, 676), (644, 676)], width=4, dashed=False)
    draw_label_pill(draw, 568, 718, ["本课题", "主链路"], f_label_bold, pad_x=8, pad_y=4)

    # 3) New proposal -> R1 (solid elbow between Col 2 and Col 3)
    draw_arrow(
        draw,
        [(1176, 588), (1252, 588), (1252, 263), (1328, 263)],
        width=4,
        dashed=False,
    )
    draw_label_pill(draw, 1252, 420, ["低清底图", "+", "高清贴片"], f_label_bold, pad_x=8, pad_y=5, outline=True)

    # 4) Bottom return feedback loop: R2 bottom -> (1538, 836) -> (272, 836) -> L3 bottom
    draw_arrow(
        draw,
        [(1538, r2[3]), (1538, 838), (272, 838), (272, l3[3])],
        width=3,
        dashed=True,
    )
    draw_label_pill(
        draw,
        905,
        838,
        ["上行绘制确认与拥塞反馈（手机回传“已清晰绘制”序号与渲染耗时，驱动树莓派动态调整码率配额与刷新节奏）"],
        f_label,
        pad_x=16,
        pad_y=7,
        outline=True,
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT_PATH, dpi=(300, 300))
    print(f"Saved {OUT_PATH} ({W}x{H})")


if __name__ == "__main__":
    build_figure()
