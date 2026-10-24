// Execute in Play Mode. Two actual far -> near -> far transitions, full and policy rendering.
// No screenshots or disk writes inside the measured interval. Keep Game foreground for both trials.
var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
if(app==null||app.City==null||app.Buildings==null)throw new System.Exception("City and buildings required");
string folder=UnityEngine.Application.dataPath+"/../Logs/city_zoom_2026-10-24";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Preserve previous measurements; choose a new folder");
System.IO.Directory.CreateDirectory(folder);
var rig=UnityEngine.Camera.main.GetComponent<BusReplay.CameraRig>();var network=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>();
var benchmark=new UnityEngine.GameObject("City zoom benchmark").AddComponent<BusReplay.CityBenchmark>();
var near=new UnityEngine.Vector2(-977,-140);var far=app.City.Surface.Bounds.center;
int index=0,lastFrame=-1,observed=0,focused=0,maxDetails=0,pendingFrames=0;bool configured=false,active=false;double configuredAt=0,started=0;
var phases=new[]{new System.Collections.Generic.List<float>(8000),new System.Collections.Generic.List<float>(8000),new System.Collections.Generic.List<float>(8000),new System.Collections.Generic.List<float>(8000)};
System.Func<System.Collections.Generic.List<float>,object> summary=values=>new{count=values.Count,median_ms=values.Count>0?BusReplay.CityBenchmark.Percentile(values.ToArray(),.5):0,p95_ms=values.Count>0?BusReplay.CityBenchmark.Percentile(values.ToArray(),.95):0,max_ms=values.Count>0?System.Linq.Enumerable.Max(values):0};
System.Action save=()=>System.IO.File.WriteAllText(folder+"/status.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{index,active,configured,complete=index==2,mode=index==0?"full":"policy"}));
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
 if(!UnityEditor.EditorApplication.isPlaying||app==null){UnityEditor.EditorApplication.update-=tick;return;}
 if(active){
  double elapsed=UnityEngine.Time.realtimeSinceStartupAsDouble-started;
  float t=(float)System.Math.Max(0,elapsed-5);float fraction=t<10?t/10:t<20?1:t<30?1-(t-20)/10:0;
  rig.height=UnityEngine.Mathf.Exp(UnityEngine.Mathf.Lerp(UnityEngine.Mathf.Log(24800),UnityEngine.Mathf.Log(650),fraction));rig.focus=UnityEngine.Vector2.Lerp(far,near,fraction);
  if(UnityEngine.Time.frameCount!=lastFrame&&elapsed>=5){
   observed++;if(UnityEngine.Application.isFocused&&UnityEditorInternal.InternalEditorUtility.isApplicationActive)focused++;
   lastFrame=UnityEngine.Time.frameCount;maxDetails=System.Math.Max(maxDetails,app.City.DetailCount);
   if(app.City.HasPendingBuild||(network!=null&&network.HasPendingBuild))pendingFrames++;
   phases[System.Math.Min(3,(int)(t/10))].Add(UnityEngine.Time.unscaledDeltaTime*1000);
  }
  if(benchmark.Running)return;
  string name=index==0?"zoom_full":"zoom_policy";
  var context=new{name,valid=observed>0&&observed==focused,observed_frames=observed,focused_frames=focused,policy=app.Buildings.DistanceOptimization,
   max_detail_tiles=maxDetails,pending_build_frames=pendingFrames,end_detail_tiles=app.City.DetailCount,city_pending=app.City.HasPendingBuild,network_pending=network!=null&&network.HasPendingBuild,
   zoom_in=summary(phases[0]),near_hold=summary(phases[1]),zoom_out=summary(phases[2]),far_hold=summary(phases[3]),
   city_sha256=app.City.ManifestSha256,notes="Each measured phase 10s: logarithmic zoom in, near hold, logarithmic zoom out, far hold. Phase times observed by Editor update; samples may straddle boundaries by one frame."};
  System.IO.File.WriteAllText(folder+"/"+name+".context.json",Newtonsoft.Json.JsonConvert.SerializeObject(context,Newtonsoft.Json.Formatting.Indented));
  active=configured=false;index++;save();
  if(index==2){app.Clock.Paused=true;app.Buildings.SetDistanceOptimization(true);app.SetBusDisplayScale(2);UnityEditor.EditorApplication.update-=tick;return;}
 }
 if(!UnityEngine.Application.isFocused||!UnityEditorInternal.InternalEditorUtility.isApplicationActive)return;
 if(!configured){app.Clock.Paused=true;app.Clock.Speed=1;app.SeekNormalized(300/(app.Clock.TMax-app.Clock.TMin));app.SetBusDisplayScale(1);app.Buildings.Visible=true;app.Buildings.SetDistanceOptimization(index==1);app.City.SetMapStyle(true);rig.height=24800;rig.focus=far;rig.pitch=55;rig.yaw=0;configuredAt=UnityEngine.Time.realtimeSinceStartupAsDouble;configured=true;save();return;}
 if(UnityEngine.Time.realtimeSinceStartupAsDouble-configuredAt<3||app.City.HasPendingBuild||network==null||network.HasPendingBuild||app.City.DetailCount!=0)return;
 foreach(var values in phases)values.Clear();observed=focused=maxDetails=pendingFrames=0;lastFrame=-1;started=UnityEngine.Time.realtimeSinceStartupAsDouble;active=true;app.Clock.Paused=false;
 benchmark.Begin(folder+"/"+(index==0?"zoom_full":"zoom_policy")+".json",index==0?"zoom_full":"zoom_policy",40,5,false);save();
};UnityEditor.EditorApplication.update+=tick;save();return new{folder,trials=2,seconds_per_trial=45};
