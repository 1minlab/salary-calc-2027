#!/usr/bin/env python3
"""og.png (1200×630) 생성 스크립트 — Pillow + numpy로 직접 그립니다.
실행: python3 mini-apps/salary-calc-2027/tests/make_og.py
"""
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "og.png"

FONT_DIR = pathlib.Path("/workspace/money/kospi200-stock-flow-2026-12-27/_engine/fonts")
BOLD = str(FONT_DIR / "NotoSansKR-Bold.ttf")
REG = str(FONT_DIR / "NotoSansCJKkr-Regular.ttf")
if not pathlib.Path(BOLD).exists():
    BOLD = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
if not pathlib.Path(REG).exists():
    REG = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

W, H = 1200, 630


def font(path, size):
    return ImageFont.truetype(path, size)


def fit_size(draw, text, path, start, min_size, max_width):
    size = start
    while size > min_size:
        f = font(path, size)
        if draw.textlength(text, font=f) <= max_width:
            return size
        size -= 1
    return min_size


# ---------- 배경: 짙은 남색 → 청록 대각선 그라데이션 ----------
ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
t = xs / W * 0.55 + ys / H * 0.45
c1 = np.array([10, 16, 28], dtype=np.float32)
c2 = np.array([12, 58, 70], dtype=np.float32)
bg = c1[None, None, :] + (c2 - c1)[None, None, :] * t[..., None]
glow = np.exp(-(((xs - 930) / 340) ** 2 + ((ys - 300) / 280) ** 2))
bg = bg + glow[..., None] * np.array([22, 128, 140], dtype=np.float32) * 0.55
glow2 = np.exp(-(((xs - 40) / 420) ** 2 + ((ys - 20) / 220) ** 2))
bg = bg + glow2[..., None] * np.array([18, 40, 66], dtype=np.float32) * 0.45
bg = np.clip(bg, 0, 255).astype(np.uint8)
img = Image.fromarray(bg, "RGB").convert("RGBA")
draw = ImageDraw.Draw(img)

# ---------- 왼쪽: 텍스트 ----------
LX = 60
LW = 590  # 오른쪽 카드 시작(680) 전까지

# 상단 pill
pill_f = font(BOLD, 24)
pill_text = "1minlab · 2027년 1월 기준"
tw = draw.textlength(pill_text, font=pill_f)
draw.rounded_rectangle([LX, 52, LX + tw + 40, 52 + 48], radius=24, fill=(20, 76, 92, 255))
draw.text((LX + 20, 52 + 24), pill_text, font=pill_f, fill=(158, 238, 244), anchor="lm")

# 제목 두 줄
title1, title2 = "2027 실수령액", "퇴직금·실업급여"
h1_size = min(
    fit_size(draw, title1, BOLD, 88, 48, LW),
    fit_size(draw, title2, BOLD, 88, 48, LW),
)
h1 = font(BOLD, h1_size)
y1 = 112
draw.text((LX - 3, y1), title1, font=h1, fill=(255, 255, 255))
draw.text((LX - 3, y1 + h1_size + 2), title2, font=h1, fill=(255, 255, 255))

# 부제
sub1 = "연봉·월급 실수령액부터 퇴직금, 실업급여까지"
sub2 = "2027년 공식 요율로 한 번에 계산"
sub_size = min(
    fit_size(draw, sub1, REG, 25, 17, LW),
    fit_size(draw, sub2, REG, 25, 17, LW),
)
sub_f = font(REG, sub_size)
ysub = y1 + h1_size * 2 + 34
draw.text((LX, ysub), sub1, font=sub_f, fill=(212, 232, 238))
draw.text((LX, ysub + sub_size + 12), sub2, font=sub_f, fill=(212, 232, 238))

# 키워드 칩
chip_f = font(BOLD, 19)
chips = ["최저임금 10,700원", "실업급여 68,480~70,568원"]
cy = ysub + sub_size * 2 + 34
cx = LX
for label in chips:
    cw = draw.textlength(label, font=chip_f) + 32
    if cx + cw > LX + LW:
        break
    draw.rounded_rectangle([cx, cy, cx + cw, cy + 42], radius=21, fill=(20, 78, 92, 255))
    draw.rounded_rectangle([cx, cy, cx + cw, cy + 42], radius=21, outline=(70, 152, 168, 255), width=2)
    draw.text((cx + 16, cy + 21), label, font=chip_f, fill=(218, 244, 248), anchor="lm")
    cx += cw + 10

# 하단 주소
addr_f = font(BOLD, 21)
draw.text((LX, 554), "1minlab.github.io/salary-calc-2027", font=addr_f, fill=(140, 184, 194))

# ---------- 오른쪽 카드 ----------
CX0, CY0, CX1, CY1 = 680, 44, 1150, 586
shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shadow)
sd.rounded_rectangle([CX0, CY0 + 18, CX1, CY1 + 18], radius=32, fill=(0, 0, 0, 170))
shadow = shadow.filter(ImageFilter.GaussianBlur(26))
img = Image.alpha_composite(img, shadow)
draw = ImageDraw.Draw(img)
draw.rounded_rectangle([CX0, CY0, CX1, CY1], radius=32, fill=(255, 255, 255, 255))

PX = CX0 + 30
RX = CX1 - 30
CW = RX - PX

# 라벨 + 큰 금액
draw.text((PX, CY0 + 26), "월 실수령액", font=font(BOLD, 22), fill=(86, 100, 106))
big = "3,556,577"
big_f = font(BOLD, fit_size(draw, big, BOLD, 62, 40, CW - 46))
draw.text((PX, CY0 + 58), big, font=big_f, fill=(17, 20, 26))
bw = draw.textlength(big, font=big_f)
draw.text((PX + bw + 6, CY0 + 58 + big_f.size - 26), "원", font=font(BOLD, 26), fill=(96, 108, 114))
draw.text((PX, CY0 + 138), "연봉 5,000만 · 식대 20만 · 가족 1명 기준", font=font(REG, 18), fill=(96, 108, 114))

# 구분 블록 3행
rows = [
    ("국민연금", "5.0%", "198,330원"),
    ("건강보험", "3.595%", "142,600원"),
    ("고용보험", "1.0%", "39,660원"),
]
ry = CY0 + 178
row_h = 62
for i, (name, rate, val) in enumerate(rows):
    y0 = ry + i * (row_h + 8)
    draw.rounded_rectangle([PX, y0, RX, y0 + row_h], radius=16, fill=(243, 245, 247, 255))
    draw.text((PX + 18, y0 + row_h / 2), name, font=font(BOLD, 21), fill=(32, 38, 46), anchor="lm")
    nw = draw.textlength(name, font=font(BOLD, 21))
    draw.text((PX + 18 + nw + 10, y0 + row_h / 2 + 1), rate, font=font(REG, 17), fill=(110, 120, 128), anchor="lm")
    draw.text((RX - 18, y0 + row_h / 2), val, font=font(BOLD, 22), fill=(17, 20, 26), anchor="rm")

# 카드 하단 강조 바
by0 = CY1 - 72
draw.rounded_rectangle([PX, by0, RX, by0 + 48], radius=24, fill=(222, 242, 245, 255))
bt = "2027.1.1 기준 · 4대보험·간이세액표 반영"
bf2 = font(BOLD, fit_size(draw, bt, BOLD, 19, 12, CW - 32))
draw.text((PX + 18, by0 + 24), bt, font=bf2, fill=(14, 70, 88), anchor="lm")

img.convert("RGB").save(OUT, "PNG", optimize=True)
print("saved", OUT, img.size, "h1_size=", h1_size, "sub_size=", sub_size)
