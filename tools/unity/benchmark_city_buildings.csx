// Diagnostic: load full-city LoD1 into the current Play session and compare visibility.
// Does not save the scene. Preserve reports; choose a new folder for every rerun.
// For this historical load/on/off probe, enter Play with loadBuildings temporarily disabled.
var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
if(app==null||app.City==null||!app.City.Ready)throw new System.Exception("City not ready");
string folder=UnityEngine.Application.dataPath+"/../Logs/city_buildings_2026-10-24";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Preserve previous benchmark");
if(app.Buildings!=null)throw new System.Exception("Restart Play without buildings before this diagnostic");
string package=UnityEngine.Application.streamingAssetsPath+"/data/buildings_krakow/buildings.json";
if(!System.IO.File.Exists(package))throw new System.Exception("Export not ready");
var timer=System.Diagnostics.Stopwatch.StartNew();
typeof(BusReplay.ReplayApp).GetMethod("LoadBuildings",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).Invoke(app,new object[]{package});
timer.Stop();
if(app.Buildings==null)throw new System.Exception("Buildings failed to load");
app.Buildings.SetDistanceOptimization(false); // Reproduce full-geometry on/off even with a newer manifest.
var button=System.Array.Find(UnityEngine.Object.FindObjectsByType<UnityEngine.UI.Button>(UnityEngine.FindObjectsSortMode.None),b=>b.name=="BuildingsToggle");
button.interactable=true;
var renderers=app.Buildings.GetComponentsInChildren<UnityEngine.MeshRenderer>();
long meshBytes=0;foreach(var f in app.Buildings.GetComponentsInChildren<UnityEngine.MeshFilter>())meshBytes+=UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(f.sharedMesh);
var rig=UnityEngine.Camera.main.GetComponent<BusReplay.CameraRig>();
var bench=new UnityEngine.GameObject("City LoD1 diagnostic").AddComponent<BusReplay.CityBenchmark>();
System.IO.Directory.CreateDirectory(folder);
var specs=new[]{new{name="far_off",near=false,on=false},new{name="far_on",near=false,on=true},new{name="near_off",near=true,on=false},new{name="near_on",near=true,on=true}};
int index=0,lastFrame=-1,observed=0,focused=0;bool active=false,screenshot1=false,screenshot2=false;double trialStart=0;
System.Action save=()=>System.IO.File.WriteAllText(folder+"/status.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{index,active,complete=index==specs.Length,trial=index<specs.Length?specs[index].name:"done"}));
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
 if(!UnityEditor.EditorApplication.isPlaying||app==null){UnityEditor.EditorApplication.update-=tick;return;}
 if(active){
  double elapsed=UnityEngine.Time.realtimeSinceStartupAsDouble-trialStart;
  if(UnityEngine.Time.frameCount!=lastFrame&&elapsed>=5){observed++;if(UnityEngine.Application.isFocused&&UnityEditorInternal.InternalEditorUtility.isApplicationActive)focused++;lastFrame=UnityEngine.Time.frameCount;}
  if(!screenshot1&&elapsed>=8){UnityEngine.ScreenCapture.CaptureScreenshot(folder+"/"+specs[index].name+"_a.png");screenshot1=true;}
  if(!screenshot2&&elapsed>=16){UnityEngine.ScreenCapture.CaptureScreenshot(folder+"/"+specs[index].name+"_b.png");screenshot2=true;}
  if(bench.Running)return;
  var s=specs[index];
  System.IO.File.WriteAllText(folder+"/"+s.name+".context.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{s.name,s.near,buildings_visible=app.BuildingsVisible,buildings=app.Buildings.BuildingCount,building_tiles=renderers.Length,building_mesh_bytes=meshBytes,buildings_load_ms=timer.Elapsed.TotalMilliseconds,observed_frames=observed,focused_frames=focused,valid=observed>0&&observed==focused,city_sha256=app.City.ManifestSha256,network_pending=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>().HasPendingBuild,city_pending=app.City.HasPendingBuild},Newtonsoft.Json.Formatting.Indented));
  index++;active=false;save();
  if(index==specs.Length){UnityEditor.EditorApplication.update-=tick;app.Clock.Paused=true;app.Buildings.Visible=true;app.SetBusDisplayScale(2);return;}
 }
 if(!UnityEngine.Application.isFocused||!UnityEditorInternal.InternalEditorUtility.isApplicationActive)return;
 var next=specs[index];app.Clock.Speed=1;app.Clock.Paused=false;app.SeekNormalized(300/(app.Clock.TMax-app.Clock.TMin));app.SetBusDisplayScale(1);app.City.SetMapStyle(true);app.Buildings.Visible=next.on;
 rig.focus=next.near?new UnityEngine.Vector2(-977,-140):app.City.Surface.Bounds.center;rig.height=next.near?650:24800;rig.pitch=55;rig.yaw=0;
 observed=focused=0;lastFrame=-1;screenshot1=screenshot2=false;trialStart=UnityEngine.Time.realtimeSinceStartupAsDouble;active=true;
 bench.Begin(folder+"/"+next.name+".json",next.name,30,5,false);save();
};
UnityEditor.EditorApplication.update+=tick;save();
return new{folder,buildings=app.Buildings.BuildingCount,tiles=renderers.Length,meshBytes,load_ms=timer.Elapsed.TotalMilliseconds};
