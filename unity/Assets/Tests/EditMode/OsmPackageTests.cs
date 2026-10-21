using System.IO;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class OsmPackageTests
    {
        // Skrocony manifest z uv run --group geodata export-osm (jedna siatka).
        const string SampleJson = "{\"schema_version\":1,\"origin\":{\"lat\":50.0617,\"lon\":19.9373}," +
            "\"local_rect\":{\"x_min\":-1271.64,\"z_min\":-643.96,\"x_max\":-261.81,\"z_max\":368.69}," +
            "\"source_bbox\":[565800,243600,566800,244600]," +
            "\"terrain_manifest_sha256\":\"0a0c1c28676b1ea3913ac8b8803fb0f7fac39f161840fa5ed416e2b64b197f76\"," +
            "\"grid_step_m\":3.94,\"tile_size_m\":250," +
            "\"snapshot\":{\"url\":\"https://download.geofabrik.de/europe/poland/malopolskie-latest.osm.pbf\",\"data_timestamp\":\"2026-10-19T20:21:11Z\"}," +
            "\"attribution\":\"© OpenStreetMap contributors\",\"license\":\"ODbL 1.0\"," +
            "\"layers\":[\"green\",\"water\",\"footway\",\"road_casing\",\"road\"]," +
            "\"meshes\":[{\"tile\":[0,0],\"layer\":\"road\",\"file\":\"osm_3bdde0a4895c7fa3_0_0_road.bin\"," +
            "\"vertices\":1495,\"indices\":5484,\"sha256\":\"5f5f1ca23eace2bd12711bcf9c1910b09400f65b217082af97bd2ea81db70853\"}]}";

        internal static byte[] Mesh(int vertices, int[] indices)
        {
            using (var stream = new MemoryStream())
            {
                using (var w = new BinaryWriter(stream))
                {
                    w.Write(vertices);
                    w.Write(indices.Length);
                    for (int i = 0; i < vertices; i++) { w.Write((float)i); w.Write((float)(i + 1)); }
                    foreach (int index in indices) w.Write(index);
                }
                return stream.ToArray();
            }
        }

        [Test]
        public void ParsesManifestFromPython()
        {
            var m = OsmManifest.Parse(SampleJson);
            Assert.AreEqual(5, m.Layers.Length);
            Assert.AreEqual("road", m.Meshes[0].Layer);
            Assert.AreEqual(new[] {0, 0}, m.Meshes[0].Tile);
            Assert.AreEqual(1495, m.Meshes[0].Vertices);
            Assert.AreEqual("© OpenStreetMap contributors", m.Attribution);
            Assert.AreEqual(-1271.64f, m.LocalRect.XMin, 1e-3f);
            StringAssert.StartsWith("0a0c1c28", m.TerrainManifestSha256);
        }

        [Test]
        public void RejectsForeignOrigin()
        {
            Assert.Throws<ReplayDataException>(() => OsmManifest.Parse(SampleJson.Replace("50.0617", "50.1")));
        }

        [Test]
        public void RejectsUnknownLayerAndPathInFileName()
        {
            Assert.Throws<ReplayDataException>(() => OsmManifest.Parse(SampleJson.Replace("\"layer\":\"road\"", "\"layer\":\"rail\"")));
            Assert.Throws<ReplayDataException>(() => OsmManifest.Parse(SampleJson.Replace("\"file\":\"osm_", "\"file\":\"../osm_")));
            Assert.Throws<ReplayDataException>(() => OsmManifest.Parse(SampleJson.Replace("\"vertices\":1495", "\"vertices\":-1")));
            Assert.Throws<ReplayDataException>(() => OsmManifest.Parse(SampleJson.Replace("\"schema_version\":1", "\"schema_version\":2")));
        }

        [Test]
        public void RejectsTruncatedMesh()
        {
            Assert.Throws<ReplayDataException>(() => OsmMeshFile.Parse(new byte[10], 3, 3));
        }

        [Test]
        public void RejectsHeaderDifferentFromManifest()
        {
            Assert.Throws<ReplayDataException>(() => OsmMeshFile.Parse(Mesh(3, new[] {0, 1, 2}), 4, 3));
        }

        [Test]
        public void RejectsIndexOutOfRange()
        {
            Assert.Throws<ReplayDataException>(() => OsmMeshFile.Parse(Mesh(3, new[] {0, 1, 5}), 3, 3));
        }

        [Test]
        public void ReadsLittleEndianMesh()
        {
            var m = OsmMeshFile.Parse(Mesh(3, new[] {0, 1, 2}), 3, 3);
            Assert.AreEqual(new Vector2(1, 2), m.XZ[1]);
            Assert.AreEqual(new[] {0, 1, 2}, m.Indices);
        }

        [Test]
        public void RouteColorStandsOutOnRoadsAndGreen()
        {
            // Szare trasy (Route.mat) ginely na bialych jezdniach stylu mapy.
            Color route = OsmStyle.RouteColor;
            foreach (var layer in new[] {"road", "road_casing", "footway", "green"})
            {
                Color c = OsmStyle.Color(layer);
                float distance = Mathf.Abs(route.r - c.r) + Mathf.Abs(route.g - c.g) + Mathf.Abs(route.b - c.b);
                Assert.Greater(distance, 0.6f, layer);
            }
        }

        [Test]
        public void OffsetsAreOrderedBelowRoutes()
        {
            string[] order = {"green", "water", "footway", "road_casing", "road"};
            for (int i = 1; i < order.Length; i++)
            {
                Assert.Less(OsmStyle.Offset(order[i - 1]), OsmStyle.Offset(order[i]));
                Assert.Less(OsmStyle.RenderOrder(order[i - 1]), OsmStyle.RenderOrder(order[i]));
            }
            Assert.Greater(OsmStyle.Offset("green"), 0f);
            Assert.Less(OsmStyle.Offset("road"), OsmStyle.RouteOffset);
            Assert.AreEqual(new Color32(245, 245, 245, 255), OsmStyle.Color("road"));
        }
    }
}
