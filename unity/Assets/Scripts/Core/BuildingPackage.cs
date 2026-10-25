using System;
using System.IO;
using Newtonsoft.Json;
using UnityEngine;

namespace BusReplay.Core
{
    /// <summary>Manifest buildings.json z uv run --group geodata export-buildings (docs/unity/UNITY_BUILDINGS.md).</summary>
    public class BuildingManifest
    {
        public class OriginData { public double lat, lon; }
        public class MeshEntry
        {
            [JsonProperty("tile")] public int[] Tile;
            [JsonProperty("file")] public string File;
            [JsonProperty("buildings")] public int Buildings;
            [JsonProperty("vertices")] public int Vertices;
            [JsonProperty("wall_indices")] public int WallIndices;
            [JsonProperty("roof_indices")] public int RoofIndices;
            [JsonProperty("sha256")] public string Sha256;
        }
        public class CountsData
        {
            [JsonProperty("exported")] public int Exported;
            [JsonProperty("crossing_bbox_edge")] public int CrossingEdge;
            [JsonProperty("skipped_nodata")] public int SkippedNoData;
        }
        public class RenderingData
        {
            [JsonProperty("visibility_screen_height",Required=Required.Always)] public float VisibilityScreenHeight;
            [JsonProperty("shadow_screen_height",Required=Required.Always)] public float ShadowScreenHeight;
            [JsonProperty("hysteresis_ratio",Required=Required.Always)] public float HysteresisRatio;
            [JsonProperty("update_interval_s",Required=Required.Always)] public float UpdateInterval;

            public void Check()
            {
                if(!float.IsFinite(VisibilityScreenHeight)||!float.IsFinite(ShadowScreenHeight)||
                    !float.IsFinite(HysteresisRatio)||!float.IsFinite(UpdateInterval)||
                    !(VisibilityScreenHeight>0&&VisibilityScreenHeight<ShadowScreenHeight&&ShadowScreenHeight<=1&&
                      HysteresisRatio>0&&HysteresisRatio<1&&UpdateInterval>0&&UpdateInterval<=1))
                    throw new ReplayDataException("buildings.json: nieprawidlowe rendering");
            }
        }

        [JsonProperty("schema_version")] public int SchemaVersion;
        [JsonProperty("origin")] public OriginData Origin;
        [JsonProperty("terrain_manifest_sha256")] public string TerrainManifestSha256;
        [JsonProperty("surface_kind")] public string SurfaceKind="terrain";
        [JsonProperty("city_manifest_sha256")] public string CityManifestSha256;
        [JsonProperty("vertical_datum")] public string VerticalDatum;
        [JsonProperty("height_origin_m")] public float? HeightOrigin;
        [JsonProperty("attribution")] public string Attribution;
        [JsonProperty("license")] public string License;
        [JsonProperty("counts")] public CountsData Counts;
        [JsonProperty("meshes")] public MeshEntry[] Meshes;
        [JsonProperty("rendering")] public RenderingData Rendering;

        public static BuildingManifest Parse(string json)
        {
            BuildingManifest m;
            try { m = JsonConvert.DeserializeObject<BuildingManifest>(json); }
            catch (JsonException e) { throw new ReplayDataException("buildings.json: " + e.Message); }
            if (m == null || m.SchemaVersion != 1)
                throw new ReplayDataException("buildings.json: nieprawidlowy schema_version");
            if (m.Origin == null || Math.Abs(m.Origin.lat - 50.0617) > 1e-7 || Math.Abs(m.Origin.lon - 19.9373) > 1e-7)
                throw new ReplayDataException("buildings.json: origin niezgodny z ukladem replayu");
            if (m.Meshes == null || (m.SurfaceKind!="terrain" && m.SurfaceKind!="city") ||
                string.IsNullOrEmpty(m.SurfaceKind=="city"?m.CityManifestSha256:m.TerrainManifestSha256))
                throw new ReplayDataException("buildings.json: brak lub nieprawidlowe odniesienie terenu albo meshes");
            if(m.SurfaceKind=="city" && (m.VerticalDatum!="PL-EVRF2007-NH" ||
                !m.HeightOrigin.HasValue || !float.IsFinite(m.HeightOrigin.Value)))
                throw new ReplayDataException("buildings.json: niezgodne odniesienie wysokosci miasta");
            m.Rendering?.Check();
            foreach (var e in m.Meshes)
            {
                if (e == null || e.Vertices < 0 || e.WallIndices < 0 || e.RoofIndices < 0 ||
                    e.WallIndices % 3 != 0 || e.RoofIndices % 3 != 0 || e.Tile == null || e.Tile.Length != 2)
                    throw new ReplayDataException("buildings.json: nieprawidlowa siatka " + e?.File);
                if (string.IsNullOrEmpty(e.File) || e.File.Contains("/") || e.File.Contains("\\") ||
                    e.File.Contains(":") || e.File == "." || e.File == "..")
                    throw new ReplayDataException("buildings.json: pliki musza lezec w katalogu manifestu");
            }
            return m;
        }

