using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using BusReplay.Core;
using TMPro;
using UnityEngine;
using UnityEngine.Rendering;

namespace BusReplay
{
    /// <summary>Warstwy OSM w stylu mapy, osadzone na terenie; wlasciciel siatek, materialow i atrybucji.</summary>
    public class OsmView : MonoBehaviour
    {
        public const string ExportCmd = "uv run --group geodata export-osm";
        readonly List<Mesh> meshes = new List<Mesh>();
        readonly List<Material> materials = new List<Material>();
        GameObject attribution;
        bool visible = true;

        public bool Visible
        {
            get => visible;
            set
            {
                visible = value;
                foreach (var r in GetComponentsInChildren<MeshRenderer>(true)) r.enabled = value;
                if (attribution != null) attribution.SetActive(value);
            }
        }

        public static OsmView Load(string manifestPath, TerrainSurface surface, string terrainManifestSha, Material template)
        {
            if (!File.Exists(manifestPath))
                throw new ReplayDataException("Brak warstw OSM: " + manifestPath +
                    "\nWygeneruj: " + ExportCmd + " (docs/unity/UNITY_OSM.md)");
            var m = OsmManifest.Parse(File.ReadAllText(manifestPath));
            if (m.TerrainManifestSha256 != terrainManifestSha)
                throw new ReplayDataException("Paczka OSM zbudowana dla innego terenu; uruchom ponownie " + ExportCmd);
            string dir = Path.GetDirectoryName(manifestPath);
            // Najpierw walidacja wszystkich plikow, potem obiekty sceny: zla paczka nie zostawia polowy warstw.
            var data = new List<(OsmManifest.MeshEntry entry, OsmMesh mesh)>();
            foreach (var e in m.Meshes)
                data.Add((e, OsmMeshFile.Parse(ReadFile(dir, e), e.Vertices, e.Indices)));

            var go = new GameObject("OsmLayers");
            var view = go.AddComponent<OsmView>();
            try
            {
                var byLayer = new Dictionary<string, Material>();
                foreach (var (e, mesh) in data)
                {
                    if (!byLayer.TryGetValue(e.Layer, out var material))
                    {
                        material = new Material(template)
                        {
                            name = "OSM " + e.Layer,
                            color = OsmStyle.Color(e.Layer),
                            renderQueue = (int)RenderQueue.Geometry + OsmStyle.RenderOrder(e.Layer),
                        };
                        byLayer.Add(e.Layer, material);
                        view.materials.Add(material);
                    }
                    var built = BuildMesh(mesh, surface, OsmStyle.Offset(e.Layer));
                    built.name = Path.GetFileNameWithoutExtension(e.File);
                    view.meshes.Add(built);
                    var child = new GameObject($"{e.Layer}_{e.Tile[0]}_{e.Tile[1]}");
                    child.transform.SetParent(go.transform, false);
                    child.AddComponent<MeshFilter>().sharedMesh = built;
                    var renderer = child.AddComponent<MeshRenderer>();
                    renderer.sharedMaterial = material;
                    renderer.shadowCastingMode = ShadowCastingMode.Off;
                    renderer.receiveShadows = false;
                }
                view.attribution = MakeAttribution(go.transform, m.Attribution);
                return view;
            }
            catch { Destroy(go); throw; }
        }

        static byte[] ReadFile(string dir, OsmManifest.MeshEntry e)
        {
            string path = Path.Combine(dir, e.File);
            if (!File.Exists(path)) throw new ReplayDataException("Brak pliku OSM: " + path + "\nWygeneruj: " + ExportCmd);
            byte[] bytes = File.ReadAllBytes(path);
            using (var sha = SHA256.Create())
            {
                string actual = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
                if (actual != e.Sha256) throw new ReplayDataException("Niezgodne SHA-256 pliku OSM: " + e.File);
            }
            return bytes;
        }

        /// <summary>Y = teren + offset; trojkaty z wierzcholkiem bez danych NMT sa pomijane.</summary>
        public static Mesh BuildMesh(OsmMesh data, TerrainSurface surface, float offset)
        {
            return PrepareMesh(data,surface,offset).Upload();
        }

        public static CityMeshData PrepareMesh(OsmMesh data,TerrainSurface surface,float offset)
        {
            var bounds = surface.Bounds;
            var vertices = new Vector3[data.XZ.Length];
            var nearEdge = new bool[vertices.Length];
            for (int i = 0; i < vertices.Length; i++)
            {
                // Eksport zaokragla do 1 mm: punkt na brzegu wycinka moze wyjsc odrobine poza.
                float x = Mathf.Clamp(data.XZ[i].x, bounds.xMin, bounds.xMax);
                float z = Mathf.Clamp(data.XZ[i].y, bounds.yMin, bounds.yMax);
                nearEdge[i] = Mathf.Abs(x - data.XZ[i].x) < .01f && Mathf.Abs(z - data.XZ[i].y) < .01f;
                vertices[i] = new Vector3(x, 0, z);
            }
            var indices = new List<int>(data.Indices.Length);
            for (int i = 0; i + 2 < data.Indices.Length; i += 3)
            {
                int a = data.Indices[i], b = data.Indices[i + 1], c = data.Indices[i + 2];
                if (!nearEdge[a] || !nearEdge[b] || !nearEdge[c]) continue;
                // The exporter splits triangles along terrain cells. Select the owning
                // cell by the centroid; a shared vertex must not sample a NoData neighbour.
                var centre = (vertices[a] + vertices[b] + vertices[c]) / 3f;
                int col = Mathf.Clamp(Mathf.FloorToInt((centre.x - bounds.xMin) / bounds.width * (surface.Size-1)), 0, surface.Size-2);
                int row = Mathf.Clamp(Mathf.FloorToInt((centre.z - bounds.yMin) / bounds.height * (surface.Size-1)), 0, surface.Size-2);
                if (!surface.CellValid(row, col)) continue;
                bool Sample(int index, out float height) =>
                    surface.TryHeight(vertices[index].x, vertices[index].z, out height) ||
                    surface.TryHeightInCell(vertices[index].x, vertices[index].z, row, col, out height);
                if (!Sample(a, out float ya) || !Sample(b, out float yb) || !Sample(c, out float yc)) continue;
                vertices[a].y = ya + offset;
                vertices[b].y = yb + offset;
                vertices[c].y = yc + offset;
                indices.Add(a); indices.Add(b); indices.Add(c);
            }
            return new CityMeshData {Vertices=vertices,Indices=indices.ToArray()};
        }

        static GameObject MakeAttribution(Transform parent, string text)
        {
            var canvas = HudView.CreateCanvas(parent, "OsmAttribution", 11);
            var label = HudView.MakeText(canvas.transform, "Text", 18, TextAlignmentOptions.BottomRight);
            label.text = text;
            var rt = label.rectTransform;
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(1, 0);
            rt.anchoredPosition = new Vector2(-16, 10);
            rt.sizeDelta = new Vector2(420, 30);
            return canvas.gameObject;
        }

        void OnDestroy()
        {
            foreach (var mesh in meshes) if (mesh != null) Destroy(mesh);
            foreach (var material in materials) if (material != null) Destroy(material);
        }
    }
}
