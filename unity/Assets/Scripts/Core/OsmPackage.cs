using System;
using System.Collections.Generic;
using System.IO;
using Newtonsoft.Json;
using UnityEngine;

namespace BusReplay.Core
{
    /// <summary>Manifest osm.json z uv run --group geodata export-osm (docs/unity/UNITY_OSM.md).</summary>
    public class OsmManifest
    {
        public class OriginData { public double lat, lon; }
        public class RectData
        {
            [JsonProperty("x_min")] public float XMin;
            [JsonProperty("z_min")] public float ZMin;
            [JsonProperty("x_max")] public float XMax;
            [JsonProperty("z_max")] public float ZMax;
        }
        public class MeshEntry
        {
            [JsonProperty("tile")] public int[] Tile;
            [JsonProperty("layer")] public string Layer;
            [JsonProperty("file")] public string File;
            [JsonProperty("vertices")] public int Vertices;
            [JsonProperty("indices")] public int Indices;
            [JsonProperty("sha256")] public string Sha256;
        }

        [JsonProperty("schema_version")] public int SchemaVersion;
        [JsonProperty("origin")] public OriginData Origin;
        [JsonProperty("local_rect")] public RectData LocalRect;
        [JsonProperty("terrain_manifest_sha256")] public string TerrainManifestSha256;
        [JsonProperty("attribution")] public string Attribution;
        [JsonProperty("layers")] public string[] Layers;
        [JsonProperty("meshes")] public MeshEntry[] Meshes;

        public static OsmManifest Parse(string json)
        {
            OsmManifest m;
            try { m = JsonConvert.DeserializeObject<OsmManifest>(json); }
            catch (JsonException e) { throw new ReplayDataException("osm.json: " + e.Message); }
            if (m == null || m.SchemaVersion != 1)
                throw new ReplayDataException("osm.json: nieprawidlowy schema_version");
            if (m.Origin == null || Math.Abs(m.Origin.lat - 50.0617) > 1e-7 || Math.Abs(m.Origin.lon - 19.9373) > 1e-7)
                throw new ReplayDataException("osm.json: origin niezgodny z ukladem replayu");
            if (m.LocalRect == null || string.IsNullOrEmpty(m.TerrainManifestSha256) || m.Meshes == null || m.Layers == null)
                throw new ReplayDataException("osm.json: brak local_rect, terrain_manifest_sha256, layers lub meshes");
            foreach (var e in m.Meshes)
            {
                if (e == null || !OsmStyle.IsLayer(e.Layer))
                    throw new ReplayDataException("osm.json: nieznana warstwa " + e?.Layer);
                if (e.Vertices < 0 || e.Indices < 0 || e.Indices % 3 != 0 || e.Tile == null || e.Tile.Length != 2)
                    throw new ReplayDataException("osm.json: nieprawidlowa siatka " + e.File);
                if (string.IsNullOrEmpty(e.File) || e.File.Contains("/") || e.File.Contains("\\") ||
                    e.File.Contains(":") || e.File == "." || e.File == "..")
                    throw new ReplayDataException("osm.json: pliki musza lezec w katalogu manifestu");
            }
            return m;
        }
    }

    public readonly struct OsmMesh
    {
        public readonly Vector2[] XZ;
        public readonly int[] Indices;
        public OsmMesh(Vector2[] xz, int[] indices) { XZ = xz; Indices = indices; }
    }

    /// <summary>Plik .bin: int32 V, int32 I, float32[2V] (x, z), int32[I]; little-endian.</summary>
    public static class OsmMeshFile
    {
        public static OsmMesh Parse(byte[] bytes, int vertices, int indices)
        {
            long expected = 8L + 8L * vertices + 4L * indices;
            if (bytes == null || bytes.Length != expected)
                throw new ReplayDataException($"Siatka OSM: {bytes?.Length ?? 0} B, oczekiwano {expected} B");
            using (var reader = new BinaryReader(new MemoryStream(bytes)))
            {
                if (reader.ReadInt32() != vertices || reader.ReadInt32() != indices)
                    throw new ReplayDataException("Siatka OSM: naglowek niezgodny z manifestem");
                var xz = new Vector2[vertices];
                for (int i = 0; i < vertices; i++) xz[i] = new Vector2(reader.ReadSingle(), reader.ReadSingle());
                var idx = new int[indices];
                for (int i = 0; i < indices; i++)
                {
                    idx[i] = reader.ReadInt32();
                    if (idx[i] < 0 || idx[i] >= vertices)
                        throw new ReplayDataException("Siatka OSM: indeks poza zakresem wierzcholkow");
                }
                return new OsmMesh(xz, idx);
            }
        }
    }

    /// <summary>Styl mapy: kolory, wysokosc nad terenem i kolejnosc rysowania (od dolu).</summary>
    public static class OsmStyle
    {
        /// <summary>Uniesienie tras w NetworkRenderer; warstwy OSM musza lezec nizej.</summary>
        public const float RouteOffset = 0.25f;
        public const float MapSaturation = 0.25f;
        public const float MapBrightness = 0.75f;
        /// <summary>Kolor tras przy wlaczonej mapie (jak na makiecie stylu mapy); szary Route.mat ginie na jezdniach.</summary>
        public static readonly Color32 RouteColor = new Color32(235, 120, 20, 255);

        static readonly Dictionary<string, (Color32 color, float offset, int order)> Layers =
            new Dictionary<string, (Color32, float, int)>
            {
                {"green", (new Color32(120, 185, 100, 255), 0.04f, 1)},
                {"water", (new Color32(110, 160, 220, 255), 0.05f, 2)},
                {"footway", (new Color32(225, 215, 190, 255), 0.08f, 3)},
                {"road_casing", (new Color32(150, 150, 150, 255), 0.11f, 4)},
                {"road", (new Color32(245, 245, 245, 255), 0.14f, 5)},
            };

        public static bool IsLayer(string layer) => layer != null && Layers.ContainsKey(layer);
        public static Color32 Color(string layer) => Layers[layer].color;
        public static float Offset(string layer) => Layers[layer].offset;
        public static int RenderOrder(string layer) => Layers[layer].order;
    }
}
