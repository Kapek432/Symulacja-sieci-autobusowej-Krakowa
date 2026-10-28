using System;
using System.Linq;
using System.Reflection;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class ReplayPresentationTests
    {
        Type PresentationType(string name)
        {
            var type = typeof(ReplayApp).Assembly.GetType("BusReplay." + name);
            Assert.NotNull(type, "Brakuje zatwierdzonego komponentu prezentacji " + name);
            return type;
        }

        [Test] public void Camera_presets_use_available_places_only()
        {
            var type = PresentationType("ReplayCameraPresets");
            var net = new NetworkData {
                Bbox = new Rect(-100, -100, 200, 200),
                Stops = new[] {new NetworkStop {Name="Jubilat", Pos=new Vector2(30, 40)}},
                Segments = new[] {new NetworkSegment {Routes=new[]{"179"}, Points=new[]{Vector2.zero, new Vector2(50,80)}}}
            };
            var presets = (System.Collections.IEnumerable)type.GetMethod("Build").Invoke(null, new object[]{net, net.Bbox});
            var labels = presets.Cast<object>().Select(x=>(string)x.GetType().GetField("Label").GetValue(x)).ToArray();
            CollectionAssert.AreEqual(new[]{"Miasto", "Linia 179", "Jubilat"}, labels);
            net.Stops = Array.Empty<NetworkStop>(); net.Segments=Array.Empty<NetworkSegment>();
            presets=(System.Collections.IEnumerable)type.GetMethod("Build").Invoke(null,new object[]{net,net.Bbox});
            Assert.AreEqual(1,presets.Cast<object>().Count());
        }

        [Test] public void Route_geometry_does_not_mix_other_lines_or_join_disconnected_segments()
        {
            var type=PresentationType("SelectedRouteOverlay");
            var net=new NetworkData {Segments=new[] {
                new NetworkSegment {Routes=new[]{"179"},Points=new[]{Vector2.zero,new Vector2(10,0)}},
                new NetworkSegment {Routes=new[]{"169"},Points=new[]{new Vector2(10,0),new Vector2(20,0)}},
                new NetworkSegment {Routes=new[]{"179"},Points=new[]{new Vector2(100,0),new Vector2(110,0)}}}};
            var pairs=(Vector2[])type.GetMethod("RoutePairs").Invoke(null,new object[]{net,"179"});
            CollectionAssert.AreEqual(new[]{Vector2.zero,new Vector2(10,0),new Vector2(100,0),new Vector2(110,0)},pairs);
            Assert.IsEmpty((Vector2[])type.GetMethod("RoutePairs").Invoke(null,new object[]{net,"missing"}));
        }

        [Test] public void Selected_label_distinguishes_sources_and_missing_delay()
        {
            var type=PresentationType("ReplayPresentation");
            var method=type.GetMethod("Label");
            Assert.AreEqual("179 · GPS · +3 min 12 s",method.Invoke(null,new object[]{"179","obs",192f}));
            Assert.AreEqual("179 · DES · brak opóźnienia",method.Invoke(null,new object[]{"179","sim",float.NaN}));
        }

        [Test] public void Preset_applies_camera_immediately_even_when_pointer_blocks_world_input()
        {
            var method=typeof(CameraRig).GetMethod("SetView");
            Assert.NotNull(method,"Kadr musi od razu zastosować transformację, bez oczekiwania na ruch kursora poza UI");
            var go=new GameObject("Camera fixture");
            try
            {
                go.AddComponent<Camera>(); var rig=go.AddComponent<CameraRig>();
                method.Invoke(rig,new object[]{new Vector2(20,30),850f});
                Assert.AreEqual(850,go.transform.position.y,.01);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        [TestCase(false)] [TestCase(true)]
        public void Route_ribbon_faces_the_above_map_camera_and_reuses_geometry(bool slope)
        {
            var root=new GameObject("Route overlay fixture");
            var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            try
            {
                var app=root.AddComponent<ReplayApp>(); app.route=material;
                if (slope) typeof(ReplayApp).GetProperty("Surface").SetValue(app,new SlopeSurface());
                typeof(ReplayApp).GetProperty("Network").SetValue(app,new NetworkData {Segments=new[] {
                    new NetworkSegment {Routes=new[]{"179"},Points=new[]{Vector2.zero,new Vector2(0,20)}}}});
                var overlay=new GameObject("Overlay").AddComponent<SelectedRouteOverlay>(); overlay.transform.SetParent(root.transform);
                overlay.Init(app); overlay.SelectRoute("179"); typeof(SelectedRouteOverlay).GetMethod("Update",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(overlay,null);
                var mesh=overlay.GetComponent<MeshFilter>().sharedMesh; Assert.NotNull(mesh);
                var v=mesh.vertices; var t=mesh.triangles;
                Assert.Greater(Vector3.Cross(v[t[1]]-v[t[0]],v[t[2]]-v[t[0]]).y,0,"Wstęga musi być widoczna z góry przy backface culling");
                if(slope) foreach(var point in v) Assert.Greater(point.y,point.x*.2f,"Brzeg wstęgi nie może znikać pod stokiem");
                overlay.SelectRoute("179"); typeof(SelectedRouteOverlay).GetMethod("Update",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(overlay,null);
                Assert.AreEqual(1,overlay.RebuildCount,"Zaznaczenie tej samej linii nie może odbudowywać geometrii");
            }
            finally { UnityEngine.Object.DestroyImmediate(root); UnityEngine.Object.DestroyImmediate(material); }
        }

        sealed class SlopeSurface : IReplaySurface
        {
            public Rect Bounds => new Rect(-100,-100,200,200);
            public bool Contains(float x,float z)=>Bounds.Contains(new Vector2(x,z));
            public bool TryHeight(float x,float z,out float y){y=x*.2f;return Contains(x,z);}
            public float SpacingAt(float x,float z)=>20;
            public event Action<Rect> Changed { add {} remove {} }
        }

        sealed class ChangingSurface : IReplaySurface
        {
            public float Level;
            public Rect Bounds => new Rect(-100,-100,1200,1200);
            public bool Contains(float x,float z)=>Bounds.Contains(new Vector2(x,z));
            public bool TryHeight(float x,float z,out float y){y=Level;return Contains(x,z);}
            public float SpacingAt(float x,float z)=>20;
            public event Action<Rect> Changed;
            public void Raise()=>Changed?.Invoke(Bounds);
        }

        [TestCase(false)] [TestCase(true)]
        public void Terrain_rebuild_keeps_visible_line_until_atomic_swap_and_coalesces_updates(bool burst)
        {
            var root=new GameObject("Stable overlay fixture");
            var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            try
            {
                var surface=new ChangingSurface();
                var app=root.AddComponent<ReplayApp>();app.route=material;
                typeof(ReplayApp).GetProperty("Surface").SetValue(app,surface);
                typeof(ReplayApp).GetProperty("Network").SetValue(app,new NetworkData {Segments=new[] {
                    new NetworkSegment {Routes=new[]{"179"},Points=new[]{Vector2.zero,new Vector2(0,1000)}},
                    new NetworkSegment {Routes=new[]{"169"},Points=new[]{new Vector2(20,0),new Vector2(20,1000)}}}});
                var overlay=new GameObject("Overlay").AddComponent<SelectedRouteOverlay>();overlay.transform.SetParent(root.transform);
                overlay.Init(app);overlay.SelectRoute("179");
                var tick=typeof(SelectedRouteOverlay).GetMethod("Update",BindingFlags.Instance|BindingFlags.NonPublic);
                for(int i=0;i<10&&overlay.Pending;i++)tick.Invoke(overlay,null);
                var filter=overlay.GetComponent<MeshFilter>();var renderer=overlay.GetComponent<MeshRenderer>();
                var original=filter.sharedMesh;Assert.NotNull(original);Assert.IsTrue(renderer.enabled);
                surface.Level=5;surface.Raise();
                Assert.IsTrue(renderer.enabled,"Zmiana terenu nie może ukrywać istniejącej linii");
                Assert.AreSame(original,filter.sharedMesh);
                for(int i=0;i<10;i++)
                {
                    if(burst)surface.Raise();tick.Invoke(overlay,null);
                    Assert.IsTrue(renderer.enabled,"Seria aktualizacji kafelków nie może gasić linii");
                }
                Assert.Greater(overlay.RebuildCount,1,"Aktualizacje nie mogą bez końca resetować rozpoczętej budowy");
                for(int i=0;i<10&&overlay.Pending;i++)tick.Invoke(overlay,null);
                Assert.IsFalse(overlay.Pending);Assert.AreNotSame(original,filter.sharedMesh);
                foreach(var vertex in filter.sharedMesh.vertices)Assert.AreEqual(5.8f,vertex.y,.001f);
                overlay.SelectRoute("169");Assert.IsFalse(renderer.enabled,"Zmiana linii nie może pokazywać starego przebiegu");
                overlay.SelectRoute(null);Assert.IsFalse(renderer.enabled);Assert.IsFalse(overlay.Pending);
            }
            finally {UnityEngine.Object.DestroyImmediate(root);UnityEngine.Object.DestroyImmediate(material);}
        }

        [Test] public void Badge_avoids_playback_rectangles_and_hides_if_no_space()
        {
            var method=PresentationType("ReplayPresentation").GetMethod("TryBadgeRect");
            Assert.NotNull(method,"Etykieta musi omijać istniejący interfejs");
            var blocked=new System.Collections.Generic.List<Rect> {new Rect(250,0,800,300)};
            var args=new object[]{new Vector2(640,120),new Vector2(260,50),new Vector2(1280,720),blocked,null};
            Assert.IsTrue((bool)method.Invoke(null,args));
            Assert.IsFalse(((Rect)args[4]).Overlaps(blocked[0]));
            blocked.Add(new Rect(0,0,1280,720));
            Assert.IsFalse((bool)method.Invoke(null,args));
        }
    }
}
