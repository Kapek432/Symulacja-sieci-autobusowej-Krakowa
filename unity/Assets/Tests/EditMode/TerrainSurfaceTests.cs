using System;
using System.IO;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class TerrainSurfaceTests
    {
        const string Manifest = "{\"schema_version\":1,\"origin\":{\"lat\":50.0617,\"lon\":19.9373}," +
            "\"vertical_datum\":\"PL-EVRF2007-NH\",\"height_origin_m\":200," +
            "\"x_min\":10,\"z_min\":20,\"x_max\":30,\"z_max\":40,\"grid_size\":3," +
            "\"heights_file\":\"h.f32\",\"valid_file\":\"h.mask\",\"texture_file\":\"h.png\"}";

        static byte[] Bytes(params float[] values)
        {
            using (var stream = new MemoryStream())
            {
                using (var writer = new BinaryWriter(stream))
                    foreach (float value in values) writer.Write(value);
                return stream.ToArray();
            }
        }

        static byte[] Mask() => new byte[] {1,1,1,1,1,1,1,1,1};
        static byte[] Plane() => Bytes(210,220,230,220,230,240,230,240,250);

        [Test]
        public void South_rows_and_absolute_height_origin_are_used_at_both_edges()
        {
            var s = TerrainSurface.Parse(Manifest, Plane(), Mask());
            Assert.IsTrue(s.TryHeight(10,20,out float sw));
            Assert.AreEqual(10, sw);
            Assert.IsTrue(s.TryHeight(30,40,out float ne));
            Assert.AreEqual(50, ne);
            Assert.IsTrue(s.TryHeight(15,25,out float middle));
            Assert.AreEqual(20, middle, .0001);
            Assert.IsFalse(s.TryHeight(9,25,out _));
            Assert.IsFalse(s.TryHeight(float.NaN,25,out _));
        }

        [Test]
        public void Sampler_matches_mesh_triangle_instead_of_bilinear_saddle()
        {
            // SW=210, SE=210, NW=210, NE=250. Diagonal SW-NE rises to 230.
            var s = TerrainSurface.Parse(Manifest, Bytes(210,210,210,210,250,210,210,210,210), Mask());
            Assert.IsTrue(s.TryHeight(15,25,out float y));
            Assert.AreEqual(30, y, .0001);
        }

        [Test]
        public void NoData_cell_is_not_filled_with_invented_height()
        {
            var mask = Mask(); mask[4] = 0;
            var s = TerrainSurface.Parse(Manifest, Plane(), mask);
            Assert.IsFalse(s.TryHeight(15,25,out _));
        }

        [Test]
        public void Bad_lengths_nonfinite_heights_origin_and_schema_are_rejected()
        {
            Assert.Throws<ReplayDataException>(() => TerrainSurface.Parse(Manifest, new byte[3], Mask()));
            Assert.Throws<ReplayDataException>(() => TerrainSurface.Parse(Manifest, Plane(), new byte[2]));
            var h = Bytes(float.NaN,220,230,220,230,240,230,240,250);
            Assert.Throws<ReplayDataException>(() => TerrainSurface.Parse(Manifest, h, Mask()));
            Assert.Throws<ReplayDataException>(() => TerrainSurface.Parse(Manifest.Replace("50.0617", "51.0617"), Plane(), Mask()));
            Assert.Throws<ReplayDataException>(() => TerrainSurface.Parse(Manifest.Replace("schema_version\":1", "schema_version\":2"), Plane(), Mask()));
        }

        [Test]
        public void Zoomed_and_selected_bus_bottom_stays_on_surface()
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            try
            {
                var view = go.AddComponent<BusView>();
                view.SetZoomScale(3);
                view.SetHighlighted(true);
                view.Apply(new TrackSample {Visible=true,Pos=new Vector2(15,25)});
                Assert.AreEqual(0, go.transform.position.y - go.transform.localScale.y / 2, .001);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        [Test]
        public void Bus_on_sloped_terrain_uses_same_triangle_height_and_hides_in_NoData()
        {
            var surface = TerrainSurface.Parse(Manifest, Plane(), Mask());
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            try
            {
                var view = go.AddComponent<BusView>();
                view.Surface = surface;
                view.SetZoomScale(2);
                view.Apply(new TrackSample {Visible=true,Pos=new Vector2(15,25)});
                Assert.AreEqual(20, go.transform.position.y - go.transform.localScale.y/2, .001);
                view.SetHighlighted(true);
                Assert.AreEqual(20, go.transform.position.y - go.transform.localScale.y/2, .001);
                var mask=Mask(); mask[4]=0;
                view.Surface=TerrainSurface.Parse(Manifest,Plane(),mask);
                view.Apply(new TrackSample {Visible=true,Pos=new Vector2(15,25)});
                Assert.IsFalse(go.activeSelf);
                Assert.IsFalse(view.Current.Visible);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        [Test]
        public void Mesh_holes_uv_direction_and_stop_markers_follow_the_height_grid()
        {
            var surface=TerrainSurface.Parse(Manifest,Plane(),Mask());
            var mesh=TerrainView.BuildMesh(surface);
            var net=new NetworkData { Bbox=new Rect(0,0,100,100), Segments=new NetworkSegment[0],
                Stops=new[] {new NetworkStop {StopId="s",Name="Stop",Pos=new Vector2(15,25)}} };
            var root=NetworkRenderer.Build(net,null,null,null,surface);
            try
            {
                Assert.AreEqual(new Vector3(10,10,20),mesh.vertices[0]);
                Assert.AreEqual(Vector2.zero,mesh.uv[0]);
                Assert.AreEqual(Vector2.one,mesh.uv[8]);
                var stops=root.transform.Find("Stops").GetComponent<MeshFilter>().sharedMesh;
                Assert.AreEqual(20.35f,stops.vertices[0].y,.001);
                var mask=Mask(); mask[4]=0;
                var hole=TerrainView.BuildMesh(TerrainSurface.Parse(Manifest,Plane(),mask));
                try { Assert.AreEqual(0,hole.triangles.Length); }
                finally { UnityEngine.Object.DestroyImmediate(hole); }
            }
            finally
            {
                foreach(var filter in root.GetComponentsInChildren<MeshFilter>())
                    UnityEngine.Object.DestroyImmediate(filter.sharedMesh);
                UnityEngine.Object.DestroyImmediate(root);
                UnityEngine.Object.DestroyImmediate(mesh);
            }
        }

        [Test]
        public void Missing_files_bad_paths_and_bad_hash_are_reported_before_loading_texture()
        {
            string dir=Path.Combine(Path.GetTempPath(),"bus-terrain-test-"+Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(dir);
            try
            {
                string manifestPath=Path.Combine(dir,"terrain.json");
                Assert.Throws<ReplayDataException>(()=>TerrainView.Load(manifestPath,null));
                Assert.Throws<ReplayDataException>(()=>TerrainSurface.Parse(
                    Manifest.Replace("h.f32","../h.f32"),Plane(),Mask()));
                File.WriteAllText(manifestPath,Manifest);
                Assert.Throws<ReplayDataException>(()=>TerrainView.Load(manifestPath,null));
                File.WriteAllBytes(Path.Combine(dir,"h.f32"),Plane());
                string hashes=",\"files_sha256\":{\"h.f32\":\"bad-sha\"}";
                File.WriteAllText(manifestPath,Manifest.Substring(0,Manifest.Length-1)+hashes+"}");
                var ex=Assert.Throws<ReplayDataException>(()=>TerrainView.Load(manifestPath,null));
                StringAssert.Contains("SHA-256",ex.Message);
            }
            finally
            {
                File.Delete(Path.Combine(dir,"terrain.json"));
                File.Delete(Path.Combine(dir,"h.f32"));
                Directory.Delete(dir);
            }
        }
    }
}
