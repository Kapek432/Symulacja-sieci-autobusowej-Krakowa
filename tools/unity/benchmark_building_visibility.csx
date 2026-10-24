// Execute in Play Mode after probe_city_startup.csx completes. No screenshots during timed intervals.
var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
if(app==null||app.Buildings==null||app.City==null)throw new System.Exception("City/buildings required");
string folder=UnityEngine.Application.dataPath+"/../Logs/city_buildings_optimized_2026-10-24/trials";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Preserve previous measurements; choose a new folder");
System.IO.Directory.CreateDirectory(folder);
var rig=UnityEngine.Camera.main.GetComponent<BusReplay.CameraRig>();
var benchmark=new UnityEngine.GameObject("Building visibility benchmark").AddComponent<BusReplay.CityBenchmark>();
var specs=new[]{new{name="far_full",near=false,opt=false,move=false},new{name="far_policy",near=false,opt=true,move=false},
 new{name="near_full",near=true,opt=false,move=false},new{name="near_policy",near=true,opt=true,move=false},
 new{name="move_full",near=true,opt=false,move=true},new{name="move_policy",near=true,opt=true,move=true}};
int index=0,lastFrame=-1,observed=0,focused=0;bool active=false,configured=false;double configuredAt=0,trialStart=0;
System.Action save=()=>System.IO.File.WriteAllText(folder+"/status.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{index,active,configured,complete=index==specs.Length,trial=index<specs.Length?specs[index].name:"done"}));
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
 if(!UnityEditor.EditorApplication.isPlaying||app==null){UnityEditor.EditorApplication.update-=tick;return;}
 if(active){
  if(UnityEngine.Time.frameCount!=lastFrame&&UnityEngine.Time.realtimeSinceStartupAsDouble-trialStart>=5){observed++;if(UnityEngine.Application.isFocused&&UnityEditorInternal.InternalEditorUtility.isApplicationActive)focused++;lastFrame=UnityEngine.Time.frameCount;}
  if(benchmark.Running)return;
  var s=specs[index];var net=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>();
  var context=new{s.name,s.near,s.opt,s.move,observed_frames=observed,focused_frames=focused,valid=observed>0&&observed==focused,
   buildings=app.Buildings.BuildingCount,tiles=app.Buildings.TileCount,enabled_tiles=app.Buildings.EnabledTileCount,shadow_tiles=app.Buildings.ShadowTileCount,
   policy_enabled=app.Buildings.DistanceOptimization,city_pending=app.City.HasPendingBuild,network_pending=net!=null&&net.HasPendingBuild,
   city_sha256=app.City.ManifestSha256,quality=UnityEngine.QualitySettings.names[UnityEngine.QualitySettings.GetQualityLevel()],vsync=UnityEngine.QualitySettings.vSyncCount,target_fps=UnityEngine.Application.targetFrameRate};
  System.IO.File.WriteAllText(folder+"/"+s.name+".context.json",Newtonsoft.Json.JsonConvert.SerializeObject(context,Newtonsoft.Json.Formatting.Indented));
  index++;active=configured=false;save();
  if(index==specs.Length){app.Clock.Paused=true;app.Buildings.SetDistanceOptimization(true);app.SetBusDisplayScale(2);UnityEditor.EditorApplication.update-=tick;return;}
 }
 if(!UnityEngine.Application.isFocused||!UnityEditorInternal.InternalEditorUtility.isApplicationActive)return;
 var next=specs[index];
 if(!configured){
  app.Clock.Paused=true;app.Clock.Speed=1;app.SeekNormalized(300/(app.Clock.TMax-app.Clock.TMin));app.SetBusDisplayScale(1);
  app.Buildings.Visible=true;app.Buildings.SetDistanceOptimization(next.opt);app.City.SetMapStyle(true);
  rig.focus=next.near?new UnityEngine.Vector2(-977,-140):app.City.Surface.Bounds.center;rig.height=next.near?650:24800;rig.pitch=55;rig.yaw=0;
  configuredAt=UnityEngine.Time.realtimeSinceStartupAsDouble;configured=true;save();return;
 }
 var network=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>();
 if(UnityEngine.Time.realtimeSinceStartupAsDouble-configuredAt<3||app.City.HasPendingBuild||network==null||network.HasPendingBuild||
   (next.near?app.City.DetailCount!=32:app.City.DetailCount!=0))return;
 app.Clock.Paused=false;observed=focused=0;lastFrame=-1;active=true;trialStart=UnityEngine.Time.realtimeSinceStartupAsDouble;
 benchmark.Begin(folder+"/"+next.name+".json",next.name,30,5,next.move);save();
};
UnityEditor.EditorApplication.update+=tick;save();
return new{folder,trials=specs.Length,seconds_per_trial=35};
