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
        raw_rows.append(0)  # filter type 0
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


def _sd_rounded_box(px: float, py: float, cx: float, cy: float, hx: float, hy: float, r: float) -> float:
    dx = abs(px - cx) - hx + r
    dy = abs(py - cy) - hy + r
    out_d = math.hypot(max(dx, 0.0), max(dy, 0.0))
    in_d = min(max(dx, dy), 0.0)
    return out_d + in_d - r


def render_icon(size: int) -> bytes:
    """Render an anti-aliased obsidian rounded-square badge with glowing cyan island & cyber pet."""
    buf = bytearray(size * size * 4)
    aa = 1.25 / size

    for y in range(size):
        ny = (y + 0.5) / size
        for x in range(size):
            nx = (x + 0.5) / size

            # Outer rounded-square dark obsidian plate
            d_outer = _sd_rounded_box(nx, ny, 0.5, 0.5, 0.44, 0.44, 0.14)
            if d_outer < aa:
                alpha = max(0.0, min(1.0, (aa - d_outer) / (2.0 * aa)))
                # Subtle vertical gradient (#0c101b -> #172033)
                bg_r = int(12 + ny * 11)
                bg_g = int(16 + ny * 16)
                bg_b = int(27 + ny * 24)
                _blend_pixel(buf, size, x, y, bg_r, bg_g, bg_b, int(alpha * 255))

                # Subtle cyan rim glow along outer border
                if -0.035 < d_outer < 0.005:
                    rim_alpha = (1.0 - abs(d_outer + 0.015) / 0.025) * 0.65 * alpha
                    if rim_alpha > 0:
                        _blend_pixel(buf, size, x, y, 56, 189, 248, int(rim_alpha * 255))

            # Central Dynamic Island capsule
            d_pill = _sd_rounded_box(nx, ny, 0.5, 0.58, 0.36, 0.15, 0.15)
            if d_pill < aa:
                p_alpha = max(0.0, min(1.0, (aa - d_pill) / (2.0 * aa)))
                _blend_pixel(buf, size, x, y, 5, 8, 15, int(p_alpha * 255))
                if abs(d_pill) < 0.022:
                    edge_a = (1.0 - abs(d_pill) / 0.022) * p_alpha
                    _blend_pixel(buf, size, x, y, 34, 211, 238, int(edge_a * 235))

            # Glowing cyber pet head sitting atop the pill
            d_pet = _sd_rounded_box(nx, ny, 0.5, 0.34, 0.15, 0.11, 0.05)
            if d_pet < aa:
                pet_a = max(0.0, min(1.0, (aa - d_pet) / (2.0 * aa)))
                _blend_pixel(buf, size, x, y, 56, 189, 248, int(pet_a * 255))

            # Pet left & right ears
            for ear_cx in (0.39, 0.61):
                d_ear = _sd_rounded_box(nx, ny, ear_cx, 0.22, 0.04, 0.045, 0.015)
                if d_ear < aa:
                    ea = max(0.0, min(1.0, (aa - d_ear) / (2.0 * aa)))
                    _blend_pixel(buf, size, x, y, 2, 132, 199, int(ea * 255))

            # Visor strip + glowing eyes inside pet head
            d_visor = _sd_rounded_box(nx, ny, 0.5, 0.345, 0.11, 0.045, 0.02)
            if d_visor < aa:
                va = max(0.0, min(1.0, (aa - d_visor) / (2.0 * aa)))
                _blend_pixel(buf, size, x, y, 15, 23, 42, int(va * 255))

            for eye_cx in (0.445, 0.555):
                d_eye = _sd_rounded_box(nx, ny, eye_cx, 0.345, 0.022, 0.025, 0.01)
                if d_eye < aa:
                    ea = max(0.0, min(1.0, (aa - d_eye) / (2.0 * aa)))
                    _blend_pixel(buf, size, x, y, 224, 242, 254, int(ea * 255))

            # Equalizer bars inside the island capsule
            for bar_idx, (bx, bh) in enumerate([(0.30, 0.045), (0.35, 0.075), (0.40, 0.055)]):
                d_bar = _sd_rounded_box(nx, ny, bx, 0.58, 0.014, bh, 0.008)
                if d_bar < aa:
                    ba = max(0.0, min(1.0, (aa - d_bar) / (2.0 * aa)))
                    _blend_pixel(buf, size, x, y, 34, 211, 238, int(ba * 255))

            # Status dot on right side of capsule
            d_dot = math.hypot(nx - 0.70, ny - 0.58) - 0.038
            if d_dot < aa:
                da = max(0.0, min(1.0, (aa - d_dot) / (2.0 * aa)))
                _blend_pixel(buf, size, x, y, 16, 185, 129, int(da * 255))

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
