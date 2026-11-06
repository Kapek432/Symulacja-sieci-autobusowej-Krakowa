import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

parser = argparse.ArgumentParser(
    description="Mapa kontrolna obiektów i wejść; nie zamraża punktów podróży"
)
parser.add_argument("--walking", type=Path, required=True)
parser.add_argument("--buildings", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
walking = json.loads(args.walking.read_text())
buildings = json.loads(args.buildings.read_text())
fig, axes = plt.subplots(1, 2, figsize=(13, 6))
for ax, name, lat, lon, wid in [
    (axes[0], "Klub Studio", 50.06811, 19.908025, 231815725),
    (axes[1], "Arena - wejście 1", 50.067687, 19.9905823, 292867512),
]:

    def xy(point, lon=lon, lat=lat):
        return ((point["lon"] - lon) * 71500, (point["lat"] - lat) * 111200)

    roads = []
    foot = []
    for obj in walking["elements"]:
        if obj["type"] == "way" and obj.get("geometry"):
            pts = [xy(p) for p in obj["geometry"]]
            if not any(abs(x) < 180 and abs(y) < 180 for x, y in pts):
                continue
            (
                foot
                if obj.get("tags", {}).get("highway")
                in ["footway", "steps", "pedestrian"]
                else roads
            ).append(pts)
        if obj["type"] == "node" and obj.get("tags", {}).get("entrance"):
            x, y = xy(obj)
            if abs(x) < 160 and abs(y) < 160:
                ax.plot(x, y, "o", color="darkorange", markersize=4)
                if obj.get("tags", {}).get("ref") in ["1", "2", "3", "4"]:
                    ax.annotate(
                        obj["tags"]["ref"],
                        (x, y),
                        xytext=(4, 4),
                        textcoords="offset points",
                    )
    ax.add_collection(
        LineCollection(
            roads, colors="#b5b5b5", linewidths=0.8, label="Pozostałe drogi OSM"
        )
    )
    ax.add_collection(
        LineCollection(foot, colors="#208e88", linewidths=1.3, label="Drogi piesze OSM")
    )
    for b in buildings["elements"]:
        pts = [xy(p) for p in b["geometry"]]
        ax.fill(
            [p[0] for p in pts],
            [p[1] for p in pts],
            facecolor="#d3d9ee",
            edgecolor="#223e91",
            alpha=0.7 if b["id"] == wid else 0.25,
        )
    ax.plot(0, 0, "x", color="crimson", markersize=10, label="Wskazany punkt źródłowy")
    ax.set(
        xlim=(-160, 160),
        ylim=(-160, 160),
        aspect="equal",
        title=name,
        xlabel="Odległość na wschód [m]",
        ylabel="Odległość na północ [m]",
    )
    ax.grid(alpha=0.2)
axes[0].legend(loc="lower left", fontsize=8)
fig.suptitle("Lokalizacja obiektów i wejść - kontrola źródeł, bez zatwierdzenia dojść")
fig.text(
    0.5,
    0.015,
    "OSM © OpenStreetMap contributors, ODbL; snapshot 06.10.2026. Studio: lokalizacja ze strony klubu; Arena: węzeł wejścia 1.",
    ha="center",
    fontsize=8,
)
fig.tight_layout(rect=(0, 0.04, 1, 0.94))
args.output.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(args.output, dpi=160)
