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
        [Test] public void WarmingBusWithoutOptionalComponentsDoesNotAllocateDuringApply()
        {
            var go=Object.Instantiate(Resources.Load<GameObject>("CityModels/KrakowArticulatedBus"));
            try
            {
                var view=go.GetComponent<BusView>();
                for(int i=0;i<10;i++)view.Apply(default);
                GC.Collect();
                // Native GetComponent allocates managed wrappers not counted by the per-thread Mono counter.
                long before=UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong();
                for(int i=0;i<1000;i++)view.Apply(default);
                long allocated=UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong()-before;
                Assert.AreEqual(0,allocated,"Absent optional components must not create garbage every frame");
            }
            finally {Object.DestroyImmediate(go);}
        }

        [Test] public void RendererAddedAfterFirstApplyStillReceivesDelayColour()
        {
            var go=new GameObject("bus-with-late-renderer");
            try
            {
                var view=go.AddComponent<BusView>();view.Apply(default);
                var renderer=go.AddComponent<MeshRenderer>();
                view.Apply(new TrackSample{Visible=true,Pos=new Vector2(13,29),DelayS=0});
                var block=new MaterialPropertyBlock();renderer.GetPropertyBlock(block);
                var expected=DelayColors.For(0,false);var actual=block.GetColor(Shader.PropertyToID("_BaseColor"));
                Assert.AreEqual(expected.r,actual.r,.00001f);
                Assert.AreEqual(expected.g,actual.g,.00001f);
                Assert.AreEqual(expected.b,actual.b,.00001f);
                Assert.AreEqual(13,go.transform.position.x);
                Assert.AreEqual(29,go.transform.position.z);
            }
            finally {Object.DestroyImmediate(go);}
        }

        [TestCase("StopEquipmentShelter")][TestCase("StopEquipmentBench")]
        [TestCase("StopEquipmentBin")][TestCase("StopEquipmentTimetable")]
        [TestCase("KrakowStandardBus")]
        [TestCase("KrakowArticulatedBus")]
        [TestCase("StopPole")]
        [TestCase("StopShelter")]
        public void Generated_geometry_has_no_empty_material_slots(string name)
        {
            var prefab=Resources.Load<GameObject>("CityModels/"+name);
            Assert.IsNotNull(prefab, "Missing reusable model: " + name);
            foreach(var filter in prefab.GetComponentsInChildren<MeshFilter>(true))
            {
                if(filter.GetComponent<TMPro.TMP_Text>()!=null)continue;
                var mesh=filter.sharedMesh;
                var renderer=filter.GetComponent<MeshRenderer>();
                Assert.AreEqual(mesh.subMeshCount,renderer.sharedMaterials.Length,filter.name);
                for(int i=0;i<mesh.subMeshCount;i++)
                    Assert.Greater(mesh.GetIndexCount(i),0,$"{name}/{filter.name}: empty palette slot {i}");
            }
        }

        [TestCase("StopEquipmentShelter")][TestCase("StopEquipmentBench")]
        [TestCase("StopEquipmentBin")][TestCase("StopEquipmentTimetable")]
        [TestCase("KrakowStandardBus")]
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

        [Test] public void Standard_bus_has_physical_body_and_complete_replay_references()
        {
            var prefab=Resources.Load<GameObject>("CityModels/KrakowStandardBus");
            Assert.IsNotNull(prefab, "Missing standard bus prefab");
            var body=prefab.transform.Find("Body").GetComponent<MeshFilter>().sharedMesh.bounds;
            Assert.That(body.size.z,Is.InRange(12f,12.5f));
            Assert.That(body.size.x,Is.InRange(2.55f,3.2f));
            Assert.That(body.min.y,Is.EqualTo(0).Within(.01f));
            Assert.AreEqual(Vector3.zero,prefab.transform.position);
            Assert.AreEqual(Vector3.one,prefab.transform.localScale);
            Assert.IsNotNull(prefab.GetComponent<BusView>());
            var appearance=prefab.GetComponent<BusAppearance>();
            Assert.IsNotNull(appearance.indicator);
            Assert.IsNotNull(appearance.overview);
            Assert.IsNotNull(appearance.routeDisplay);
            Assert.IsNotNull(appearance.selection);
            Assert.IsNotNull(appearance.pickCollider);
            Assert.That(appearance.pickCollider.size.z,Is.EqualTo(12).Within(.01f));
            var lods=prefab.GetComponent<LODGroup>().GetLODs();
            Assert.AreEqual(2,lods.Length);
            Assert.IsTrue(lods[0].renderers.Contains(prefab.transform.Find("Body").GetComponent<Renderer>()));
            Assert.IsTrue(lods[1].renderers.Contains(appearance.overview));
        }

        [TestCase("KrakowStandardBus",12f)]
        [TestCase("KrakowArticulatedBus",18f)]
        public void Model_keeps_physical_length_when_delay_selection_and_zoom_change(string name,float length)
        {
            var go=Object.Instantiate(Resources.Load<GameObject>("CityModels/"+name));
            try
            {
                var view=go.GetComponent<BusView>();var appearance=go.GetComponent<BusAppearance>();
                var body=go.transform.Find("Body").GetComponent<Renderer>();
                var paint=body.sharedMaterials.Select(m=>m.color).ToArray();
                view.Apply(new TrackSample{Visible=true,Pos=new Vector2(13,29),HeadingDeg=90,RouteId="124",DelayS=600});
                view.SetHighlighted(true);
                Assert.That(appearance.pickCollider.size.z,Is.EqualTo(length).Within(.01f));
                Assert.IsTrue(appearance.selection.gameObject.activeSelf);
                Assert.AreEqual("124",appearance.routeDisplay.text);
                Assert.AreEqual(new Vector3(13,0,29),go.transform.position);
                Assert.That(go.transform.eulerAngles.y,Is.EqualTo(90).Within(.01f));
                var block=new MaterialPropertyBlock();appearance.indicator.GetPropertyBlock(block);
                var expected=DelayColors.For(600,false);var actual=block.GetColor(Shader.PropertyToID("_BaseColor"));
                Assert.That(actual.r,Is.EqualTo(expected.r).Within(.00001f));
                Assert.That(actual.g,Is.EqualTo(expected.g).Within(.00001f));
                Assert.That(actual.b,Is.EqualTo(expected.b).Within(.00001f));
                view.SetZoomScale(8);
                view.Apply(view.Current);
                Assert.GreaterOrEqual(appearance.pickCollider.size.z,72);
                view.SetZoomScale(1);view.SetHighlighted(false);
                Assert.That(appearance.pickCollider.size.z,Is.EqualTo(length).Within(.01f));
                Assert.IsFalse(appearance.selection.gameObject.activeSelf);
                Assert.AreEqual(Vector3.one,go.transform.localScale);
                CollectionAssert.AreEqual(paint,body.sharedMaterials.Select(m=>m.color).ToArray());
            }
            finally{Object.DestroyImmediate(go);}
        }

        [TestCase("obs")][TestCase("sim")]
        public void Fleet_uses_explicit_model_without_losing_source_or_time(string source)
        {
            var root=new GameObject("Explicit model fleet");
            try
            {
                var data=new PositionsData();
                data.Tracks["x"]=new VehicleTrack("x",new[]{100d,110d},new[]{0f,10f},new float[2],new float[2],
                    new[]{0f,600f},new bool[2],new[]{"124","124"},new[]{"a","a"});
                var prefab=Resources.Load<GameObject>("CityModels/KrakowStandardBus");
                var meta=PositionsLoader.ParseMeta("{\"schema_version\":1,\"source\":\""+source+"\",\"run_id\":\"model-test\",\"service_date\":\"2026-10-14\"}");
                var fleet=root.AddComponent<BusFleet>();
                fleet.Init(data,null,metadata:meta,showSource:true,modelPrefab:prefab);
                fleet.Tick(105,true);var view=fleet.Views["x"];
                Assert.That(view.transform.Find("Body").GetComponent<MeshFilter>().sharedMesh.bounds.size.z,Is.LessThan(12.5f));
                Assert.AreEqual(source,view.Source);Assert.AreEqual("model-test",view.RunId);
                Assert.IsNotNull(view.GetComponent<SourceMarker>());
                Assert.That(view.Current.Pos.x,Is.EqualTo(5).Within(.001f));
                Assert.AreEqual("124",view.GetComponent<BusAppearance>().routeDisplay.text);
                fleet.Tick(110,true);
                Assert.That(view.Current.Pos.x,Is.EqualTo(10).Within(.001f));
            }
            finally{Object.DestroyImmediate(root);}
        }

        [TestCase("KrakowStandardBus")][TestCase("KrakowArticulatedBus")]
        public void Model_display_follows_route_changes_along_a_vehicle_chain(string name)
        {
            var go=Object.Instantiate(Resources.Load<GameObject>("CityModels/"+name));
            try
            {
                var view=go.GetComponent<BusView>();
                view.Apply(new TrackSample{Visible=true,RouteId="124"});
                Assert.AreEqual("124",go.GetComponent<BusAppearance>().routeDisplay.text);
                view.Apply(new TrackSample{Visible=true,RouteId="144"});
                Assert.AreEqual("144",go.GetComponent<BusAppearance>().routeDisplay.text);
                view.Apply(new TrackSample{Visible=true,RouteId=null});
                Assert.AreEqual("—",go.GetComponent<BusAppearance>().routeDisplay.text);
            }
            finally{Object.DestroyImmediate(go);}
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
