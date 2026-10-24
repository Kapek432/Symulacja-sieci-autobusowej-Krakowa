using System;
using System.IO;
using System.Security.Cryptography;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;
using Object = UnityEngine.Object;

namespace BusReplay.Tests
{
    public class BuildingsTests
    {
        const string Manifest = "{\"schema_version\":1,\"origin\":{\"lat\":50.0617,\"lon\":19.9373}," +
            "\"terrain_manifest_sha256\":\"terrain\",\"attribution\":\"Budynki 3D LoD1: GUGiK, geoportal.gov.pl\"," +
            "\"license\":\"CC BY 4.0\",\"counts\":{\"exported\":1,\"crossing_bbox_edge\":2,\"skipped_nodata\":0}," +
            "\"meshes\":[{\"tile\":[0,0],\"file\":\"buildings_g_0_0.bin\",\"buildings\":1," +
            "\"vertices\":9,\"wall_indices\":6,\"roof_indices\":3,\"sha256\":\"SHA\"}]}";

        // Fragment bryly z export-buildings: jedna sciana (normalna na poludnie) i trojkat dachu.
        static readonly Vector3[] Vertices =
        {
            new Vector3(0,-1,0), new Vector3(0,12,0), new Vector3(10,12,0),
            new Vector3(0,-1,0), new Vector3(10,12,0), new Vector3(10,-1,0),
            new Vector3(0,12,0), new Vector3(0,12,10), new Vector3(10,12,0),
        };

        static byte[] Mesh(Vector3[] vertices, int walls, int roofs)
        {
            using (var stream = new MemoryStream())
            {
                using (var w = new BinaryWriter(stream))
                {
                    w.Write(vertices.Length); w.Write(walls); w.Write(roofs);
                    foreach (var v in vertices) { w.Write(v.x); w.Write(v.y); w.Write(v.z); }
                    for (int i = 0; i < walls + roofs; i++) w.Write(i);
                }
                return stream.ToArray();
            }
        }

        static string Sha(byte[] bytes)
        {
            using (var sha = SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
        }

        static string Package(byte[] bin, string sha = null)
        {
            string dir = Path.Combine(Path.GetTempPath(), "buildings_tests_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(dir);
            File.WriteAllBytes(Path.Combine(dir, "buildings_g_0_0.bin"), bin);
            File.WriteAllText(Path.Combine(dir, "buildings.json"), Manifest.Replace("SHA", sha ?? Sha(bin)));
            return Path.Combine(dir, "buildings.json");
        }

        static Material Template() => new Material(Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard"));

        const string Rendering = "\"rendering\":{\"visibility_screen_height\":0.025,\"shadow_screen_height\":0.18,\"hysteresis_ratio\":0.8,\"update_interval_s\":0.1},";

        static void UpdateCamera(BuildingsView view, Camera camera)
        {
            view.ApplyCamera(camera);
        }

        static void AtScreenHeight(Camera camera, MeshRenderer renderer, float height)
        {
            var bounds=renderer.bounds;
            camera.orthographic=false;camera.fieldOfView=60;
            camera.transform.position=bounds.center-Vector3.forward*(bounds.extents.magnitude/(height*Mathf.Tan(30*Mathf.Deg2Rad)));
        }

        void WithPolicy(Action<BuildingsView,MeshRenderer,Camera> check,bool policy=true)
        {
            string path=Package(Mesh(Vertices,6,3));var template=Template();BuildingsView view=null;
            var camera=new GameObject("Buildings test camera").AddComponent<Camera>();
            try
            {
                if(policy)File.WriteAllText(path,File.ReadAllText(path).Replace("\"meshes\":",Rendering+"\"meshes\":"));
                view=BuildingsView.Load(path,"terrain",template);
                check(view,view.GetComponentInChildren<MeshRenderer>(),camera);
            }
            finally
            {
                if(view!=null)Object.DestroyImmediate(view.gameObject);
                Object.DestroyImmediate(camera.gameObject);Object.DestroyImmediate(template);
                Directory.Delete(Path.GetDirectoryName(path),true);
            }
        }

        [Test] public void Camera_distance_culls_tiles_and_near_view_restores_geometry()
        {
            WithPolicy((view,renderer,camera)=>
            {
                var mesh=renderer.GetComponent<MeshFilter>().sharedMesh;var vertices=mesh.vertices;
                AtScreenHeight(camera,renderer,.2f);UpdateCamera(view,camera);
                Assert.IsTrue(renderer.enabled);Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.On,renderer.shadowCastingMode);
                AtScreenHeight(camera,renderer,.01f);UpdateCamera(view,camera);
                Assert.IsFalse(renderer.enabled);Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.Off,renderer.shadowCastingMode);
                view.SetDistanceOptimization(false);Assert.IsTrue(renderer.enabled);Assert.AreEqual(1,view.EnabledTileCount);
                view.SetDistanceOptimization(true);Assert.IsFalse(renderer.enabled);Assert.AreEqual(0,view.EnabledTileCount);
                AtScreenHeight(camera,renderer,.2f);UpdateCamera(view,camera);
                Assert.IsTrue(renderer.enabled);Assert.AreSame(mesh,renderer.GetComponent<MeshFilter>().sharedMesh);
                CollectionAssert.AreEqual(vertices,mesh.vertices);
            });
        }

        [Test] public void Visibility_and_shadows_have_independent_hysteresis()
        {
            WithPolicy((view,r,c)=>
            {
                foreach(float height in new[]{.03f,.023f}){AtScreenHeight(c,r,height);UpdateCamera(view,c);Assert.IsTrue(r.enabled);}
                foreach(float height in new[]{.019f,.023f}){AtScreenHeight(c,r,height);UpdateCamera(view,c);Assert.IsFalse(r.enabled);}
                AtScreenHeight(c,r,.026f);UpdateCamera(view,c);Assert.IsTrue(r.enabled);
                foreach(float height in new[]{.19f,.16f}){AtScreenHeight(c,r,height);UpdateCamera(view,c);Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.On,r.shadowCastingMode);}
                foreach(float height in new[]{.14f,.16f}){AtScreenHeight(c,r,height);UpdateCamera(view,c);Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.Off,r.shadowCastingMode);Assert.IsTrue(r.enabled);}
            });
        }

