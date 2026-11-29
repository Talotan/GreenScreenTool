# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the ground textures and the icon in media/. Run: uv run python tools/make_textures.py

Everything is procedural with fixed seeds. The ground textures tile seamlessly: noise is filtered in the frequency
domain (periodic by construction) and every stamped detail wraps around the edges.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SIZE = 512
MEDIA = Path(__file__).resolve().parent.parent / "media"


def noise(rng, scale, stretch=(1.0, 1.0)):
    """Periodic noise with features about `scale` pixels wide, zero mean, unit deviation."""
    fy = np.fft.fftfreq(SIZE)[:, None] * stretch[1]
    fx = np.fft.fftfreq(SIZE)[None, :] * stretch[0]
    low_pass = np.exp(-((fx**2 + fy**2) * (scale**2) * 8.0))
    out = np.fft.ifft2(np.fft.fft2(rng.standard_normal((SIZE, SIZE))) * low_pass).real
    out -= out.mean()
    return out / out.std()


def shade(base, *layers):
    """base RGB plus (noise, RGB amplitude) layers."""
    img = np.ones((SIZE, SIZE, 3)) * np.array(base, float)
    for field, amp in layers:
        img += field[..., None] * np.array(amp, float)
    return img


def to_image(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def wrapped(draw_fn, x, y, reach):
    """Call draw_fn at (x, y) and at every wrapped copy that can reach the tile."""
    for dx in (-SIZE, 0, SIZE):
        for dy in (-SIZE, 0, SIZE):
            if -reach <= x + dx <= SIZE + reach and -reach <= y + dy <= SIZE + reach:
                draw_fn(x + dx, y + dy)


def grass():
    rng = np.random.default_rng(11)
    base = to_image(shade((64, 88, 34), (noise(rng, 14), (5, 6, 2)), (noise(rng, 6), (8, 11, 4))))
    draw = ImageDraw.Draw(base)
    greens = [(52, 76, 28), (72, 100, 36), (91, 122, 44), (112, 140, 52), (134, 152, 66), (98, 104, 46)]
    clump = noise(rng, 12)
    for _ in range(9000):
        x, y = rng.uniform(0, SIZE, 2)
        tone = int(np.clip(rng.normal(2.0 + clump[int(y), int(x)] * 0.9, 1.0), 0, len(greens) - 1))
        lean, length = rng.normal(0, 4.0), rng.uniform(5, 14)

        def blade(px, py, lean=lean, length=length, tone=tone):
            draw.line([(px, py), (px + lean * 0.4, py - length * 0.6), (px + lean, py - length)], greens[tone], 1)

        wrapped(blade, x, y, 20)
    return base


def snow():
    rng = np.random.default_rng(23)
    drift = noise(rng, 18)
    slope = np.roll(drift, 6, axis=0) - drift  # light from above: slopes facing it are brighter
    arr = shade((222, 230, 239), (drift, (2, 2, 1.5)), (slope, (11, 9.5, 6.5)), (noise(rng, 5), (3, 3, 2)),
                (noise(rng, 1), (3, 3, 3)))
    sparkle = rng.random((SIZE, SIZE))
    arr[sparkle > 0.997] = (255, 255, 255)
    return to_image(arr)


def sand():
    rng = np.random.default_rng(37)
    warp = noise(rng, 60)
    y = np.arange(SIZE)[:, None]
    ripple = np.sin(2 * np.pi * 11 * y / SIZE + warp * 0.8)  # whole number of waves, so it tiles
    img = to_image(shade((196, 167, 118), (noise(rng, 14), (4, 3.5, 3)), (ripple, (10, 9, 7)), (noise(rng, 4), (5, 5, 4)),
                         (noise(rng, 1), (11, 10, 9))))
    draw = ImageDraw.Draw(img)
    for _ in range(420):
        x, yy = rng.uniform(0, SIZE, 2)
        r = rng.uniform(0.6, 2.2)
        tone = int(rng.uniform(-45, 35))

        def pebble(px, py, r=r, tone=tone):
            draw.ellipse([px - r, py - r + 1, px + r, py + r + 1], (148, 122, 84))
            draw.ellipse([px - r, py - r, px + r, py + r], (188 + tone, 160 + tone, 116 + tone))

        wrapped(pebble, x, yy, 4)
    return img


def icon():
    """64x64: a chroma-green screen in a bronze frame."""
    big = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle([8, 8, 247, 247], 40, (58, 38, 18, 255))
    d.rounded_rectangle([18, 18, 237, 237], 32, (190, 146, 84, 255))
    d.rounded_rectangle([34, 34, 221, 221], 20, (74, 50, 24, 255))
    d.rounded_rectangle([44, 44, 211, 211], 14, (0, 214, 40, 255))
    d.polygon([(52, 52), (150, 52), (52, 150)], (60, 240, 92, 255))
    return big.resize((64, 64), Image.LANCZOS)


def main():
    MEDIA.mkdir(exist_ok=True)
    for name, make in (("grass", grass), ("snow", snow), ("sand", sand), ("icon", icon)):
        make().save(MEDIA / f"{name}.tga", compression=None)


if __name__ == "__main__":
    main()
