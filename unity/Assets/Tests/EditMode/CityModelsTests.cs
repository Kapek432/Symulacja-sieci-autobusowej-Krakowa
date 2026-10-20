using System;
using System.Linq;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;
using Object = UnityEngine.Object;

namespace BusReplay.Tests
{
    public class CityModelsTests
    {
        [TestCase("KrakowArticulatedBus")]
        [TestCase("StopPole")]
        [TestCase("StopShelter")]
        public void Reusable_prefabs_have_LOD_and_shared_meshes(string name)
        {
            var prefab = Resources.Load<GameObject>("CityModels/" + name);
            Assert.IsNotNull(prefab, "Missing reusable model: " + name);
            Assert.IsNotNull(prefab.GetComponent<LODGroup>());
            Assert.IsTrue(prefab.GetComponentsInChildren<MeshFilter>(true).All(f => f.sharedMesh != null));
        }

        [Test] public void Missing_first_route_never_displays_the_prefab_example_line()
        {
            var go=Object.Instantiate(Resources.Load<GameObject>("CityModels/KrakowArticulatedBus"));
            try
            {
                go.GetComponent<BusView>().Apply(new TrackSample{Visible=true,RouteId=null});
                Assert.AreEqual("—",go.GetComponent<BusAppearance>().routeDisplay.text);
            }
            finally{Object.DestroyImmediate(go);}
        }

        [Test] public void Fleet_uses_physical_bus_with_ground_pivot_and_keeps_paint_when_delayed()
        {
            var root = new GameObject("Fleet test");
            try
            {
                var data = new PositionsData();
                data.Tracks["x"] = new VehicleTrack("x", new[]{100d,110d}, new[]{0f,10f},new float[2],new float[2],
                    new[]{0f,600f},new bool[2],new[]{"179","179"},new[]{"a","a"});
                var fleet = root.AddComponent<BusFleet>(); fleet.Init(data,null);
                fleet.Tick(100);
                var view = fleet.Views["x"];
                Assert.IsNotNull(view.transform.Find("Body"), "Fleet still uses a cube");
                Assert.AreEqual(0,view.transform.position.y,.001, "Model pivot must stay on ground");
                var body = view.transform.Find("Body").GetComponent<Renderer>();
                var paint = body.sharedMaterials.Select(m=>m.color).ToArray();
                fleet.Tick(110); view.SetHighlighted(true); view.SetZoomScale(8);
                CollectionAssert.AreEqual(paint,body.sharedMaterials.Select(m=>m.color).ToArray());
                Assert.AreEqual(Vector3.one,view.transform.localScale, "Zoom must not inflate the physical bus");
                Assert.IsNotNull(view.GetComponent<Collider>());
            }
            finally { Object.DestroyImmediate(root); }
        }

        [Test] public void Modeled_stop_does_not_keep_the_old_opaque_disc_under_its_platform()
        {
            var net=new NetworkData{Stops=new[]{new NetworkStop{StopId="s",Pos=Vector2.zero}},Segments=Array.Empty<NetworkSegment>(),Bbox=new Rect(0,0,100,100)};
            var root=NetworkRenderer.Build(net,null,null,null,null,new System.Collections.Generic.HashSet<string>{"s"});
            try { Assert.AreEqual(0,root.transform.Find("Stops").GetComponent<MeshFilter>().sharedMesh.vertexCount); }
            finally
            {
                foreach(var filter in root.GetComponentsInChildren<MeshFilter>())Object.DestroyImmediate(filter.sharedMesh);
                Object.DestroyImmediate(root);
            }
        }

        [Test] public void Stop_models_are_placed_from_GTFS_with_explicit_variant_and_offset()
        {
            var go=new GameObject("Stops test");
            try
            {
                var furniture=go.AddComponent<StopFurniture>();
                var net=new NetworkData{Stops=new[]{new NetworkStop{StopId="s",Name="AGH / UR",Pos=new Vector2(10,20)}}};
                furniture.Init(net,null,new StopModelSettings{stops=new[]{
                    new StopModelSetting{stop_id="s",variant="shelter",offset_x=3,offset_z=-2,yaw_deg=90}}});
                var model=furniture.Models.Single();
                Assert.AreEqual(new Vector3(13,0,18),model.transform.position);
                Assert.AreEqual(90,model.transform.eulerAngles.y,.01);
                Assert.IsTrue(model.name.Contains("wariant umowny"));
                Assert.IsTrue(model.GetComponentsInChildren<TMPro.TMP_Text>(true).Any(t=>t.text=="AGH / UR"));
            }
            finally { Object.DestroyImmediate(go); }
        }
    }
}
