using System;
using System.IO;
using System.Linq;
using System.Reflection;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;
using Object = UnityEngine.Object;

namespace BusReplay.Tests
{
    public class ReplayScenarioTests
    {
        GameObject root;
        ReplayApp app;
        string folder;
        const double Start=1791955800;
        const BindingFlags Flags=BindingFlags.Public|BindingFlags.Instance;
        static void Set(ReplayApp a,string name,object value)=>typeof(ReplayApp).GetProperty(name).SetValue(a,value);
        static object Get(ReplayApp a,string name)=>typeof(ReplayApp).GetProperty(name).GetValue(a);
        string FileName(string name)=>folder+"/"+name+".jsonl";
        string Meta(string source,string run)=>"{\"schema_version\":1,\"gtfs\":\"g.zip\",\"source\":\""+source+"\",\"run_id\":\""+run+"\",\"seed\":0,\"service_date\":\"2026-10-14\",\"model_variant\":\"chronological-v1\",\"min_travel_s\":1,\"scenario_pair_id\":\"pair\",\"origin\":{\"lat\":50.0617,\"lon\":19.9373}}";
        PositionsData Data(string source)=>PositionsLoader.Parse(new[]{
            "{\"t\":1791955800,\"sim_time_s\":27000,\"x\":0,\"z\":0,\"vehicle_id\":\"bus\",\"source\":\""+source+"\",\"service_date\":\"2026-10-14\"}",
            "{\"t\":1791955880,\"sim_time_s\":27080,\"x\":80,\"z\":0,\"vehicle_id\":\"bus\",\"source\":\""+source+"\",\"service_date\":\"2026-10-14\"}"});
        ReplayApp.ReplayLayer Layer(string source)
        {
            var data=Data(source);var meta=PositionsLoader.ParseMeta(Meta(source,"old"));
            var go=new GameObject("Fleet "+source);go.transform.SetParent(root.transform);
            var fleet=go.AddComponent<BusFleet>();fleet.Init(data,null,metadata:meta,showSource:true);fleet.Tick(Start,true);
            return new ReplayApp.ReplayLayer{Positions=data,Metadata=meta,Fleet=fleet};
        }
        void Setup(bool comparing=false)
        {
            folder="scenario-test-"+Guid.NewGuid().ToString("N");
            Directory.CreateDirectory(Path.Combine(Application.streamingAssetsPath,"data",folder));
            root=new GameObject("Scenario fixture");app=root.AddComponent<ReplayApp>();
            Set(app,"Network",new NetworkData{Gtfs="g.zip"});
            var sim=Layer("sim");var layers=(System.Collections.Generic.List<ReplayApp.ReplayLayer>)app.Layers;
            if(comparing){app.comparisonFile="comparison";var obs=Layer("obs");obs.Positions.TMax=Start+40;layers.Add(obs);}
            layers.Add(sim);Set(app,"Positions",layers[0].Positions);Set(app,"ReplayMetadata",layers[0].Metadata);Set(app,"Fleet",layers[0].Fleet);
            Set(app,"Clock",new PlaybackClock(Start,Start+(comparing?40:80),60){Paused=true});app.Clock.Seek(Start+30);
            app.busDisplayScale=2;
            // Reflection keeps the red test compilable before the new public API exists.
            var field=typeof(ReplayApp).GetField("scenarios",Flags);
            Assert.NotNull(field,"Scenario choices are not implemented yet");
            var type=field.FieldType.GetElementType();var choices=Array.CreateInstance(type,2);
            for(int i=0;i<2;i++) {var item=Activator.CreateInstance(type);type.GetField("name").SetValue(item,i==0?"Bazowy":"Zakłócenie +120 s");type.GetField("file").SetValue(item,FileName(i==0?"base":"shock"));choices.SetValue(item,i);}
            field.SetValue(app,choices);
            Write("base",Meta("sim","base"));Write("shock",Meta("sim","shock"));
        }
        void Write(string name,string meta)
        {
            var path=Path.Combine(Application.streamingAssetsPath,"data",FileName(name));
            File.WriteAllText(path,"{\"t\":1791955800,\"sim_time_s\":27000,\"x\":0,\"z\":0,\"vehicle_id\":\"bus\",\"source\":\"sim\",\"service_date\":\"2026-10-14\"}\n{\"t\":1791955900,\"sim_time_s\":27100,\"x\":100,\"z\":0,\"vehicle_id\":\"bus\",\"source\":\"sim\",\"service_date\":\"2026-10-14\"}\n");
            File.WriteAllText(Path.ChangeExtension(path,"meta.json"),WithHash(meta,path));
        }
        string WithHash(string meta,string path)
        {
            using var sha=System.Security.Cryptography.SHA256.Create();
            using var stream=File.OpenRead(path);
            var hash=BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant();
            return meta.Substring(0,meta.Length-1)+",\"sha256\":\""+hash+"\"}";
        }
        bool Switch(int index)=>(bool)typeof(ReplayApp).GetMethod("SwitchScenario").Invoke(app,new object[]{index});
        [TearDown] public void Cleanup(){if(root!=null)Object.DestroyImmediate(root);var notice=GameObject.Find("NoticeOverlay");if(notice!=null)Object.DestroyImmediate(notice);if(folder!=null)Directory.Delete(Path.Combine(Application.streamingAssetsPath,"data",folder),true);}

