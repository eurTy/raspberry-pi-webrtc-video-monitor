from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_PATH = Path(__file__).resolve().parent / "_figures_v3" / "fig3_1_algorithm_logic.png"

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
            # shorten last segment slightly before arrowhead tip
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            dist = (dx * dx + dy * dy) ** 0.5
            if dist > head_len:
                ux, uy = dx / dist, dy / dist
                p2_line = (int(round(p2[0] - ux * (head_len - 3))), int(round(p2[1] - uy * (head_len - 3))))
            else:
                p2_line = p2
        else:
            p2_line = p2

        if dashed:
            draw_dashed_line(draw, p1, p2_line, width=width, dash=11, gap=7)
        else:
            draw.line([p1, p2_line], fill=FG, width=width)

    # Arrowhead at final point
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
) -> None:
    x1, y1, x2, y2 = box
    draw.rectangle([x1, y1, x2, y2], fill=BG, outline=FG, width=2)
    header_h = 46
    draw.line([(x1, y1 + header_h), (x2, y1 + header_h)], fill=FG, width=2)

    tw, th = text_size(draw, title, font_title)
    max_w = (x2 - x1) - 24
    assert tw <= max_w, f"Title overflow: {title} ({tw} > {max_w})"
    draw.text((x1 + ((x2 - x1) - tw) // 2, y1 + (header_h - th) // 2 - 2), title, fill=FG, font=font_title)

    y_cur = y1 + header_h + 16
    line_step = 36
    for line in bullets:
        lw, _ = text_size(draw, line, font_body)
        assert lw <= max_w, f"Bullet overflow: {line} ({lw} > {max_w})"
        draw.text((x1 + 18, y_cur), line, fill=FG, font=font_body)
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

    f_group = load_font(True, 26)
    f_node_title = load_font(True, 22)
    f_node_body = load_font(False, 19)
    f_label = load_font(False, 18)

    # Outer containers
    top_box = (40, 26, 1760, 566)
    bot_box = (40, 646, 1760, 892)

    draw.rectangle(top_box, fill=BG, outline=FG, width=3)
    draw.text((70, 44), "快环实时决策流程（单帧节拍）", fill=FG, font=f_group)

    draw_dashed_rect(draw, bot_box, width=3, dash=14, gap=8)
    draw.text((70, 662), "慢环闭环反馈与动态调节（秒级周期）", fill=FG, font=f_group)

    # 2x3 snake nodes inside top_box
    col1 = (80, 540)    # w=460, cx=310
    col2 = (615, 1075)  # w=460, cx=845
    col3 = (1150, 1610) # w=460, cx=1380
    row1 = (102, 282)   # h=180, cy=192
    row2 = (362, 542)   # h=180, cy=452

    n1 = (col1[0], row1[0], col1[1], row1[1])
    n2 = (col2[0], row1[0], col2[1], row1[1])
    n3 = (col3[0], row1[0], col3[1], row1[1])
    n4 = (col3[0], row2[0], col3[1], row2[1])
    n5 = (col2[0], row2[0], col2[1], row2[1])
    n6 = (col1[0], row2[0], col1[1], row2[1])

    draw_node_box(
        draw,
        n1,
        "1. 只读获取最新完整帧",
        [
            "• 共享内存只读接入采集链路",
            "• 仅读最新完整帧，防阻塞与撕裂",
            "• 绑定采集时间戳与递增帧序号",
        ],
        f_node_title,
        f_node_body,
    )
    draw_node_box(
        draw,
        n2,
        "2. 异构轻量特征提取",
        [
            "• 压缩域快速降采样生成低清底图",
            "• 融合边缘梯度/运动密度/高对比度",
            "• 空间平滑定位核心语义候选区",
        ],
        f_node_title,
        f_node_body,
    )
    draw_node_box(
        draw,
        n3,
        "3. 质量门控清晰帧龄",
        [
            "• 联合清晰度、边界完整与亮度门控",
            "• 仅达标刷新清晰帧龄，如式(3-1)",
            "• 抑制关键区模糊重影与残缺滞留",
        ],
        f_node_title,
        f_node_body,
    )
    draw_node_box(
        draw,
        n4,
        "4. 性价比优先级择优",
        [
            "• 评估“收益×有效帧龄/预计字节”",
            "• 结合可用码率配额排序，如式(3-2)",
            "• 择优刷新底图或单一核心区贴片",
        ],
        f_node_title,
        f_node_body,
    )
    draw_node_box(
        draw,
        n5,
        "5. 单次按需编码与防积压发送",
        [
            "• 仅对选中目标单次按需编码省算力",
            "• 超预算最多降一档重编，限尾延迟",
            "• 单槽覆写未发旧包并按配额发包",
        ],
        f_node_title,
        f_node_body,
    )
    draw_node_box(
        draw,
        n6,
        "6. 移动端分层合成与绘制确认",
        [
            "• 接收端双缓冲防撕裂分层合成显示",
            "• 局部丢包保底图清晰并标局部陈旧",
            "• 回传实际绘制确认号与渲染耗时",
        ],
        f_node_title,
        f_node_body,
    )

    # Solid fast-loop arrows: 1 -> 2 -> 3 -> 4 -> 5 -> 6
    draw_arrow(draw, [(col1[1], 192), (col2[0], 192)], width=3, dashed=False)
    draw_arrow(draw, [(col2[1], 192), (col3[0], 192)], width=3, dashed=False)
    draw_arrow(draw, [(1380, row1[1]), (1380, row2[0])], width=3, dashed=False)
    draw_arrow(draw, [(col3[0], 452), (col2[1], 452)], width=3, dashed=False)
    draw_arrow(draw, [(col2[0], 452), (col1[1], 452)], width=3, dashed=False)

    # Sub-boxes inside slow-loop bottom box
    b1 = (80, 714, 540, 864)
    b2 = (615, 714, 1145, 864)
    b3 = (1220, 714, 1720, 864)

    draw_node_box(
        draw,
        b1,
        "状态统计与拥塞判定",
        [
            "• 统计绘制确认滞后与发送队列深度",
            "• 比对实测编码字节与预测偏差",
        ],
        f_node_title,
        f_node_body,
    )
    draw_node_box(
        draw,
        b2,
        "码率配额与策略动态调节",
        [
            "• 拥塞时乘性降载并优先保关键区",
            "• 链路平稳后按加性步长逐步回调",
        ],
        f_node_title,
        f_node_body,
    )
    draw_node_box(
        draw,
        b3,
        "兜底刷新与状态更新",
        [
            "• 最长刷新间隔兜底防止非重点饿死",
            "• 更新清晰版本表、预算与底图节奏",
        ],
        f_node_title,
        f_node_body,
    )

    # Flow inside slow loop
    draw_arrow(draw, [(b1[2], 789), (b2[0], 789)], width=3, dashed=False)
    draw_arrow(draw, [(b2[2], 789), (b3[0], 789)], width=3, dashed=False)

    # Slow-loop dashed feedback connections
    # 1) Node 6 -> Bottom Box (Stat box)
    draw_arrow(draw, [(310, row2[1]), (310, bot_box[1])], width=3, dashed=True)
    draw_label_pill(draw, 310, 606, ["绘制确认与耗时反馈"], f_label, pad_x=12, pad_y=4)

    # 2) Bottom Box -> Node 4 (Quota & base cadence)
    draw_arrow(draw, [(1380, bot_box[1]), (1380, row2[1])], width=3, dashed=True)
    draw_label_pill(draw, 1380, 606, ["更新码率配额与底图节奏"], f_label, pad_x=12, pad_y=4)

    # 3) Bottom Box -> Node 3 (Confirmed clear versions via right corridor x=1685)
    draw_arrow(
        draw,
        [(1685, bot_box[1]), (1685, 192), (col3[1], 192)],
        width=3,
        dashed=True,
    )
    draw_label_pill(draw, 1685, 395, ["更新已确认", "清晰版本"], f_label, pad_x=8, pad_y=5)

    # Legend in bottom-right of top header band or clean note? Keep header uncluttered: add small legend at top-right of top_box
    leg_x = 1235
    leg_y = 58
    draw.line([(leg_x, leg_y), (leg_x + 48, leg_y)], fill=FG, width=3)
    draw.text((leg_x + 56, leg_y - 13), "快环实时流", fill=FG, font=f_label)
    draw_dashed_line(draw, (leg_x + 185, leg_y), (leg_x + 233, leg_y), width=3, dash=10, gap=6)
    draw.text((leg_x + 241, leg_y - 13), "慢环闭环反馈", fill=FG, font=f_label)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT_PATH, dpi=(300, 300))
    print(f"Saved {OUT_PATH} ({W}x{H})")


if __name__ == "__main__":
    build_figure()
