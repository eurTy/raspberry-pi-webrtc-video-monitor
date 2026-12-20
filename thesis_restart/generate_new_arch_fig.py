from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_PATH = Path(__file__).resolve().parent / "_figures_v3" / "fig3_1_yolov8_kalman_arch.png"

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


def draw_module_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    title: str,
    bullets: list[str],
    font_title: ImageFont.FreeTypeFont,
    font_body: ImageFont.FreeTypeFont,
) -> None:
    x1, y1, x2, y2 = box
    draw.rectangle([x1, y1, x2, y2], fill=BG, outline=FG, width=3)
    header_h = 66
    draw.line([(x1, y1 + header_h), (x2, y1 + header_h)], fill=FG, width=2)

    tw, th = text_size(draw, title, font_title)
    max_w = (x2 - x1) - 24
    assert tw <= max_w, f"Title overflow: {title} ({tw} > {max_w})"
    draw.text(
        (x1 + ((x2 - x1) - tw) // 2, y1 + (header_h - th) // 2 - 2),
        title,
        fill=FG,
        font=font_title,
    )

    body_top = y1 + header_h + 44
    line_step = 48
    for i, line in enumerate(bullets):
        lw, lh = text_size(draw, line, font_body)
        assert lw <= max_w, f"Bullet overflow: {line} ({lw} > {max_w})"
        y_line = body_top + i * line_step
        assert y_line + lh <= y2 - 12, f"Vertical overflow: {line}"
        draw.text((x1 + ((x2 - x1) - lw) // 2, y_line), line, fill=FG, font=font_body)


def draw_label_above(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y_bottom: int,
    text: str,
    font: ImageFont.FreeTypeFont,
) -> None:
    tw, th = text_size(draw, text, font)
    draw.rectangle(
        [cx - tw // 2 - 6, y_bottom - th - 6, cx + tw // 2 + 6, y_bottom],
        fill=BG,
    )
    draw.text((cx - tw // 2, y_bottom - th - 4), text, fill=FG, font=font)


def build_figure() -> None:
    W, H = 1800, 740
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    f_title = load_font(True, 25)
    f_body = load_font(False, 21)
    f_label = load_font(False, 19)
    f_feedback = load_font(False, 20)

    # Top legend
    draw.line([(1235, 28), (1285, 28)], fill=FG, width=3)
    draw.text((1295, 14), "前向媒体/控制流", fill=FG, font=f_label)
    draw_dashed_line(draw, (1485, 28), (1535, 28), width=3, dash=10, gap=6)
    draw.text((1545, 14), "异步反馈闭环", fill=FG, font=f_label)

    # 3 primary boxes
    b1 = (45, 64, 485, 454)     # w=440, h=390
    b2 = (595, 64, 1185, 454)   # w=590, h=390
    b3 = (1315, 64, 1755, 454)  # w=440, h=390

    draw_module_box(
        draw,
        b1,
        "3.1 自动检测与可读性预测",
        [
            "• YOLOv8n 自动检测报警灯与仪表",
            "• 框内执行局部状态变化检测",
            "• 压缩比-可读性在线预测模型",
            "• 输出最低可读质量门限与字节数",
        ],
        f_title,
        f_body,
    )

    draw_module_box(
        draw,
        b2,
        "3.2 卡尔曼估计与信息年龄（AoI）闭环调度",
        [
            "• 一维卡尔曼滤波平滑估计可用带宽",
            "• 跟踪各区域信息年龄与未更新缺口计数",
            "• 单步代价优化选择补传目标与质量档位",
            "• 最新帧单槽覆盖并主动淘汰超期旧帧",
        ],
        f_title,
        f_body,
    )

    draw_module_box(
        draw,
        b3,
        "3.3 接收端合成与回执",
        [
            "• 网页套接字接收两路独立流",
            "• 画布按坐标叠加全景与高清局部",
            "• 记录画面实际绘制完成时刻",
            "• 异步回传绘制帧号与吞吐量观测",
        ],
        f_title,
        f_body,
    )

    # 3.1 -> 3.2 arrow
    draw_arrow(draw, [(b1[2], 259), (b2[0], 259)], width=3)
    draw_label_above(draw, (b1[2] + b2[0]) // 2, 246, "目标与门限", f_label)

    # 3.2 -> 3.3 dual arrows
    draw_arrow(draw, [(b2[2], 215), (b3[0], 215)], width=3)
    draw_label_above(draw, (b2[2] + b3[0]) // 2, 203, "低清全景", f_label)

    draw_arrow(draw, [(b2[2], 315), (b3[0], 315)], width=4)
    draw_label_above(draw, (b2[2] + b3[0]) // 2, 303, "高清局部", f_label)

    # Bottom dashed feedback box spanning under 3.2 and 3.3
    fb_box = (595, 560, 1755, 696)
    draw_dashed_rect(draw, fb_box, width=3, dash=14, gap=8)
    fb_text = "异步反馈闭环：已绘制帧号 / 吞吐量观测值 z(k) / 渲染耗时 / 有效更新确认"
    ftw, fth = text_size(draw, fb_text, f_feedback)
    draw.text(
        (fb_box[0] + ((fb_box[2] - fb_box[0]) - ftw) // 2, fb_box[1] + ((fb_box[3] - fb_box[1]) - fth) // 2 - 2),
        fb_text,
        fill=FG,
        font=f_feedback,
    )

    # Dashed arrows: 3.3 bottom -> fb_box top; fb_box top -> 3.2 bottom
    x_r = (b3[0] + b3[2]) // 2
    x_m = (b2[0] + b2[2]) // 2
    draw_arrow(draw, [(x_r, b3[3]), (x_r, fb_box[1])], width=3, dashed=True)
    draw_arrow(draw, [(x_m, fb_box[1]), (x_m, b2[3])], width=3, dashed=True)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT_PATH, dpi=(300, 300))
    print(f"Saved {OUT_PATH} ({W}x{H})")


if __name__ == "__main__":
    build_figure()
