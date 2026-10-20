using System;
using System.IO;
using Newtonsoft.Json;
using UnityEngine;

namespace BusReplay.Core
{
    public class TerrainManifest
    {
        public class OriginData { public double lat, lon; }
        [JsonProperty("schema_version")] public int SchemaVersion;
        [JsonProperty("origin")] public OriginData Origin;
        [JsonProperty("vertical_datum")] public string VerticalDatum;
        [JsonProperty("height_origin_m")] public float HeightOrigin;
        [JsonProperty("x_min")] public float XMin;
        [JsonProperty("z_min")] public float ZMin;
        [JsonProperty("x_max")] public float XMax;
        [JsonProperty("z_max")] public float ZMax;
        [JsonProperty("grid_size")] public int GridSize;
        [JsonProperty("heights_file")] public string HeightsFile;
        [JsonProperty("valid_file")] public string ValidFile;
        [JsonProperty("texture_file")] public string TextureFile;
        [JsonProperty("files_sha256")] public System.Collections.Generic.Dictionary<string,string> Hashes;

        public static TerrainManifest Parse(string json)
        {
            TerrainManifest m;
            try { m = JsonConvert.DeserializeObject<TerrainManifest>(json); }
            catch (JsonException e) { throw new ReplayDataException("terrain.json: " + e.Message); }
            if (m == null || m.SchemaVersion != 1 || m.GridSize < 3 || m.GridSize > 2049)
                throw new ReplayDataException("terrain.json: nieprawidlowy schema_version lub grid_size (3..2049)");
            if (m.Origin == null || !double.IsFinite(m.Origin.lat) || !double.IsFinite(m.Origin.lon) ||
                Math.Abs(m.Origin.lat - 50.0617) > 1e-7 || Math.Abs(m.Origin.lon - 19.9373) > 1e-7)
                throw new ReplayDataException("terrain.json: origin niezgodny z ukladem replayu");
            if (!float.IsFinite(m.XMin) || !float.IsFinite(m.XMax) || !float.IsFinite(m.ZMin) ||
                !float.IsFinite(m.ZMax) || !float.IsFinite(m.HeightOrigin) ||
                m.XMax <= m.XMin || m.ZMax <= m.ZMin || m.VerticalDatum != "PL-EVRF2007-NH")
                throw new ReplayDataException("terrain.json: nieprawidlowe granice lub odniesienie wysokosci");
            foreach (var name in new[] {m.HeightsFile, m.ValidFile, m.TextureFile})
                if (string.IsNullOrEmpty(name) || name.Contains("/") || name.Contains("\\") ||
                    name.Contains(":") || name == "." || name == "..")
                    throw new ReplayDataException("terrain.json: pliki musza lezec w katalogu manifestu");
            return m;
        }
    }

    /// <summary>South-first grid. Sampling uses exactly the SW–NE triangles rendered by TerrainView.</summary>
    public class TerrainSurface
    {
        public TerrainManifest Manifest { get; private set; }
        public Rect Bounds => Rect.MinMaxRect(Manifest.XMin, Manifest.ZMin, Manifest.XMax, Manifest.ZMax);
        public int Size => Manifest.GridSize;
        float[] heights;
        byte[] valid;

        public static TerrainSurface Parse(string json, byte[] heights, byte[] valid)
        {
            var m = TerrainManifest.Parse(json);
            int count = m.GridSize * m.GridSize;
            if (heights == null || heights.Length != count * 4 || valid == null || valid.Length != count)
                throw new ReplayDataException("terrain.json: niezgodny rozmiar wysokosci lub maski");
            var s = new TerrainSurface {Manifest=m, heights=new float[count], valid=(byte[])valid.Clone()};
            using (var reader = new BinaryReader(new MemoryStream(heights)))
                for (int i = 0; i < count; i++)
                {
                    float h = reader.ReadSingle();
                    if (valid[i] > 1 || !float.IsFinite(h))
                        throw new ReplayDataException("terrain.json: nieprawidlowe wysokosci lub maska");
                    s.heights[i] = h - m.HeightOrigin;
                }
            return s;
        }

        public bool Contains(float x, float z) => float.IsFinite(x) && float.IsFinite(z) &&
            x >= Manifest.XMin && x <= Manifest.XMax && z >= Manifest.ZMin && z <= Manifest.ZMax;

        public Vector3 Vertex(int row, int col) => new Vector3(
            Mathf.Lerp(Manifest.XMin, Manifest.XMax, (float)col / (Size-1)),
            heights[row * Size + col],
            Mathf.Lerp(Manifest.ZMin, Manifest.ZMax, (float)row / (Size-1)));

        public bool CellValid(int row, int col)
        {
            int i = row * Size + col;
            return valid[i] == 1 && valid[i+1] == 1 && valid[i+Size] == 1 && valid[i+Size+1] == 1;
        }

        public bool TryHeight(float x, float z, out float y)
        {
            y = 0;
            if (!Contains(x,z)) return false;
            float gx = (x - Manifest.XMin) / (Manifest.XMax - Manifest.XMin) * (Size-1);
            float gz = (z - Manifest.ZMin) / (Manifest.ZMax - Manifest.ZMin) * (Size-1);
            int col = Mathf.Min(Mathf.FloorToInt(gx), Size-2);
            int row = Mathf.Min(Mathf.FloorToInt(gz), Size-2);
            if (!CellValid(row,col)) return false;
            float fx = gx-col, fz = gz-row;
            int i = row * Size + col;
            float sw = heights[i], se = heights[i+1], nw = heights[i+Size], ne = heights[i+Size+1];
            y = fx >= fz ? sw + fx*(se-sw) + fz*(ne-se) : sw + fz*(nw-sw) + fx*(ne-nw);
            return true;
        }

        /// <summary>Outside the measured patch replay stays on the original flat overview.</summary>
        public static bool TryGround(TerrainSurface surface, float x, float z, out float y)
        {
            y = 0;
            return surface == null || !surface.Contains(x,z) || surface.TryHeight(x,z,out y);
        }
    }
}