        ReplayControls ScenarioControls()
        {
            app.positionsFile=FileName("base");
            var description=typeof(ReplayApp.ScenarioChoice).GetField("description");
            description?.SetValue(app.scenarios[0],"Bez dodatkowego zakłócenia; te same losowania.");
            description?.SetValue(app.scenarios[1],"Konopnickiej → Jubilat, 07:00–07:30. +120 s na przejazd odcinka.");
            var selection=new GameObject("Selection").AddComponent<SelectionPanel>();selection.transform.SetParent(root.transform);selection.Init(app);
            var controls=new GameObject("Controls").AddComponent<ReplayControls>();controls.transform.SetParent(root.transform);controls.Init(app,selection);
            return controls;
        }

        [Test] public void Dropdown_previews_choice_without_loading_then_explicitly_applies_it()
        {
            Setup();var controls=ScenarioControls();
            var dropdown=controls.GetComponentInChildren<TMPro.TMP_Dropdown>();
            Assert.NotNull(dropdown,"An explicit dropdown must replace the cycling button");
            CollectionAssert.AreEqual(new[]{"Bazowy","Zakłócenie +120 s"},dropdown.options.Select(o=>o.text));
            var load=controls.GetComponentsInChildren<UnityEngine.UI.Button>().Single(b=>b.name=="ScenarioLoad");
            Assert.IsFalse(load.interactable,"Opening the selector must not reload the active export");
            var original=app.Fleet;dropdown.value=1;
            Assert.AreSame(original,app.Fleet);Assert.AreEqual(0,app.ScenarioIndex);
            var details=controls.GetComponentsInChildren<TMPro.TMP_Text>().Single(t=>t.name=="ScenarioDescription");
            StringAssert.Contains("Konopnickiej",details.text);StringAssert.Contains("07:00",details.text);StringAssert.Contains("120 s",details.text);
            Assert.IsTrue(load.interactable);load.onClick.Invoke();
            Assert.AreEqual(1,app.ScenarioIndex);Assert.AreEqual("shock",app.GetLayer("sim").Metadata.RunId);
            Assert.IsFalse(load.interactable);Assert.AreEqual(Start+30,app.Clock.T);Assert.IsTrue(app.Clock.Paused);
            dropdown.value=0;
            StringAssert.Contains("Bez dodatkowego",details.text);
            var active=controls.GetComponentsInChildren<TMPro.TMP_Text>().Single(t=>t.name=="ScenarioActive");
            StringAssert.Contains("Zakłócenie +120 s",active.text);
            Assert.AreEqual("shock",app.GetLayer("sim").Metadata.RunId,"Preview must not change the active run");
        }

