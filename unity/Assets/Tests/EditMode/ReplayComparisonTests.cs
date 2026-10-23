using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class ReplayComparisonTests
    {
        static NetworkData Network()=>new NetworkData {Gtfs="g.zip"};
        static PositionsMeta Meta(string source)=>PositionsLoader.ParseMeta(
            "{\"schema_version\":1,\"gtfs\":\"g.zip\",\"source\":\""+source+"\",\"run_id\":\"run-"+source+"\",\"origin\":{\"lat\":50.0617,\"lon\":19.9373}}");
        static PositionsData Data(string source,double offset=0)=>PositionsLoader.Parse(new[]{
            "{\"t\":1792015190,\"sim_time_s\":"+(86390+offset)+",\"source\":\""+source+"\",\"service_date\":\"2026-10-14\",\"vehicle_id\":\"same\",\"x\":0,\"z\":0}",
            "{\"t\":1792015210,\"sim_time_s\":"+(86410+offset)+",\"source\":\""+source+"\",\"service_date\":\"2026-10-14\",\"vehicle_id\":\"same\",\"x\":20,\"z\":0}"});

        [Test] public void Same_epoch_and_service_day_align_across_midnight()
        {
            var obs=ReplayLayerData.Create(Data("obs"),Meta("obs"),Network(),"obs");
            var sim=ReplayLayerData.Create(Data("sim"),Meta("sim"),Network(),"sim");
            ReplayLayerData.CheckPair(obs,sim);
            Assert.AreEqual("2026-10-14",obs.ServiceDate);
            Assert.AreEqual(10,obs.Data.Tracks["same"].Sample(1792015200).Pos.x);
            Assert.AreEqual(10,sim.Data.Tracks["same"].Sample(1792015200).Pos.x);
        }

        [TestCase("origin")][TestCase("gtfs")][TestCase("source")][TestCase("date")]
        public void Incompatible_layer_is_rejected(string field)
        {
            var meta=Meta("sim");
            if(field=="origin")meta.OriginLat=49;
            if(field=="gtfs")meta.Gtfs="other.zip";
            if(field=="source")meta.Source="obs";
            if(field=="date")meta.ServiceDate="2026-10-15";
            Assert.Throws<ReplayDataException>(()=>ReplayLayerData.Create(Data("sim"),meta,Network(),"sim"));
        }

        [Test] public void Different_local_time_offsets_are_not_silently_shifted()
        {
            var obs=ReplayLayerData.Create(Data("obs"),Meta("obs"),Network(),"obs");
            var sim=ReplayLayerData.Create(Data("sim",3600),Meta("sim"),Network(),"sim");
            Assert.Throws<ReplayDataException>(()=>ReplayLayerData.CheckPair(obs,sim));
        }

        [Test] public void Nonfinite_time_range_is_rejected_before_building_shared_clock()
        {
            var data=Data("obs");data.TMax=double.PositiveInfinity;
            Assert.Throws<ReplayDataException>(()=>ReplayLayerData.Create(data,Meta("obs"),Network(),"obs"));
            data=Data("sim");data.TMin=double.NaN;
            Assert.Throws<ReplayDataException>(()=>ReplayLayerData.Create(data,Meta("sim"),Network(),"sim"));
            data=Data("obs");data.TMin=-double.MaxValue;data.TMax=double.MaxValue;
            Assert.Throws<ReplayDataException>(()=>ReplayLayerData.Create(data,Meta("obs"),Network(),"obs"));
        }

        [TestCase("t")][TestCase("x")][TestCase("z")][TestCase("sim_time_s")]
        public void Nonfinite_position_row_is_skipped(string field)
        {
            string row="{\"t\":2,\"x\":0,\"z\":0,\"sim_time_s\":2,\"vehicle_id\":\"a\"}";
            var obj=Newtonsoft.Json.Linq.JObject.Parse(row);obj[field]=double.NaN;
            var data=PositionsLoader.Parse(new[]{"{\"t\":1,\"x\":0,\"z\":0,\"vehicle_id\":\"a\"}",obj.ToString()});
            Assert.AreEqual(1,data.SkippedLines);
            Assert.AreEqual(1,data.TMax);
        }

        [Test] public void Colliding_raw_vehicle_ids_remain_independent_and_have_source_shapes()
        {
            var a=new GameObject("GPS test");var b=new GameObject("DES test");
            try
            {
                var obs=a.AddComponent<BusFleet>();var sim=b.AddComponent<BusFleet>();
                obs.Init(Data("obs"),null,metadata:Meta("obs"),showSource:true);
                sim.Init(Data("sim"),null,metadata:Meta("sim"),showSource:true);
                obs.Tick(1792015200,true);sim.Tick(1792015205,true);
                Assert.AreEqual("same",obs.Views["same"].VehicleId);
                Assert.AreEqual("same",sim.Views["same"].VehicleId);
                Assert.AreEqual(10,obs.Views["same"].Current.Pos.x);
                Assert.AreEqual(15,sim.Views["same"].Current.Pos.x);
                Assert.AreEqual("obs",obs.Views["same"].Source);
                Assert.AreEqual("run-sim",sim.Views["same"].RunId);
                Assert.AreEqual(32,obs.Views["same"].GetComponentInChildren<LineRenderer>().positionCount);
                Assert.AreEqual(4,sim.Views["same"].GetComponentInChildren<LineRenderer>().positionCount);
                sim.gameObject.SetActive(false);obs.Tick(1792015201,true);sim.Tick(1792015201,true);
                Assert.IsTrue(obs.Views["same"].gameObject.activeInHierarchy);
                Assert.IsFalse(sim.Views["same"].gameObject.activeInHierarchy);
                Assert.AreEqual(11,sim.Views["same"].Current.Pos.x);
            }
            finally {Object.DestroyImmediate(a);Object.DestroyImmediate(b);}
        }

        [Test] public void Source_shape_faces_camera_has_contrasting_outline_and_keeps_screen_size_when_zooming_out()
        {
            var root=new GameObject("Source readability test");
            var cameraObject=new GameObject("Source camera",typeof(Camera));
            var texture=new RenderTexture(800,600,16);
            try
            {
                cameraObject.tag="MainCamera";
                var camera=cameraObject.GetComponent<Camera>();camera.targetTexture=texture;
                var fleet=root.AddComponent<BusFleet>();
                fleet.Init(Data("sim"),null,metadata:Meta("sim"),showSource:true);
                fleet.Tick(1792015200,true);
                var view=fleet.Views["same"];
                var marker=view.GetComponent<SourceMarker>();
                foreach(float distance in new[]{1000f,15000f})
                {
                    camera.transform.position=view.transform.position+new Vector3(0,distance,-distance);
                    camera.transform.LookAt(view.transform.position);
                    marker.Refresh(camera);
                    var lines=marker.GetComponentsInChildren<LineRenderer>();
                    Assert.AreEqual(2,lines.Length,"Dark casing must separate white shape from bright map roads");
                    var line=lines[0];var outline=lines[1];
                    Assert.Greater(outline.widthMultiplier,line.widthMultiplier);
                    Assert.AreEqual(Color.white,line.sharedMaterial.color);
                    Assert.AreEqual(Color.black,outline.sharedMaterial.color);
                    var p0=line.transform.TransformPoint(line.GetPosition(0));
                    var p1=line.transform.TransformPoint(line.GetPosition(1));
                    var p2=line.transform.TransformPoint(line.GetPosition(2));
                    var normal=Vector3.Cross(p1-p0,p2-p0).normalized;
                    Assert.Greater(Mathf.Abs(Vector3.Dot(normal,camera.transform.forward)),.999f);
                    var center=camera.WorldToScreenPoint(view.transform.position);
                    Assert.GreaterOrEqual(Vector2.Distance(camera.WorldToScreenPoint(p0),center),13.9f);
                }
            }
            finally{Object.DestroyImmediate(root);Object.DestroyImmediate(cameraObject);Object.DestroyImmediate(texture);}
        }

        [TestCase("obs",32)][TestCase("sim",4)]
        public void Source_shape_tracks_delay_and_seek_without_recolouring_other_buses_or_casing(string source,int points)
        {
            var root=new GameObject("Source delay colours");
            try
            {
                var data=PositionsLoader.Parse(new[]{
                    "{\"t\":100,\"vehicle_id\":\"a\",\"x\":0,\"z\":0,\"delay_s\":0}",
                    "{\"t\":110,\"vehicle_id\":\"a\",\"x\":0,\"z\":0,\"delay_s\":600}",
                    "{\"t\":120,\"vehicle_id\":\"a\",\"x\":0,\"z\":0,\"delay_s\":-120}",
                    "{\"t\":100,\"vehicle_id\":\"b\",\"x\":0,\"z\":0,\"delay_s\":600}",
                    "{\"t\":120,\"vehicle_id\":\"b\",\"x\":0,\"z\":0,\"delay_s\":600}"});
                var fleet=root.AddComponent<BusFleet>();
                fleet.Init(data,null,metadata:Meta(source),showSource:true);
                var a=fleet.Views["a"];var b=fleet.Views["b"];
                var line=a.GetComponentInChildren<LineRenderer>();
                var other=b.GetComponentInChildren<LineRenderer>();
                Assert.AreEqual(points,line.positionCount);
                var block=new MaterialPropertyBlock();int color=Shader.PropertyToID("_BaseColor");
                void AssertColour(LineRenderer renderer,Color expected)
                {
                    renderer.GetPropertyBlock(block);
                    Assert.Less(Vector4.Distance(expected,block.GetColor(color)),.00001f);
                }
                foreach(var pair in new[]{(100d,DelayColors.Green),(110d,DelayColors.Red),(120d,DelayColors.Blue),(100d,DelayColors.Green)})
                {
                    fleet.Tick(pair.Item1,true);
                    AssertColour(line,pair.Item2);
                    AssertColour(other,DelayColors.Red);
                    var casing=a.GetComponentsInChildren<LineRenderer>()[1];
                    Assert.AreEqual(Color.black,casing.sharedMaterial.color);
                }
                a.Apply(new TrackSample{Visible=true,DelayS=600,Layover=true});
                AssertColour(line,DelayColors.Grey);
                a.Apply(new TrackSample{Visible=true,DelayS=float.NaN});
                AssertColour(line,DelayColors.Grey);
            }
            finally{Object.DestroyImmediate(root);}
        }
    }
}
