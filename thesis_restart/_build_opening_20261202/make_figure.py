"""Draw a simple four-step workflow for the opening report."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).with_name("figure_algorithm.png")
FONT = r"C:\Windows\Fonts\msyh.ttc"
im = Image.new("RGB", (1800, 920), "white")
d = ImageDraw.Draw(im)
black = "#111111"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT, size, index=1 if bold else 0)


def arrow(points: list[tuple[int, int]], dashed: bool = False) -> None:
    for a, b in zip(points, points[1:]):
        x1, y1 = a
        x2, y2 = b
        if dashed:
            length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
            for k in range(0, int(length), 24):
                end = min(k + 13, length)
                d.line((x1 + (x2 - x1) * k / length,
                        y1 + (y2 - y1) * k / length,
                        x1 + (x2 - x1) * end / length,
                        y1 + (y2 - y1) * end / length), fill=black, width=4)
        else:
            d.line((x1, y1, x2, y2), fill=black, width=5)
    x1, y1 = points[-2]
    x2, y2 = points[-1]
    if abs(x2 - x1) > abs(y2 - y1):
        s = 1 if x2 > x1 else -1
        head = ((x2, y2), (x2 - s * 20, y2 - 11), (x2 - s * 20, y2 + 11))
    else:
        s = 1 if y2 > y1 else -1
        head = ((x2, y2), (x2 - 11, y2 - s * 20), (x2 + 11, y2 - s * 20))
    d.polygon(head, fill=black)


def box(x: int, y: int, title: str, line1: str, line2: str) -> None:
    d.rectangle((x, y, x + 780, y + 220), outline=black, width=4)
    d.line((x, y + 78, x + 780, y + 78), fill=black, width=3)
    d.text((x + 24, y + 12), title, font=font(46, bold=True), fill=black)
    d.text((x + 28, y + 96), line1, font=font(37), fill=black)
    d.text((x + 28, y + 150), line2, font=font(37), fill=black)


d.rectangle((26, 26, 1774, 894), outline=black, width=4)
d.text((70, 51), "语义自适应视频传输的基本流程", font=font(55, bold=True), fill=black)

box(70, 155, "1  采集工业画面", "树莓派5只读获取摄像头图像", "记录画面采集时间")
box(950, 155, "2  标注关键区域", "选出报警灯、读数和配件位置", "判断这些位置是否发生变化")
box(950, 475, "3  优先传送关键画面", "关键区域变化时先发清晰图", "定期发送较小的全景图")
box(70, 475, "4  手机显示与反馈", "浏览器合成并显示画面", "记录显示时间并反馈")

arrow([(850, 265), (950, 265)])
arrow([(1340, 375), (1340, 475)])
arrow([(950, 585), (850, 585)])
arrow([(460, 695), (460, 735), (1340, 735), (1340, 695)], dashed=True)
d.text((750, 691), "显示反馈用于调整发送节奏", font=font(32), fill=black)

d.text((75, 778), "发送规则：关键位置优先更新，全景定期补充。", font=font(38), fill=black)
d.text((75, 833), "网络变慢时减少背景图像，跳过已经过时的画面。", font=font(38), fill=black)

im.save(OUT, optimize=True)
print(OUT)
