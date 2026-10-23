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
    /// <summary>Bryly LoD1 na terenie, po jednej siatce na kafelek (sciany i dachy jako dwie podsiatki).</summary>
    public class BuildingsView : MonoBehaviour
    {
        public const string ExportCmd = "uv run --group geodata export-buildings";
        readonly List<Mesh> meshes = new List<Mesh>();
        readonly List<Material> materials = new List<Material>();
        GameObject attribution;
        bool visible = true;

        public int BuildingCount { get; private set; }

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

        public static BuildingsView Load(string manifestPath, string terrainManifestSha, Material template)
        {
            if (!File.Exists(manifestPath))
                throw new ReplayDataException("Brak budynkow LoD1: " + manifestPath +
                    "\nWygeneruj: " + ExportCmd + " (docs/UNITY_BUILDINGS.md)");
            var m = BuildingManifest.Parse(File.ReadAllText(manifestPath));
            if (m.TerrainManifestSha256 != terrainManifestSha)
                throw new ReplayDataException("Paczka budynkow zbudowana dla innego terenu; uruchom ponownie " + ExportCmd);
            string dir = Path.GetDirectoryName(manifestPath);
            // Najpierw walidacja wszystkich plikow, potem obiekty sceny: zla paczka nie zostawia polowy miasta.
            var data = new List<(BuildingManifest.MeshEntry entry, BuildingMesh mesh)>();
            foreach (var e in m.Meshes)
                data.Add((e, BuildingMeshFile.Parse(ReadFile(dir, e), e.Vertices, e.WallIndices, e.RoofIndices)));

            var go = new GameObject("Buildings");
            var view = go.AddComponent<BuildingsView>();
            try
            {
                var shared = new[] { MakeMaterial(template, "Budynki sciany", BuildingStyle.Wall),
                                     MakeMaterial(template, "Budynki dachy", BuildingStyle.Roof) };
                view.materials.AddRange(shared);
                foreach (var (e, mesh) in data)
                {
                    var built = BuildMesh(mesh);
                    built.name = Path.GetFileNameWithoutExtension(e.File);
                    view.meshes.Add(built);
                    var child = new GameObject($"buildings_{e.Tile[0]}_{e.Tile[1]}");
                    child.transform.SetParent(go.transform, false);
                    child.AddComponent<MeshFilter>().sharedMesh = built;
                    var renderer = child.AddComponent<MeshRenderer>();
                    renderer.sharedMaterials = shared;
                    renderer.shadowCastingMode = ShadowCastingMode.On;
                    view.BuildingCount += e.Buildings;
                }
                view.attribution = MakeAttribution(go.transform, m.Attribution + " (" + m.License + ")");
                return view;
            }
            catch { Destroy(go); throw; }
        }

        static Material MakeMaterial(Material template, string name, Color color)
        {
            var material = new Material(template) { name = name, color = color };
            if (material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness", .1f);
            return material;
        }

        static byte[] ReadFile(string dir, BuildingManifest.MeshEntry e)
        {
            string path = Path.Combine(dir, e.File);
            if (!File.Exists(path)) throw new ReplayDataException("Brak pliku budynkow: " + path + "\nWygeneruj: " + ExportCmd);
            byte[] bytes = File.ReadAllBytes(path);
            using (var sha = SHA256.Create())
            {
                string actual = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
                if (actual != e.Sha256) throw new ReplayDataException("Niezgodne SHA-256 pliku budynkow: " + e.File);
            }
            return bytes;
        }

        /// <summary>Wierzcholki sa juz w ukladzie terenu (Y = H - height_origin); osobne wierzcholki scian daja plaskie cieniowanie.</summary>
        public static Mesh BuildMesh(BuildingMesh data)
        {
            var mesh = new Mesh { indexFormat = IndexFormat.UInt32, vertices = data.Vertices, subMeshCount = 2 };
            mesh.SetTriangles(data.Walls, 0);
            mesh.SetTriangles(data.Roofs, 1);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        static GameObject MakeAttribution(Transform parent, string text)
        {
            var canvas = HudView.CreateCanvas(parent, "BuildingsAttribution", 11);
            var label = HudView.MakeText(canvas.transform, "Text", 18, TextAlignmentOptions.BottomRight);
            label.text = text;
            var rt = label.rectTransform;
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(1, 0);
            // Nad atrybucja OSM (OsmView), zeby obie byly czytelne naraz.
            rt.anchoredPosition = new Vector2(-16, 36);
            rt.sizeDelta = new Vector2(520, 30);
            return canvas.gameObject;
        }

        void OnDestroy()
        {
            foreach (var mesh in meshes) if (mesh != null) Destroy(mesh);
            foreach (var material in materials) if (material != null) Destroy(material);
        }
    }
}
