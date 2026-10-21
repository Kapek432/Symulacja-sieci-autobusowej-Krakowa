using System.IO;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class OsmViewTests
    {
        // Siatka 3x3 co 10 m: x 10..30, z 20..40; wysokosci wzgledem 200 m jak w TerrainSurfaceTests.
        const string Terrain = "{\"schema_version\":1,\"origin\":{\"lat\":50.0617,\"lon\":19.9373}," +
            "\"vertical_datum\":\"PL-EVRF2007-NH\",\"height_origin_m\":200," +
            "\"x_min\":10,\"z_min\":20,\"x_max\":30,\"z_max\":40,\"grid_size\":3," +
            "\"heights_file\":\"h.f32\",\"valid_file\":\"h.mask\",\"texture_file\":\"h.png\"}";

        static TerrainSurface Surface(byte[] mask = null)
        {
            using (var stream = new MemoryStream())
            {
                using (var w = new BinaryWriter(stream))
                    foreach (float h in new float[] {210,220,230,220,230,240,230,240,250}) w.Write(h);
                return TerrainSurface.Parse(Terrain, stream.ToArray(), mask ?? new byte[] {1,1,1,1,1,1,1,1,1});
            }
        }

        static string TempDir()
        {
            string dir = Path.Combine(Path.GetTempPath(), "osm_view_tests_" + System.Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(dir);
            return dir;
        }

        [Test]
        public void DropsTrianglesOverNoData()
        {
            var mask = new byte[] {0,1,1,1,1,1,1,1,1}; // komorka SW (x 10..20, z 20..30) bez danych
            var data = new OsmMesh(
                new[] {new Vector2(11,21), new Vector2(11,29), new Vector2(19,21),
                       new Vector2(21,21), new Vector2(21,29), new Vector2(29,21)},
                new[] {0,1,2, 3,4,5});
            var mesh = OsmView.BuildMesh(data, Surface(mask), OsmStyle.Offset("road"));
            try { Assert.AreEqual(new[] {3,4,5}, mesh.GetIndices(0)); }
            finally { Object.DestroyImmediate(mesh); }
        }

        [Test]
        public void KeepsValidCellTrianglesTouchingNoDataNeighbour()
        {
            // Left cell is valid, right cell is missing its south-east corner.
            // x=20 belongs to the valid cell too, even though TryHeight selects the right one.
            var mask = new byte[] {1,1,0,1,1,1,1,1,1};
            var data = new OsmMesh(
                new[] {new Vector2(10,20), new Vector2(10,30),
                       new Vector2(20,30), new Vector2(20,20)},
                new[] {0,1,2, 0,2,3});
            var mesh = OsmView.BuildMesh(data, Surface(mask), OsmStyle.Offset("road"));
            try
            {
                Assert.AreEqual(data.Indices, mesh.GetIndices(0));
                Assert.AreEqual(20.14f, mesh.vertices[3].y, 1e-4f);
            }
            finally { Object.DestroyImmediate(mesh); }
        }

        [Test]
        public void DropsInvalidCellEvenWhenBoundaryVerticesHaveValidNeighbours()
        {
            var mask = new byte[] {0,1,1,1,1,1,1,1,1};
            var data = new OsmMesh(
                new[] {new Vector2(10,30), new Vector2(20,30), new Vector2(20,20)},
                new[] {0,1,2});
            var mesh = OsmView.BuildMesh(data, Surface(mask), OsmStyle.Offset("road"));
            try { Assert.IsEmpty(mesh.GetIndices(0)); }
            finally { Object.DestroyImmediate(mesh); }
        }

        [Test]
        public void VerticesFollowTerrainPlusOffset()
        {
            var data = new OsmMesh(new[] {new Vector2(15,25), new Vector2(15,35), new Vector2(25,25)}, new[] {0,1,2});
            var mesh = OsmView.BuildMesh(data, Surface(), OsmStyle.Offset("road"));
            try
            {
                var v = mesh.vertices;
                Assert.AreEqual(20 + 0.14f, v[0].y, 1e-4f);
                Assert.AreEqual(30 + 0.14f, v[1].y, 1e-4f);
                Assert.AreEqual(15, v[0].x, 1e-5f);
                Assert.AreEqual(25, v[0].z, 1e-5f);
                Assert.AreEqual(new[] {0,1,2}, mesh.GetIndices(0));
            }
            finally { Object.DestroyImmediate(mesh); }
        }

        [Test]
        public void MapStyleDimsAndDesaturates()
        {
            var input = new Color32(200,100,50,255);
            var p = TerrainView.MapStyle(new[] {input}, OsmStyle.MapSaturation, OsmStyle.MapBrightness)[0];
            Assert.Less(Mathf.Max(p.r,p.g,p.b) - Mathf.Min(p.r,p.g,p.b), input.r - input.b);
            Assert.LessOrEqual(Mathf.Max(p.r,p.g,p.b), 0.75f * 200 + 1);
            Assert.AreEqual(255, p.a);
            var grey = TerrainView.MapStyle(new[] {new Color32(100,100,100,7)}, .25f, .75f)[0];
            Assert.AreEqual(new Color32(75,75,75,7), grey);
        }

        [Test]
        public void MissingPackageMessageHasCommand()
        {
            var ex = Assert.Throws<ReplayDataException>(() =>
                OsmView.Load(Path.Combine(TempDir(), "osm.json"), Surface(), "x", null));
            StringAssert.Contains("export-osm", ex.Message);
        }

        [Test]
        public void TerrainMismatchIsReported()
        {
            string dir = TempDir();
            string json = "{\"schema_version\":1,\"origin\":{\"lat\":50.0617,\"lon\":19.9373}," +
                "\"local_rect\":{\"x_min\":10,\"z_min\":20,\"x_max\":30,\"z_max\":40}," +
                "\"terrain_manifest_sha256\":\"aaaa\",\"attribution\":\"© OpenStreetMap contributors\"," +
                "\"layers\":[\"green\",\"water\",\"footway\",\"road_casing\",\"road\"],\"meshes\":[]}";
            File.WriteAllText(Path.Combine(dir, "osm.json"), json);
            try
            {
                var ex = Assert.Throws<ReplayDataException>(() =>
                    OsmView.Load(Path.Combine(dir, "osm.json"), Surface(), "bbbb", null));
                StringAssert.Contains("innego terenu", ex.Message);
            }
            finally { Directory.Delete(dir, true); }
        }
    }
}
