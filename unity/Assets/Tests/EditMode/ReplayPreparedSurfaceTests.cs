using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace BusReplay.Tests
{
    public class ReplayPreparedSurfaceTests
    {
        sealed class Ground : IReplaySurface
        {
            public Rect Bounds => new Rect(-100, -100, 200, 200);
            public bool Contains(float x,float z)=>Bounds.Contains(new Vector2(x,z));
            public bool TryHeight(float x,float z,out float y){y=12;return Contains(x,z);}
            public float SpacingAt(float x,float z)=>10;
            public event Action<Rect> Changed { add {} remove {} }
        }

        [TestCase(false,12f)]
        [TestCase(true,30f)]
        public void Prepared_surface_keeps_standard_selection_scale_speed_and_timeline(bool withBridges,float expectedHeight)
        {
            var before = new HashSet<GameObject>(Object.FindObjectsByType<GameObject>(FindObjectsSortMode.None));
            string folder="prepared-surface-"+Guid.NewGuid().ToString("N");
            string path=Path.Combine(Application.streamingAssetsPath,"data",folder);
            Directory.CreateDirectory(path);
            Material material=null;
            try
            {
                File.WriteAllText(path+"/network.json","{\"meta\":{\"schema_version\":1,\"gtfs\":\"g.zip\",\"origin\":{\"lat\":50.0617,\"lon\":19.9373},\"bbox\":{\"x_min\":-100,\"z_min\":-100,\"x_max\":100,\"z_max\":100}},\"stops\":[],\"segments\":[{\"from_stop\":\"a\",\"to_stop\":\"b\",\"routes\":[\"179\"],\"points\":[0,0,10,0]}]}");
                File.WriteAllText(path+"/positions.meta.json","{\"schema_version\":1,\"gtfs\":\"g.zip\",\"source\":\"sim\",\"service_date\":\"2026-11-06\"}");
                File.WriteAllText(path+"/positions.jsonl","{\"t\":100,\"sim_time_s\":27000,\"x\":0,\"z\":0,\"vehicle_id\":\"bus\",\"route_id\":\"179\"}\n{\"t\":200,\"sim_time_s\":27100,\"x\":10,\"z\":0,\"vehicle_id\":\"bus\",\"route_id\":\"179\"}\n");
                File.AppendAllText(path+"/positions.jsonl","{\"t\":100,\"sim_time_s\":27000,\"x\":0,\"z\":0,\"vehicle_id\":\"lower\",\"route_id\":\"144\"}\n{\"t\":200,\"sim_time_s\":27100,\"x\":10,\"z\":0,\"vehicle_id\":\"lower\",\"route_id\":\"144\"}\n");
                var app=new GameObject("Prepared replay fixture").AddComponent<ReplayApp>();
                app.networkFile=folder+"/network.json";app.positionsFile=folder+"/positions.jsonl";
                material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                app.route=app.ground=app.stop=app.bus=material;
                var ground=new Ground();
                var bridges=withBridges ? BridgeProfiles.Parse("{\"schema_version\":1,\"height_origin_m\":200,\"profiles\":[{\"segment_id\":\"a>b\",\"routes\":[\"179\"],\"points\":[[0,0,230],[10,0,230]]}]}") : null;
                var configure=typeof(ReplayApp).GetMethod("SetInitialSurface");
                Assert.NotNull(configure,"Prepared NMT cannot be attached to the standard replay");
                Assert.That(configure.GetParameters().Length,Is.EqualTo(2),"Prepared surfaces must accept optional bridge profiles");
                configure.Invoke(app,new object[]{ground,bridges});
                typeof(ReplayApp).GetMethod("Start",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(app,null);
                Assert.That(app.Surface,Is.SameAs(ground));
                Assert.That(app.Fleet.Views["bus"].transform.position.y,Is.EqualTo(expectedHeight).Within(.01));
                Assert.That(app.City,Is.Null,"Prepared replay must not construct a CityView to use bridge profiles");
                var bridgeProperty=typeof(ReplayApp).GetProperty("Bridges");
                Assert.NotNull(bridgeProperty);
                Assert.That(bridgeProperty.GetValue(app),Is.SameAs(bridges));
                Assert.That(app.Fleet.Views["lower"].transform.position.y,Is.EqualTo(12).Within(.01),
                    "A crossing route without a profile must stay on NMT at the same XY");
                Assert.IsTrue(ground.TryHeight(0,0,out float groundHeight));
                Assert.That(groundHeight,Is.EqualTo(12),"Bridge profiles must not replace the terrain surface");
                var vertices=GameObject.Find("Network").transform.Find("Routes").GetComponent<MeshFilter>().sharedMesh.vertices;
                Assert.IsNotEmpty(vertices);
                Assert.That(vertices.All(v=>Mathf.Abs(v.y-(expectedHeight+.3f))<.01f),Is.True,
                    "Static route geometry must use the same prepared bridge profiles");
                var overlay=new GameObject("Prepared route overlay fixture").AddComponent<SelectedRouteOverlay>();
                overlay.Init(app);overlay.SelectRoute("179");
                var height=typeof(SelectedRouteOverlay).GetMethod("Height",BindingFlags.NonPublic|BindingFlags.Instance);
                var heightArgs=new object[]{Vector2.zero,0f};
                Assert.That(height.Invoke(overlay,heightArgs),Is.True);
                Assert.That((float)heightArgs[1],Is.EqualTo(expectedHeight).Within(.01));
                overlay.SelectRoute("144");heightArgs=new object[]{Vector2.zero,0f};
                Assert.That(height.Invoke(overlay,heightArgs),Is.True);
                Assert.That((float)heightArgs[1],Is.EqualTo(12).Within(.01));
                var panel=Object.FindFirstObjectByType<SelectionPanel>();
                panel.Select(app.Fleet.Views["bus"]);
                Assert.That(panel.Selected.IsHighlighted,Is.True);
                var controls=Object.FindFirstObjectByType<ReplayControls>();
                controls.GetComponentsInChildren<Button>().Single(b=>b.name=="BusSize").onClick.Invoke();
                Assert.That(app.busDisplayScale,Is.EqualTo(2));
                Assert.That(panel.Selected.transform.localScale.x,Is.EqualTo(2));
                controls.GetComponentsInChildren<Button>().Single(b=>b.name=="BusSize").onClick.Invoke();
                Assert.That(app.busDisplayScale,Is.EqualTo(4));
                controls.GetComponentsInChildren<Button>().Single(b=>b.name=="Speed60").onClick.Invoke();
                Assert.That(app.Clock.Speed,Is.EqualTo(60));
                controls.GetComponentInChildren<Slider>().value=.5f;
                Assert.That(app.Clock.T,Is.EqualTo(150));
            }
            finally
            {
                foreach(var go in Object.FindObjectsByType<GameObject>(FindObjectsSortMode.None))
                    if(go!=null&&!before.Contains(go)&&go.transform.parent==null)Object.DestroyImmediate(go);
                if(material!=null)Object.DestroyImmediate(material);
                Directory.Delete(path,true);
            }
        }
    }
}