        [Test] public void Hidden_layer_stays_hidden_during_camera_updates_and_show_respects_distance()
        {
            WithPolicy((view,r,c)=>
            {
                view.Visible=false;AtScreenHeight(c,r,.2f);UpdateCamera(view,c);Assert.IsFalse(r.enabled);
                view.Visible=true;Assert.IsTrue(r.enabled);
                AtScreenHeight(c,r,.01f);UpdateCamera(view,c);view.Visible=false;view.Visible=true;Assert.IsFalse(r.enabled);
                AtScreenHeight(c,r,.2f);UpdateCamera(view,c);Assert.IsTrue(r.enabled);
            });
        }

        [Test] public void Orthographic_zoom_and_missing_camera_have_safe_visibility()
        {
            WithPolicy((view,r,c)=>
            {
                c.orthographic=true;c.orthographicSize=r.bounds.extents.magnitude/.03f;UpdateCamera(view,c);Assert.IsTrue(r.enabled);
                c.orthographicSize=r.bounds.extents.magnitude/.01f;UpdateCamera(view,c);Assert.IsFalse(r.enabled);
                UpdateCamera(view,null);Assert.IsTrue(r.enabled);Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.On,r.shadowCastingMode);
            });
        }

        [Test] public void Old_package_keeps_full_visibility_without_rendering_policy()
        {
            WithPolicy((view,r,c)=>
            {
                AtScreenHeight(c,r,.001f);UpdateCamera(view,c);Assert.IsTrue(r.enabled);
                Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.On,r.shadowCastingMode);
            },false);
        }

        [Test] public void Bad_or_incomplete_rendering_policy_is_rejected()
        {
            foreach(string invalid in new[]{Rendering.Replace("0.025","0"),Rendering.Replace("0.18","0.01"),Rendering.Replace("0.8","1"),Rendering.Replace(",\"update_interval_s\":0.1","")})
                Assert.Throws<ReplayDataException>(()=>BuildingManifest.Parse(Manifest.Replace("\"meshes\":",invalid+"\"meshes\":")));
        }

        [Test]
        public void City_manifest_uses_its_own_surface_identity()
        {
            var json=Manifest.Replace("\"terrain_manifest_sha256\":\"terrain\"",
                "\"surface_kind\":\"city\",\"city_manifest_sha256\":\"city\",\"vertical_datum\":\"PL-EVRF2007-NH\",\"height_origin_m\":200");
            Assert.DoesNotThrow(()=>BuildingManifest.Parse(json));
            var m=BuildingManifest.Parse(json);
            Assert.DoesNotThrow(()=>m.CheckSurface("city","city",200));
            Assert.Throws<ReplayDataException>(()=>m.CheckSurface("terrain","city",200));
            Assert.Throws<ReplayDataException>(()=>m.CheckSurface("city","other",200));
            Assert.Throws<ReplayDataException>(()=>m.CheckSurface("city","city",201));
            Assert.Throws<ReplayDataException>(()=>BuildingManifest.Parse(json.Replace("PL-EVRF2007-NH","other")));
            Assert.Throws<ReplayDataException>(()=>BuildingManifest.Parse(json.Replace("\"height_origin_m\":200","\"height_origin_m\":null")));
        }

        [Test]
        public void ParsesManifestFromPython()
        {
            var m = BuildingManifest.Parse(Manifest);
            Assert.AreEqual(1, m.Meshes.Length);
            Assert.AreEqual(6, m.Meshes[0].WallIndices);
            Assert.AreEqual(2, m.Counts.CrossingEdge);
            Assert.AreEqual("CC BY 4.0", m.License);
        }

        [Test]
        public void RejectsForeignOriginPathsAndBrokenCounts()
        {
            Assert.Throws<ReplayDataException>(() => BuildingManifest.Parse(Manifest.Replace("50.0617", "50.1")));
            Assert.Throws<ReplayDataException>(() => BuildingManifest.Parse(Manifest.Replace("\"file\":\"b", "\"file\":\"../b")));
            Assert.Throws<ReplayDataException>(() => BuildingManifest.Parse(Manifest.Replace("\"roof_indices\":3", "\"roof_indices\":4")));
        }

        [Test]
        public void MeshFileRoundTripAndSizeCheck()
        {
            var bin = Mesh(Vertices, 6, 3);
            var mesh = BuildingMeshFile.Parse(bin, 9, 6, 3);
            Assert.AreEqual(Vertices[4], mesh.Vertices[4]);
            Assert.AreEqual(new[] {6,7,8}, mesh.Roofs);
            Assert.Throws<ReplayDataException>(() => BuildingMeshFile.Parse(bin, 9, 3, 6));
            Assert.Throws<ReplayDataException>(() => BuildingMeshFile.Parse(bin, 8, 6, 3));
        }

        [Test]
        public void RejectsIndexOutsideVertices()
        {
            var bin = Mesh(Vertices, 6, 3);
            BitConverter.GetBytes(9).CopyTo(bin, bin.Length - 4);
            Assert.Throws<ReplayDataException>(() => BuildingMeshFile.Parse(bin, 9, 6, 3));
        }

        [Test]
        public void WallsFaceOutwardAndRoofUp()
        {
            var mesh = BuildingsView.BuildMesh(new BuildingMesh(Vertices, new[] {0,1,2,3,4,5}, new[] {6,7,8}));
            try
            {
                Assert.AreEqual(2, mesh.subMeshCount);
                Assert.AreEqual(Vector3.back, mesh.normals[0]);
                Assert.AreEqual(Vector3.up, mesh.normals[6]);
                Assert.AreEqual(12f, mesh.bounds.max.y, 1e-5f);
            }
            finally { Object.DestroyImmediate(mesh); }
        }

        [Test]
        public void LoadsPackageAndTogglesVisibility()
        {
            string path = Package(Mesh(Vertices, 6, 3));
            var template = Template();
            BuildingsView view = null;
            try
            {
                view = BuildingsView.Load(path, "terrain", template);
                Assert.AreEqual(1, view.BuildingCount);
                var renderer = view.GetComponentInChildren<MeshRenderer>();
                Assert.AreEqual(2, renderer.sharedMaterials.Length);
                Assert.AreNotSame(template, renderer.sharedMaterials[0]);
                view.Visible = false;
                Assert.IsFalse(renderer.enabled);
                Assert.IsFalse(view.transform.Find("BuildingsAttribution").gameObject.activeSelf);
                view.Visible = true;
                Assert.IsTrue(renderer.enabled);
            }
            finally
            {
                if (view != null) Object.DestroyImmediate(view.gameObject);
                Object.DestroyImmediate(template);
                Directory.Delete(Path.GetDirectoryName(path), true);
            }
        }

        [Test]
        public void ReportsWrongTerrainShaAndMissingPackage()
        {
            string path = Package(Mesh(Vertices, 6, 3), "0000");
            try
            {
                var other = Assert.Throws<ReplayDataException>(() => BuildingsView.Load(path, "inny", null));
                StringAssert.Contains("innego terenu", other.Message);
                var sha = Assert.Throws<ReplayDataException>(() => BuildingsView.Load(path, "terrain", null));
                StringAssert.Contains("SHA-256", sha.Message);
                var missing = Assert.Throws<ReplayDataException>(() =>
                    BuildingsView.Load(Path.Combine(Path.GetDirectoryName(path), "brak.json"), "terrain", null));
                StringAssert.Contains("export-buildings", missing.Message);
            }
            finally { Directory.Delete(Path.GetDirectoryName(path), true); }
        }
    }
}
