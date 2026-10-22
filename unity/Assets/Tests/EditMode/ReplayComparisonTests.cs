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
    }
}