        public void CheckSurface(string kind,string digest,float? heightOrigin=null)
        {
            if(SurfaceKind!=kind || (kind=="city"?CityManifestSha256:TerrainManifestSha256)!=digest)
                throw new ReplayDataException("Paczka budynkow zbudowana dla innego terenu; uruchom ponownie uv run --group geodata export-buildings");
            if(kind=="city" && (!heightOrigin.HasValue || Math.Abs(HeightOrigin.Value-heightOrigin.Value)>.0001f))
                throw new ReplayDataException("Budynki maja inne odniesienie wysokosci niz miasto");
        }
    }

    public readonly struct BuildingMesh
    {
        public readonly Vector3[] Vertices;
        public readonly int[] Walls, Roofs;
        public BuildingMesh(Vector3[] vertices, int[] walls, int[] roofs) { Vertices = vertices; Walls = walls; Roofs = roofs; }
    }

    /// <summary>Plik .bin: int32 V, int32 Iw, int32 Ir, float32[3V] (x, y, z), int32[Iw], int32[Ir]; little-endian.</summary>
    public static class BuildingMeshFile
    {
        public static BuildingMesh Parse(byte[] bytes, int vertices, int walls, int roofs)
        {
            long expected = 12L + 12L * vertices + 4L * (walls + roofs);
            if (bytes == null || bytes.Length != expected)
                throw new ReplayDataException($"Siatka budynkow: {bytes?.Length ?? 0} B, oczekiwano {expected} B");
            using (var reader = new BinaryReader(new MemoryStream(bytes)))
            {
                if (reader.ReadInt32() != vertices || reader.ReadInt32() != walls || reader.ReadInt32() != roofs)
                    throw new ReplayDataException("Siatka budynkow: naglowek niezgodny z manifestem");
                var xyz = new Vector3[vertices];
                for (int i = 0; i < vertices; i++)
                {
                    xyz[i] = new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
                    if (!float.IsFinite(xyz[i].x) || !float.IsFinite(xyz[i].y) || !float.IsFinite(xyz[i].z))
                        throw new ReplayDataException("Siatka budynkow: nieskonczona wspolrzedna");
                }
                return new BuildingMesh(xyz, ReadIndices(reader, walls, vertices), ReadIndices(reader, roofs, vertices));
            }
        }

        static int[] ReadIndices(BinaryReader reader, int count, int vertices)
        {
            var idx = new int[count];
            for (int i = 0; i < count; i++)
            {
                idx[i] = reader.ReadInt32();
                if (idx[i] < 0 || idx[i] >= vertices)
                    throw new ReplayDataException("Siatka budynkow: indeks poza zakresem wierzcholkow");
            }
            return idx;
        }
    }

    /// <summary>Proste, matowe kolory bryl: jasne sciany i ciemniejsze dachy, czytelne z gory na ortofotomapie i mapie.</summary>
    public static class BuildingStyle
    {
        public static readonly Color32 Wall = new Color32(226, 221, 210, 255);
        public static readonly Color32 Roof = new Color32(158, 150, 142, 255);
    }
}