        [Test] public void Building_toggle_and_scenario_switch_keep_the_same_layer()
        {
            Setup(true);
            var buildings=new GameObject("Buildings fixture").AddComponent<BuildingsView>();
            buildings.transform.SetParent(root.transform);
            Set(app,"Buildings",buildings);buildings.Visible=false;
            var controls=ScenarioControls();
            var button=controls.GetComponentsInChildren<UnityEngine.UI.Button>().Single(b=>b.name=="BuildingsToggle");
            Assert.IsTrue(button.interactable);button.onClick.Invoke();
            Assert.IsTrue(app.BuildingsVisible);
            var gps=app.Fleet;double time=app.Clock.T;
            Assert.IsTrue(Switch(1));
            Assert.AreSame(buildings,app.Buildings);Assert.IsTrue(buildings.Visible);
            Assert.AreSame(gps,app.Fleet);Assert.AreEqual(time,app.Clock.T);
            button.onClick.Invoke();Assert.IsFalse(buildings.Visible);
        }

        [Test] public void Failed_dropdown_choice_keeps_active_label_and_allows_retry()
        {
            Setup();var controls=ScenarioControls();
            var dropdown=controls.GetComponentInChildren<TMPro.TMP_Dropdown>();Assert.NotNull(dropdown);
            var load=controls.GetComponentsInChildren<UnityEngine.UI.Button>().Single(b=>b.name=="ScenarioLoad");
            File.Delete(Path.Combine(Application.streamingAssetsPath,"data",FileName("shock")));
            var fleet=app.Fleet;dropdown.value=1;load.onClick.Invoke();
            Assert.AreSame(fleet,app.Fleet);Assert.AreEqual(0,app.ScenarioIndex);Assert.AreEqual(1,dropdown.value);
            StringAssert.Contains("Bazowy",controls.GetComponentsInChildren<TMPro.TMP_Text>().Single(t=>t.name=="ScenarioActive").text);
            Assert.IsTrue(load.interactable);
            Write("shock",Meta("sim","shock"));load.onClick.Invoke();Assert.AreEqual(1,app.ScenarioIndex);
        }

        [TestCase(false)][TestCase(true)] public void Switching_replaces_only_des_and_preserves_clock_and_visibility(bool comparing)
        {
            Setup(comparing);var old=app.GetLayer("sim").Fleet;var gps=app.GetLayer("obs");
            app.SetSourceVisible("sim",false);
            Assert.IsTrue(Switch(1));Assert.AreEqual(Start+30,app.Clock.T);Assert.IsTrue(app.Clock.Paused);Assert.AreEqual(60,app.Clock.Speed);
            Assert.AreEqual(comparing?40:100,app.Clock.Duration);Assert.AreSame(gps,app.GetLayer("obs"));
            Assert.AreEqual("shock",app.GetLayer("sim").Metadata.RunId);Assert.AreNotSame(old,app.GetLayer("sim").Fleet);
            Assert.IsFalse(app.GetLayer("sim").Shown);Assert.IsFalse(app.GetLayer("sim").Fleet.gameObject.activeSelf);
            Assert.That(app.GetLayer("sim").Fleet.Views["bus"].Current.Pos.x,Is.EqualTo(30).Within(1e-4));
            Assert.AreEqual("Zakłócenie +120 s",Get(app,"ActiveScenario"));
            Assert.IsTrue(Switch(0));Assert.AreEqual("base",app.GetLayer("sim").Metadata.RunId);
            Assert.AreEqual(comparing?2:1,root.GetComponentsInChildren<BusFleet>(true).Length);
        }

        [Test] public void Scenario_switch_keeps_explicit_bus_model()
        {
            Setup(true);
            app.busPrefab=Resources.Load<GameObject>("CityModels/KrakowStandardBus");
            var gps=app.GetLayer("obs").Fleet;
            Assert.IsTrue(Switch(1));
            var view=app.GetLayer("sim").Fleet.Views["bus"];
            Assert.That(view.transform.Find("Body").GetComponent<MeshFilter>().sharedMesh.bounds.size.z,Is.LessThan(12.5f));
            Assert.AreSame(gps,app.GetLayer("obs").Fleet);
            Assert.AreEqual(Start+30,app.Clock.T);
            Assert.IsTrue(Switch(0));
            view=app.GetLayer("sim").Fleet.Views["bus"];
            Assert.That(view.GetComponent<BoxCollider>().size.z,Is.EqualTo(12).Within(.01f));
        }

