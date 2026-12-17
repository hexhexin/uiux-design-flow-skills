#!/usr/bin/env python3
"""找截图里的大块竖向空白，给审稿的人当线索（不是判决）。

用法：python3 blank_audit.py <ui-mockup-shots 的输出目录> [--min 40]

把每张图里「整行几乎同一个颜色」的连续行合成一段，列出高度 ≥ --min（CSS px）的。
只看画框中间 88% 的宽度；最上和最下的外边距不算。局部空白（半边空、卡片内空行）查不出来，仍要看图。
"""
import argparse
import pathlib
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("需要 Pillow：pip install Pillow")

SCALE = 2  # shots.py 固定按 2 倍截图


def content_box(im):
    """画框外的底色按左上角像素算，裁掉它得到画框范围。"""
    from PIL import ImageChops
    diff = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((2, 2))))
    return diff.convert("L").point(lambda v: 255 if v > 6 else 0).getbbox()


def bands(path, min_css):
    im = Image.open(path).convert("RGB")
    box = content_box(im)
    if not box:
        return None, []
    im = im.crop(box)
    w, h = im.size
    mid = im.crop((int(w * .06), 0, int(w * .94), h)).resize((160, h))
    px = mid.load()
    blank = []
    for y in range(h):
        row = [px[x, y] for x in range(160)]
        blank.append(all(max(c) - min(c) <= 6 for c in zip(*row)))
    out, start = [], None
    for y in range(h + 1):
        if y < h and blank[y]:
            start = y if start is None else start
        elif start is not None:
            if 0 < start and (y - start) / SCALE >= min_css:
                out.append((start // SCALE, y // SCALE, (y - start) // SCALE, y >= h - 60))
            start = None
    return h // SCALE, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--min", type=int, default=40)
    a = ap.parse_args()
    files = [p for p in sorted(pathlib.Path(a.dir).glob("*.png")) if not p.name.startswith("_")]
    if not files:
        sys.exit(f"{a.dir} 里没有 PNG")
    hit = 0
    for p in files:
        h, bs = bands(p, a.min)
        if h is None:
            print(f"{p.stem}: 整张空白，截图可能坏了")
            hit += 1
        elif bs:
            hit += 1
            print(f"{p.stem}（框高 {h}）: " + "；".join(
                f"y {s}–{e} 空 {n}px{'（到底）' if end else ''}" for s, e, n, end in bs))
    print(f"\n{len(files)} 屏，{hit} 屏有 ≥ {a.min}px 的空白段。逐条看图判断，列表很短的页面底部留白属正常。")


if __name__ == "__main__":
    main()
