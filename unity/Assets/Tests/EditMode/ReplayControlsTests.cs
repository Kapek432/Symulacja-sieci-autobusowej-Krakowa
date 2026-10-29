using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using BusReplay.Core;
using NUnit.Framework;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace BusReplay.Tests
{
    public class ReplayControlsTests
    {
        GameObject root;
        ReplayApp app;
        SelectionPanel panel;
        Material presentationMaterial;

        [TearDown] public void Cleanup()
        {
            if (root != null) Object.DestroyImmediate(root);
            if (presentationMaterial != null) Object.DestroyImmediate(presentationMaterial);
        }

        void Setup(double start = 100, double end = 120)
        {
            root = new GameObject("Replay controls fixture");
            app = root.AddComponent<ReplayApp>();
            var data = new PositionsData { TMin = start, TMax = end };
            data.Tracks["bus"] = new VehicleTrack("bus", new[] {100d, 110, 120},
                new[] {0f, 10, 20}, new float[3], new float[3], new[] {0f, 30, 60},
                new bool[3], new[] {"179", "169", "169"}, new[] {"a", "b", "b"});
            var fleet = new GameObject("Fleet").AddComponent<BusFleet>();
            fleet.transform.SetParent(root.transform);
            fleet.Init(data, null);
            ((List<ReplayApp.ReplayLayer>)app.Layers).Add(new ReplayApp.ReplayLayer{Positions=data,Metadata=new PositionsMeta(),Fleet=fleet});
            foreach (var value in new (string name, object value)[] {
                ("Positions", data), ("Clock", new PlaybackClock(start, end)), ("Fleet", fleet) })
                typeof(ReplayApp).GetProperty(value.name).SetValue(app, value.value);
            fleet.Tick(start);
            panel = new GameObject("Selection").AddComponent<SelectionPanel>();
            panel.transform.SetParent(root.transform);
            panel.Init(app);
        }

        ReplayControls Controls()
        {
            var controls = new GameObject("Controls").AddComponent<ReplayControls>();
            controls.transform.SetParent(root.transform);
            controls.Init(app, panel);
            return controls;
        }

        [TestCase("Update")] [TestCase("RefreshFromReplay")]
        public void Camera_culling_preserves_selection_panel_and_line(string refreshMethod)
        {
            Setup();
            var bus = app.Fleet.Views["bus"];
            panel.Select(bus);
            app.route = presentationMaterial = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            typeof(ReplayApp).GetProperty("Network").SetValue(app, new NetworkData {
                Bbox = new Rect(-100, -100, 200, 200),
                Segments = new[] { new NetworkSegment { Routes = new[] {"179"}, Points = new[] {Vector2.zero, Vector2.one * 20} } }
            });
            var presentation = root.AddComponent<ReplayPresentation>();
            presentation.Init(app, panel);
            // Rzeczywisty culling wyłącza model, choć próbka nadal należy do replayu.
            bus.Apply(bus.Current, new[] {new Plane(Vector3.right, new Vector3(10000, 0, 0))});
            Assert.IsTrue(bus.Current.Visible);
            Assert.IsFalse(bus.gameObject.activeSelf);
            var flags = BindingFlags.Instance | BindingFlags.NonPublic;
            typeof(ReplayPresentation).GetMethod("LateUpdate", flags).Invoke(presentation, null);
            Assert.AreEqual("179", presentation.RouteOverlay.Route, "Wyjazd poza kadr nie może usuwać podświetlenia linii");
            typeof(SelectionPanel).GetMethod(refreshMethod, flags).Invoke(panel, null);
            Assert.AreSame(bus, panel.Selected);
            Assert.IsTrue(bus.IsHighlighted);
            Assert.IsTrue(panel.GetComponentInChildren<TMP_Text>().gameObject.activeInHierarchy);
            bus.Apply(bus.Current);
            Assert.IsTrue(bus.gameObject.activeSelf);
            Assert.AreSame(bus, panel.Selected, "Powrót do kadru nie wymaga ponownego kliknięcia");
            bus.Current = default;
            typeof(SelectionPanel).GetMethod(refreshMethod, flags).Invoke(panel, null);
            Assert.IsNull(panel.Selected, "Koniec dostępnej próbki nadal usuwa zaznaczenie");
        }

        [Test] public void Seeking_refreshes_bus_and_selected_panel_immediately()
        {
            Setup();
            panel.Select(app.Fleet.Views["bus"]);
            app.Clock.Paused = true;
            app.SeekNormalized(1);
            Assert.AreEqual(20, app.Fleet.Views["bus"].transform.position.x);
            Assert.AreEqual("b", panel.Selected.Current.TripId);
            StringAssert.Contains("169", panel.GetComponentInChildren<TMP_Text>().text);
            app.SeekNormalized(0);
            Assert.AreEqual(0, app.Fleet.Views["bus"].transform.position.x);
            StringAssert.Contains("179", panel.GetComponentInChildren<TMP_Text>().text);
            Assert.IsTrue(app.Clock.Paused);
        }

        [Test] public void Source_buttons_hide_only_their_layer_and_seek_refreshes_hidden_data()
        {
            Setup();app.comparisonFile="sim.jsonl";
            ((List<ReplayApp.ReplayLayer>)app.Layers)[0].Metadata.Source="obs";
            var go=new GameObject("Second fleet");go.transform.SetParent(root.transform);
            var fleet=go.AddComponent<BusFleet>();
            fleet.Init(app.Positions,null,metadata:new PositionsMeta{Source="sim",RunId="run-sim"});
            ((List<ReplayApp.ReplayLayer>)app.Layers).Add(new ReplayApp.ReplayLayer{
                Positions=app.Positions,Metadata=new PositionsMeta{Source="sim"},Fleet=fleet});
            fleet.Tick(100,true);panel.Select(fleet.Views["bus"]);
            var controls=Controls();
            var toggle=controls.GetComponentsInChildren<Button>().Single(b=>b.name=="DesToggle");
            toggle.onClick.Invoke();
            Assert.IsFalse(fleet.gameObject.activeInHierarchy);
            Assert.IsTrue(app.Fleet.gameObject.activeInHierarchy);
            Assert.IsNull(panel.Selected);
            app.Clock.Paused=true;app.SeekNormalized(.75);
            Assert.AreEqual(15,app.Fleet.Views["bus"].Current.Pos.x);
            Assert.AreEqual(15,fleet.Views["bus"].Current.Pos.x);
            toggle.onClick.Invoke();
            Assert.IsTrue(fleet.gameObject.activeInHierarchy);
            Assert.AreEqual(15,fleet.Views["bus"].transform.position.x);
            Assert.IsTrue(app.Clock.Paused);
        }

        [Test] public void Missing_source_button_does_not_disable_clock_or_available_layer()
        {
            Setup();app.comparisonFile="missing.jsonl";
            ((List<ReplayApp.ReplayLayer>)app.Layers)[0].Metadata.Source="obs";
            var controls=Controls();
            var buttons=controls.GetComponentsInChildren<Button>();
            Assert.IsFalse(buttons.Single(b=>b.name=="DesToggle").interactable);
            Assert.IsTrue(buttons.Single(b=>b.name=="GpsToggle").interactable);
            app.SeekNormalized(.5);
            Assert.AreEqual(110,app.Clock.T);
            Assert.AreEqual(10,app.Fleet.Views["bus"].Current.Pos.x);
        }

        [Test] public void Bus_size_button_scales_both_fleets_and_hidden_source_without_advancing_paused_time()
        {
            Setup();app.comparisonFile="sim.jsonl";
            ((List<ReplayApp.ReplayLayer>)app.Layers)[0].Metadata.Source="obs";
            var go=new GameObject("Second fleet");go.transform.SetParent(root.transform);
            var fleet=go.AddComponent<BusFleet>();
            fleet.Init(app.Positions,null,metadata:new PositionsMeta{Source="sim"},showSource:true);
            ((List<ReplayApp.ReplayLayer>)app.Layers).Add(new ReplayApp.ReplayLayer{
                Positions=app.Positions,Metadata=new PositionsMeta{Source="sim"},Fleet=fleet});
            fleet.Tick(100,true);app.Clock.Paused=true;
            app.SetSourceVisible("sim",false);
            var controls=Controls();
            var button=controls.GetComponentsInChildren<Button>().Single(b=>b.name=="BusSize");
            foreach(float size in new[]{2f,4f,1f})
            {
                button.onClick.Invoke();
                foreach(var layer in app.Layers)
                {
                    var view=layer.Fleet.Views["bus"];
                    Assert.AreEqual(Vector3.one*size,view.transform.localScale);
                    Assert.AreEqual(new Vector3(0,0,0),view.transform.position);
                    var collider=view.GetComponent<BoxCollider>();
                    Assert.GreaterOrEqual(collider.size.x*collider.transform.lossyScale.x,5*size-.001f);
                }
                var line=fleet.Views["bus"].GetComponentInChildren<LineRenderer>(true);
                Assert.AreEqual(4,line.positionCount);
                Assert.AreEqual(12*size,line.transform.TransformVector(line.GetPosition(0)).z,.001f);
                Assert.AreEqual(100,app.Clock.T);
                Assert.IsTrue(app.Clock.Paused);
                Assert.IsFalse(fleet.gameObject.activeInHierarchy);
                StringAssert.Contains("×"+size,button.GetComponentInChildren<TMP_Text>().text);
            }
            app.SetSourceVisible("sim",true);
            Assert.IsTrue(fleet.Views["bus"].gameObject.activeInHierarchy);
        }

        [Test] public void City_observed_replay_cycles_bus_size_without_changing_paused_time_or_position()
        {
            Setup();app.loadCity=true;
            var metadata=new PositionsMeta{Source="obs"};
            typeof(ReplayApp).GetProperty("ReplayMetadata").SetValue(app,metadata);
            ((List<ReplayApp.ReplayLayer>)app.Layers)[0].Metadata=metadata;
            app.Clock.Paused=true;app.SeekNormalized(.5);
            var controls=Controls();var buttons=controls.GetComponentsInChildren<Button>();
            Assert.IsFalse(app.ShowSourceMarkers);
            Assert.IsFalse(buttons.Any(b=>b.name=="GpsToggle"||b.name=="DesToggle"));
            var size=buttons.SingleOrDefault(b=>b.name=="BusSize");
            Assert.IsNotNull(size,"Observed city replay must offer the same bus-size control");
            var label=size.GetComponentInChildren<TMP_Text>();Assert.AreEqual("Autobusy ×1",label.text);
            var bus=app.Fleet.Views["bus"];var position=bus.transform.position;double time=app.Clock.T;
            foreach(float scale in new[]{2f,4f,1f})
            {
                size.onClick.Invoke();
                Assert.AreEqual(scale,app.busDisplayScale);
                Assert.AreEqual(Vector3.one*scale,bus.transform.localScale);
                Assert.AreEqual(position,bus.transform.position);
                Assert.AreEqual(time,app.Clock.T);Assert.IsTrue(app.Clock.Paused);
                Assert.AreEqual("Autobusy ×"+scale,label.text);
            }
            var rect=(RectTransform)size.transform;var container=(RectTransform)size.transform.parent;
            Assert.GreaterOrEqual(rect.anchoredPosition.y,138,"Bus size must be above playback controls");
            Assert.LessOrEqual(rect.anchoredPosition.y+rect.rect.height,container.rect.height);
        }

        [Test] public void Standalone_des_has_source_count_toggle_and_bus_size_without_comparison_file()
        {
            Setup();
            var metadata=new PositionsMeta{Source="sim"};
            typeof(ReplayApp).GetProperty("ReplayMetadata").SetValue(app,metadata);
            ((List<ReplayApp.ReplayLayer>)app.Layers)[0].Metadata=metadata;
            var controls=Controls();
            var buttons=controls.GetComponentsInChildren<Button>();
            Assert.IsFalse(app.Comparing);
            Assert.IsFalse(buttons.Any(b=>b.name=="GpsToggle"));
            var des=buttons.Single(b=>b.name=="DesToggle");
            StringAssert.Contains("DES — romb (1)",des.GetComponentInChildren<TMP_Text>().text);
            var size=buttons.Single(b=>b.name=="BusSize");
            size.onClick.Invoke();
            Assert.AreEqual(Vector3.one*2,app.Fleet.Views["bus"].transform.localScale);
            des.onClick.Invoke();Assert.IsFalse(app.Fleet.gameObject.activeInHierarchy);
            des.onClick.Invoke();Assert.IsTrue(app.Fleet.gameObject.activeInHierarchy);
        }

        [Test] public void Standalone_des_initial_camera_centers_first_available_bus_but_comparison_keeps_overview()
        {
            Setup();
            typeof(ReplayApp).GetProperty("ReplayMetadata").SetValue(app,new PositionsMeta{Source="sim"});
            app.Clock.Seek(110);
            var go=new GameObject("Initial camera");go.transform.SetParent(root.transform);
            var rig=go.AddComponent<CameraRig>();rig.focus=new Vector2(999,999);rig.height=12000;
            var method=typeof(ReplayApp).GetMethod("FocusStandaloneDes",BindingFlags.Instance|BindingFlags.NonPublic);
            Assert.IsNotNull(method);
            method.Invoke(app,new object[]{rig});
            Assert.AreEqual(new Vector2(10,0),rig.focus);
            Assert.LessOrEqual(rig.height,1000);
            app.comparisonFile="sim.jsonl";rig.focus=new Vector2(999,999);
            method.Invoke(app,new object[]{rig});
            Assert.AreEqual(new Vector2(999,999),rig.focus);
        }

        [Test] public void Seeking_to_same_time_restores_identical_bus_state_from_either_direction()
        {
            Setup();
            app.Clock.Paused = true;
            app.SeekNormalized(.25);
            var first = app.Fleet.Views["bus"].Current;
            app.SeekNormalized(.75);
            app.SeekNormalized(.25);
            Assert.AreEqual(first, app.Fleet.Views["bus"].Current);
        }

        [Test] public void Seeking_to_invisible_vehicle_clears_selection_immediately()
        {
            Setup(90, 130);
            app.Fleet.Tick(100);
            panel.Select(app.Fleet.Views["bus"]);
            app.SeekNormalized(1);
            Assert.IsFalse(app.Fleet.Views["bus"].gameObject.activeSelf);
            Assert.IsNull(panel.Selected);
        }

        [Test] public void Controls_drive_pause_speed_restart_and_seek_without_feedback_loop()
        {
            Setup();
            var controls = Controls();
            var buttons = controls.GetComponentsInChildren<Button>();
            buttons.Single(b => b.name == "Pause").onClick.Invoke();
            Assert.IsTrue(app.Clock.Paused);
            buttons.Single(b => b.name == "Speed60").onClick.Invoke();
            Assert.AreEqual(60, app.Clock.Speed);
            Assert.IsTrue(app.Clock.Paused);
            var slider = controls.GetComponentInChildren<Slider>();
            slider.value = .75f;
            Assert.AreEqual(115, app.Clock.T);
            Assert.AreEqual(15, app.Fleet.Views["bus"].transform.position.x);
            buttons.Single(b => b.name == "Restart").onClick.Invoke();
            Assert.AreEqual(100, app.Clock.T);
            Assert.IsTrue(app.Clock.Paused);
            Assert.AreEqual(60, app.Clock.Speed);
            app.Clock.Seek(107.123456);
            controls.Refresh();
            Assert.AreEqual(107.123456, app.Clock.T, 1e-9);
            Assert.AreEqual(.3561728f, slider.value, 1e-6);
            buttons.Single(b => b.name == "Pause").onClick.Invoke();
            Assert.IsFalse(app.Clock.Paused);
        }

        [Test] public void Timeline_handle_stays_inside_track_height_without_covering_labels()
        {
            Setup();
            var controls = Controls();
            Canvas.ForceUpdateCanvases();
            var slider = controls.GetComponentInChildren<Slider>();
            Assert.LessOrEqual(slider.handleRect.rect.height, ((RectTransform)slider.transform).rect.height);
        }

        [Test] public void Single_instant_disables_timeline()
        {
            Setup(100, 100);
            var controls = Controls();
            var slider = controls.GetComponentInChildren<Slider>();
            Assert.IsFalse(slider.interactable);
            Assert.AreEqual(0, slider.value);
        }

        [Test] public void Captured_pointer_blocks_camera_and_clears_pending_world_click()
        {
            Setup();
            var controls = Controls();
            panel.Select(app.Fleet.Views["bus"]);
            var cameraObject = new GameObject("Input test camera", typeof(Camera), typeof(CameraRig));
            cameraObject.transform.SetParent(root.transform);
            cameraObject.transform.position = new Vector3(5, 6, 7);
            var initialPosition = cameraObject.transform.position;
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic;
            var gate = (ReplayPointerGate)typeof(ReplayControls).GetField("pointerGate", flags).GetValue(controls);
            gate.Update(true, true, true);
            foreach (bool held in new[] { true, false })
            {
                gate.Update(false, false, held);
                typeof(SelectionPanel).GetField("pressed", flags).SetValue(panel, true);
                typeof(CameraRig).GetMethod("Update", flags).Invoke(cameraObject.GetComponent<CameraRig>(), null);
                typeof(SelectionPanel).GetMethod("HandleClick", flags).Invoke(panel, null);
                Assert.AreEqual(initialPosition, cameraObject.transform.position);
                Assert.IsFalse((bool)typeof(SelectionPanel).GetField("pressed", flags).GetValue(panel));
                Assert.AreSame(app.Fleet.Views["bus"], panel.Selected);
            }
        }

        [Test] public void Pointer_capture_blocks_world_until_release_even_outside_ui()
        {
            var gate = new ReplayPointerGate();
            gate.Update( true, true, true);
            Assert.IsTrue(gate.BlocksWorldInput);
            gate.Update( false, false, true);
            Assert.IsTrue(gate.BlocksWorldInput);
            gate.Update( false, false, false);
            Assert.IsTrue(gate.BlocksWorldInput, "Release must not click through onto a bus");
            gate.Update( false, false, false);
            Assert.IsFalse(gate.BlocksWorldInput);
        }
    }
}
