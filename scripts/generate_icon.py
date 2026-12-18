"""Generate multi-size Cyber Island .ico and .png icons using Python stdlib only."""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def _encode_rgba_png(width: int, height: int, rgba: bytearray) -> bytes:
    raw_rows = bytearray()
    stride = width * 4
    for y in range(height):
        raw_rows.append(0)
        raw_rows.extend(rgba[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def _blend_pixel(
    buf: bytearray, size: int, x: int, y: int, r: int, g: int, b: int, a: int
) -> None:
    if a <= 0 or x < 0 or y < 0 or x >= size or y >= size:
        return
    idx = (y * size + x) * 4
    sa = a / 255.0
    da = buf[idx + 3] / 255.0
    out_a = sa + da * (1.0 - sa)
    if out_a <= 1e-6:
        return
    buf[idx] = int((r * sa + buf[idx] * da * (1.0 - sa)) / out_a)
    buf[idx + 1] = int((g * sa + buf[idx + 1] * da * (1.0 - sa)) / out_a)
    buf[idx + 2] = int((b * sa + buf[idx + 2] * da * (1.0 - sa)) / out_a)
    buf[idx + 3] = int(min(255, round(out_a * 255)))


def _sd_rounded_box(
    px: float, py: float, cx: float, cy: float, hx: float, hy: float, r: float
) -> float:
    dx = abs(px - cx) - hx + r
    dy = abs(py - cy) - hy + r
    out_d = math.hypot(max(dx, 0.0), max(dy, 0.0))
    in_d = min(max(dx, dy), 0.0)
    return out_d + in_d - r


def _sd_four_point_star(px: float, py: float, cx: float, cy: float, radius: float) -> float:
    x = abs(px - cx) / max(1e-6, radius)
    y = abs(py - cy) / max(1e-6, radius)
    # Superellipse star profile: x^0.55 + y^0.55 <= 1
    d = (x**0.55 + y**0.55) - 1.0
    return d * radius * 0.55


def render_icon(size: int) -> bytes:
    """Render crisp squircle obsidian-indigo glass icon with glossy island pill & 4-point AI sparkle."""
    buf = bytearray(size * size * 4)
    aa = max(1.1 / size, 0.004)

    for y in range(size):
        ny = (y + 0.5) / size
        for x in range(size):
            nx = (x + 0.5) / size

            # 1. Outer Squircle Glass Plate (#090e1a -> #131c36)
            d_outer = _sd_rounded_box(nx, ny, 0.5, 0.5, 0.44, 0.44, 0.22)
            if d_outer < aa:
                alpha = max(0.0, min(1.0, (aa - d_outer) / (2.0 * aa)))
                # Diagonal deep obsidian-to-midnight-indigo gradient
                t = max(0.0, min(1.0, ny * 0.72 + nx * 0.28))
                bg_r = int(9 + t * 14)
                bg_g = int(14 + t * 18)
                bg_b = int(26 + t * 34)

                # Soft internal cyan ambient radial bloom around pill & star
                glow_d = math.hypot(nx - 0.52, ny - 0.48)
                glow = max(0.0, 1.0 - glow_d / 0.48) ** 2.2 * 0.36
                bg_r = min(255, int(bg_r + glow * 34))
                bg_g = min(255, int(bg_g + glow * 175))
                bg_b = min(255, int(bg_b + glow * 230))
                _blend_pixel(buf, size, x, y, bg_r, bg_g, bg_b, int(alpha * 255))

                # Specular top-weighted glass rim highlight
                if -0.028 < d_outer < 0.004:
                    rim_w = 1.0 - abs(d_outer + 0.012) / 0.018
                    top_bias = max(0.25, 1.15 - ny * 0.95)
                    rim_a = max(0.0, min(1.0, rim_w * top_bias * 0.72 * alpha))
                    _blend_pixel(buf, size, x, y, 125, 211, 252, int(rim_a * 255))

            # 2. Central Dynamic Island Glossy Capsule
            d_pill = _sd_rounded_box(nx, ny, 0.5, 0.5, 0.37, 0.165, 0.165)
            if d_pill < aa:
                p_alpha = max(0.0, min(1.0, (aa - d_pill) / (2.0 * aa)))
                _blend_pixel(buf, size, x, y, 4, 7, 14, int(p_alpha * 246))

                # Subtle glossy sheen along top half of capsule
                if ny < 0.50:
                    sheen = (0.50 - ny) / 0.165 * 0.16 * p_alpha
                    _blend_pixel(buf, size, x, y, 224, 242, 254, int(sheen * 255))

                # Crisp cyan capsule border
                if abs(d_pill) < 0.020:
                    edge_a = (1.0 - abs(d_pill) / 0.020) * p_alpha
                    _blend_pixel(buf, size, x, y, 56, 189, 248, int(edge_a * 235))

            # 3. Four Rounded Pill Equalizer Bars (cyan -> sky gradient)
            eq_specs = [
                (0.255, 0.048),
                (0.320, 0.088),
                (0.385, 0.064),
                (0.450, 0.098),
            ]
            for idx_b, (bx, bh) in enumerate(eq_specs):
                d_bar = _sd_rounded_box(nx, ny, bx, 0.5, 0.019, bh, 0.018)
                if d_bar < aa:
                    ba = max(0.0, min(1.0, (aa - d_bar) / (2.0 * aa)))
                    grad_k = idx_b / 3.0
                    br = int(34 + grad_k * 28)
                    bg = int(211 - grad_k * 20)
                    bb = int(238 + grad_k * 12)
                    _blend_pixel(buf, size, x, y, br, bg, bb, int(ba * 255))

            # 4. Glowing 4-Point AI Sparkle Star on Right Side of Capsule
            star_cx, star_cy = 0.675, 0.50
            star_dist = math.hypot(nx - star_cx, ny - star_cy)
            if star_dist < 0.17:
                halo = max(0.0, 1.0 - star_dist / 0.17) ** 2.4 * 0.45
                _blend_pixel(buf, size, x, y, 56, 189, 248, int(halo * 255))

            d_star = _sd_four_point_star(nx, ny, star_cx, star_cy, 0.095)
            if d_star < aa:
                sa = max(0.0, min(1.0, (aa - d_star) / (2.0 * aa)))
                # White-cyan core fade
                core_fade = max(0.0, 1.0 - star_dist / 0.095)
                sr = int(125 + core_fade * 130)
                sg = int(225 + core_fade * 30)
                sb = 255
                _blend_pixel(buf, size, x, y, sr, sg, sb, int(sa * 255))

            # Secondary micro-sparkle dot
            d_micro = _sd_four_point_star(nx, ny, 0.765, 0.425, 0.036)
            if d_micro < aa:
                ma = max(0.0, min(1.0, (aa - d_micro) / (2.0 * aa)))
                _blend_pixel(buf, size, x, y, 165, 243, 252, int(ma * 240))

    return _encode_rgba_png(size, size, buf)


def write_ico(path: Path, sizes: tuple[int, ...] = (16, 32, 48, 256)) -> None:
    png_blobs = [(s, render_icon(s)) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(png_blobs))
    offset = 6 + 16 * len(png_blobs)
    entries = bytearray()
    for size, blob in png_blobs:
        dim = 0 if size >= 256 else size
        entries.extend(
            struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset)
        )
        offset += len(blob)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + bytes(entries) + b"".join(b for _, b in png_blobs))


def main() -> None:
    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    ico_path = assets_dir / "cyber-island.ico"
    png_path = assets_dir / "cyber-island.png"

    write_ico(ico_path, (16, 32, 48, 256))
    png_path.write_bytes(render_icon(256))
    print(f"ICON_OK: {ico_path} ({ico_path.stat().st_size} bytes)")
    print(f"PNG_OK: {png_path} ({png_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
