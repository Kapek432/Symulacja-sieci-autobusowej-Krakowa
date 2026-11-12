"""Przycina warianty I3S do wspólnego prostokąta, zachowując interpolację UV."""

import json
import logging
import shutil
import struct
from pathlib import Path

import numpy as np

LOG = logging.getLogger(__name__)
ROOT = Path("data/msip_mesh_probe")
# x_min, z_min, x_max, z_max w istniejącym układzie lokalnym replayu.
RECT = (-1050.0, -250.0, -850.0, -60.0)


def clip_triangles(attributes, rect):
    triangles = attributes.reshape(-1, 3, 5)
    low = triangles[:, :, [0, 2]].min(axis=1)
    high = triangles[:, :, [0, 2]].max(axis=1)
    lower, upper = np.array(rect[:2]), np.array(rect[2:])
    inside = (low >= lower).all(axis=1) & (high <= upper).all(axis=1)
    outside = (high < lower).any(axis=1) | (low > upper).any(axis=1)
    result = [triangles[inside].reshape(-1, 5)]
    for triangle in triangles[~inside & ~outside]:
        polygon = list(triangle)
        for axis, bound, sign in (
            (0, rect[0], 1),
            (2, rect[1], 1),
            (0, rect[2], -1),
            (2, rect[3], -1),
        ):
            if not polygon:
                break
            clipped = []
            previous = polygon[-1]
            before = sign * (previous[axis] - bound) >= 0
            for current in polygon:
                after = sign * (current[axis] - bound) >= 0
                if before != after:
                    fraction = (bound - previous[axis]) / (
                        current[axis] - previous[axis]
                    )
                    clipped.append(previous + fraction * (current - previous))
                if after:
                    clipped.append(current)
                previous, before = current, after
            polygon = clipped
        for i in range(1, len(polygon) - 1):
            result.append(np.array([polygon[0], polygon[i], polygon[i + 1]]))
    return np.concatenate(result).astype("<f4")


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for name, source in (
        ("high", ROOT / "export"),
        ("medium", ROOT / "lod2/export"),
        ("low", ROOT / "lod4/export"),
    ):
        manifest = json.loads((source / "manifest.json").read_text())
        dest = ROOT / "comparison" / name
        dest.mkdir(parents=True, exist_ok=True)
        tiles = []
        for entry in manifest["tiles"]:
            payload = (source / entry["file"]).read_bytes()
            count = struct.unpack_from("<i", payload)[0]
            values = np.frombuffer(payload, dtype="<f4", offset=4)
            assert len(values) == 5 * count
            attributes = np.column_stack(
                [values[: 3 * count].reshape(-1, 3), values[3 * count :].reshape(-1, 2)]
            )
            clipped = clip_triangles(attributes, RECT)
            if not len(clipped):
                continue
            assert len(clipped) % 3 == 0 and np.isfinite(clipped).all()
            assert clipped[:, 0].min() >= RECT[0] - 0.001
            assert clipped[:, 0].max() <= RECT[2] + 0.001
            assert clipped[:, 2].min() >= RECT[1] - 0.001
            assert clipped[:, 2].max() <= RECT[3] + 0.001
            with (dest / entry["file"]).open("wb") as stream:
                stream.write(struct.pack("<i", len(clipped)))
                stream.write(clipped[:, :3].copy().tobytes())
                stream.write(clipped[:, 3:].copy().tobytes())
            shutil.copyfile(source / entry["texture"], dest / entry["texture"])
            tiles.append(
                {
                    **entry,
                    "vertices": len(clipped),
                    "min": clipped[:, :3].min(axis=0).tolist(),
                    "max": clipped[:, :3].max(axis=0).tolist(),
                }
            )
        result = {
            **manifest,
            "variant": name,
            "clip_rect_xz": RECT,
            "source_manifest": str(source / "manifest.json"),
            "tiles": tiles,
            "triangles": sum(t["vertices"] // 3 for t in tiles),
        }
        (dest / "manifest.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False)
        )
        LOG.info("%s: %s kafelków, %s trójkątów", name, len(tiles), result["triangles"])


if __name__ == "__main__":
    main()
