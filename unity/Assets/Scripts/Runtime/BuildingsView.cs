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
        sealed class Tile
        {
            public MeshRenderer Renderer;
            public bool InRange,Shadow,Known;
        }
        readonly List<Tile> tiles=new List<Tile>();
        BuildingManifest.RenderingData rendering;
        Camera lastCamera;
        Vector3 lastPosition;
        float lastFov,lastOrthoSize,nextUpdate;
        bool lastOrthographic,cameraKnown;
        GameObject attribution;
        bool visible = true;

        public int BuildingCount { get; private set; }
        public int TileCount=>tiles.Count;
        public int EnabledTileCount {get;private set;}
        public int ShadowTileCount {get;private set;}
        public bool DistanceOptimization {get;private set;}

        public bool Visible
        {
            get => visible;
            set
            {
                visible = value;
                ApplyCamera(lastCamera!=null?lastCamera:Camera.main);
                if (attribution != null) attribution.SetActive(value);
            }
        }

        public static BuildingsView Load(string manifestPath, string terrainManifestSha, Material template,
            string surfaceKind="terrain",float? heightOrigin=null)
        {
            if (!File.Exists(manifestPath))
                throw new ReplayDataException("Brak budynkow LoD1: " + manifestPath +
                    "\nWygeneruj: " + ExportCmd + " (docs/unity/UNITY_BUILDINGS.md)");
            var m = BuildingManifest.Parse(File.ReadAllText(manifestPath));
            m.CheckSurface(surfaceKind,terrainManifestSha,heightOrigin);
            string dir = Path.GetDirectoryName(manifestPath);
            // Najpierw walidacja wszystkich plikow, potem obiekty sceny: zla paczka nie zostawia polowy miasta.
            var data = new List<(BuildingManifest.MeshEntry entry, BuildingMesh mesh)>();
            foreach (var e in m.Meshes)
                data.Add((e, BuildingMeshFile.Parse(ReadFile(dir, e), e.Vertices, e.WallIndices, e.RoofIndices)));

            var go = new GameObject("Buildings");
            var view = go.AddComponent<BuildingsView>();
            view.rendering=m.Rendering;
            view.DistanceOptimization=m.Rendering!=null;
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
                    view.tiles.Add(new Tile{Renderer=renderer});
                    view.BuildingCount += e.Buildings;
                }
                view.attribution = MakeAttribution(go.transform, m.Attribution + " (" + m.License + ")");
                view.ApplyCamera(Camera.main);
                return view;
            }
            catch { Destroy(go); throw; }
        }

        /// <summary>Diagnostic switch: keep geometry resident and compare full rendering with the package policy.</summary>
        public void SetDistanceOptimization(bool enabled)
        {
            DistanceOptimization=enabled&&rendering!=null;
            foreach(var tile in tiles)tile.Known=false;
            ApplyCamera(lastCamera!=null?lastCamera:Camera.main);
        }

        /// <summary>Apply visibility immediately, including while the replay clock is paused.</summary>
        public void ApplyCamera(Camera camera)
        {
            lastCamera=camera;cameraKnown=true;
            if(camera!=null)
            {
                lastPosition=camera.transform.position;lastFov=camera.fieldOfView;
                lastOrthographic=camera.orthographic;lastOrthoSize=camera.orthographicSize;
            }
            bool usePolicy=DistanceOptimization&&camera!=null;
            float tangent=usePolicy?Mathf.Tan(lastFov*Mathf.Deg2Rad*.5f):1;
            EnabledTileCount=ShadowTileCount=0;
            foreach(var tile in tiles)
            {
                if(tile.Renderer==null)continue;
                if(usePolicy)
                {
                    var bounds=tile.Renderer.bounds;
                    float radius=bounds.extents.magnitude;
                    float denominator=lastOrthographic?lastOrthoSize:Vector3.Distance(lastPosition,bounds.center)*tangent;
                    float height=denominator>0?radius/denominator:float.PositiveInfinity;
                    float visibility=rendering.VisibilityScreenHeight*(tile.Known&&tile.InRange?rendering.HysteresisRatio:1);
                    float shadow=rendering.ShadowScreenHeight*(tile.Known&&tile.Shadow?rendering.HysteresisRatio:1);
                    tile.InRange=height>=visibility;tile.Shadow=height>=shadow;tile.Known=true;
                }
                bool enabled=visible&&(!usePolicy||tile.InRange);
                bool shadows=enabled&&(!usePolicy||tile.Shadow);
                if(tile.Renderer.enabled!=enabled)tile.Renderer.enabled=enabled;
                var mode=shadows?ShadowCastingMode.On:ShadowCastingMode.Off;
                if(tile.Renderer.shadowCastingMode!=mode)tile.Renderer.shadowCastingMode=mode;
                if(enabled)EnabledTileCount++;if(shadows)ShadowTileCount++;
            }
            transform.hasChanged=false;
        }

        void LateUpdate()
        {
            if(!DistanceOptimization||Time.unscaledTime<nextUpdate)return;
            var camera=Camera.main;
            bool changed=!cameraKnown||camera!=lastCamera||transform.hasChanged;
            if(camera!=null)
                changed|=camera.transform.position!=lastPosition||camera.fieldOfView!=lastFov||
                    camera.orthographic!=lastOrthographic||camera.orthographicSize!=lastOrthoSize;
            if(!changed)return;
            ApplyCamera(camera);nextUpdate=Time.unscaledTime+rendering.UpdateInterval;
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