        [Test] public void Scenario_switch_preserves_vehicle_override_over_fleet_default()
        {
            Setup(true);
            app.busPrefab=Resources.Load<GameObject>("CityModels/KrakowArticulatedBus");
            var assignments=BusModelAssignmentsTests.Assignments(("bus",Resources.Load<GameObject>("CityModels/KrakowStandardBus")));
            app.busModels=assignments;
            Assert.IsTrue(Switch(1));
            Assert.AreEqual(12,app.GetLayer("sim").Fleet.Views["bus"].GetComponent<BusAppearance>().physicalLength);
            Assert.IsTrue(Switch(0));
            Assert.AreEqual(12,app.GetLayer("sim").Fleet.Views["bus"].GetComponent<BusAppearance>().physicalLength);
        }
        [TestCase("missing")][TestCase("origin")][TestCase("pair")][TestCase("model")][TestCase("seed")][TestCase("gtfs")][TestCase("date")][TestCase("minimum")][TestCase("corrupt")][TestCase("truncated")][TestCase("window")]
        public void Bad_candidate_keeps_current_replay(string fault)
        {
            Setup();var fleet=app.Fleet;var clock=app.Clock;var metadata=Meta("sim","shock");
            if(fault=="missing")File.Delete(Path.Combine(Application.streamingAssetsPath,"data",FileName("shock")));
            else
            {
                string from="",to="";
                switch(fault)
                {
                    case "origin":from="50.0617";to="49";break;
                    case "pair":from="\"pair\"";to="\"other\"";break;
                    case "model":from="chronological-v1";to="legacy";break;
                    case "seed":from="\"seed\":0";to="\"seed\":1";break;
                    case "gtfs":from="g.zip";to="other.zip";break;
                    case "date":from="2026-10-14";to="2026-10-15";break;
                    case "minimum":from="\"min_travel_s\":1";to="\"min_travel_s\":2";break;
                }
                Write("shock",fault=="corrupt"||fault=="truncated"||fault=="window"?metadata:metadata.Replace(from,to));
                var path=Path.Combine(Application.streamingAssetsPath,"data",FileName("shock"));
                if(fault=="truncated")File.WriteAllText(path,File.ReadLines(path).First()+"\n");
                if(fault=="window")
                {
                    var text=File.ReadAllText(path).Replace("1791955900","1791955820").Replace("27100","27020");
                    File.WriteAllText(path,text);
                    // A valid, complete export whose range excludes the current clock.
                    File.WriteAllText(Path.ChangeExtension(path,"meta.json"),WithHash(metadata,path));
                }
                if(fault=="corrupt")File.AppendAllText(Path.Combine(Application.streamingAssetsPath,"data",FileName("shock")),"not json\n");
            }
            Assert.IsFalse(Switch(1));Assert.AreSame(fleet,app.Fleet);Assert.AreSame(clock,app.Clock);Assert.AreEqual(Start+30,app.Clock.T);
        }
        [Test] public void Scheduled_start_variant_can_switch_within_the_same_pair()
        {
            Setup();var sim=app.GetLayer("sim");sim.Metadata.ModelVariant="chronological-v1-scheduled-start-v2";
            var data=ReplayLayerData.Create(sim.Positions,sim.Metadata,app.Network,"sim");
            Assert.DoesNotThrow(()=>ReplayLayerData.CheckScenario(data,data));
        }
        [Test] public void Different_start_policies_cannot_be_mixed_in_one_pair()
        {
            Setup();var sim=app.GetLayer("sim");
            var old=ReplayLayerData.Create(sim.Positions,sim.Metadata,app.Network,"sim");
            var meta=PositionsLoader.ParseMeta(Meta("sim","new").Replace("chronological-v1","chronological-v1-scheduled-start-v2"));
            var next=ReplayLayerData.Create(sim.Positions,meta,app.Network,"sim");
            Assert.Throws<ReplayDataException>(()=>ReplayLayerData.CheckScenario(next,old));
        }
        [TestCase("chronological-v1-unknown")][TestCase("legacy-scheduled-start-v2")]
        public void Unknown_model_variants_are_rejected(string variant)
        {
            Setup();var sim=app.GetLayer("sim");sim.Metadata.ModelVariant=variant;
            var data=ReplayLayerData.Create(sim.Positions,sim.Metadata,app.Network,"sim");
            Assert.Throws<ReplayDataException>(()=>ReplayLayerData.CheckScenario(data));
        }
    }
}
