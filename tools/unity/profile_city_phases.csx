var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
var city=app.City;
var network=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>();
if(!city.Ready||network==null)throw new System.Exception("Wait for city readiness");
var folder=Application.dataPath+"/../Logs/demo_network_phases_repeat_2026-10-23";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Choose a new folder");
System.IO.Directory.CreateDirectory(folder);
var flags=System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic;
var pendingField=typeof(BusReplay.CityView).GetField("pending",flags);
var uploadField=typeof(BusReplay.CityTileTransition).GetField("upload",flags);
var dirtyField=typeof(BusReplay.CityNetworkView).GetField("dirty",flags);
var rig=Camera.main.GetComponent<BusReplay.CameraRig>();
var rows=new System.Collections.Generic.List<object>();
var mapTimes=new System.Collections.Generic.List<float>();
var networkTimes=new System.Collections.Generic.List<float>();
var activeNetworkTimes=new System.Collections.Generic.List<float>();
var frameTimes=new System.Collections.Generic.List<float>();
bool active=false,cityEnabled=city.enabled,networkEnabled=network.enabled;
int armFrame=-1,lastFrame=-1,focused=0,frames=0,lastGc=System.GC.CollectionCount(0);
double started=0;
rig.focus=city.Surface.Bounds.center;rig.height=24800;rig.pitch=55;rig.yaw=0;app.Clock.Paused=true;
System.Action save=()=>System.IO.File.WriteAllText(folder+"/status.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{active,frames,focused}));
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
 if(!UnityEditor.EditorApplication.isPlaying||app==null){UnityEditor.EditorApplication.update-=tick;if(city!=null)city.enabled=cityEnabled;if(network!=null)network.enabled=networkEnabled;return;}
 if(!active){
  if(!Application.isFocused||!UnityEditorInternal.InternalEditorUtility.isApplicationActive)return;
  if(city.HasPendingBuild||city.DetailCount!=0||network.HasPendingBuild)return;
  if(armFrame<0){armFrame=Time.frameCount;return;}
  if(Time.frameCount<armFrame+2)return;
  city.enabled=false;network.enabled=false;active=true;lastFrame=Time.frameCount;started=Time.realtimeSinceStartupAsDouble;
  rig.focus=new Vector2(-977,-140);rig.height=650;
  app.Clock.Speed=1;app.Clock.Paused=false;app.SeekNormalized(300/(app.Clock.TMax-app.Clock.TMin));save();return;
 }
 if(Time.frameCount==lastFrame)return;
 lastFrame=Time.frameCount;frames++;if(Application.isFocused&&UnityEditorInternal.InternalEditorUtility.isApplicationActive)focused++;
 var pending=pendingField.GetValue(city) as BusReplay.CityTileTransition;
 var upload=pending!=null?uploadField.GetValue(pending):null;
 string phase=pending==null?"select/plan":upload==null?"prepare/wait":upload.GetType().Name+":"+upload.GetType().GetField("<>1__state",flags).GetValue(upload);
 int dirtyBefore=((System.Collections.Generic.HashSet<string>)dirtyField.GetValue(network)).Count;
 bool networkWork=network.HasPendingBuild;
 var watch=System.Diagnostics.Stopwatch.StartNew();city.Tick(Camera.main);float mapMs=(float)watch.Elapsed.TotalMilliseconds;
 watch.Restart();network.RefreshIncremental();float networkMs=(float)watch.Elapsed.TotalMilliseconds;
 float frameMs=Time.unscaledDeltaTime*1000;
 mapTimes.Add(mapMs);networkTimes.Add(networkMs);if(networkWork)activeNetworkTimes.Add(networkMs);frameTimes.Add(frameMs);
 int gc=System.GC.CollectionCount(0);
 if(mapMs>8||networkMs>8||frameMs>30||gc!=lastGc)rows.Add(new{frame=lastFrame,elapsed=Time.realtimeSinceStartupAsDouble-started,phase,map_ms=mapMs,network_ms=networkMs,frame_ms=frameMs,gc0_delta=gc-lastGc,details=city.DetailCount,dirty_before=dirtyBefore});
 lastGc=gc;
 if(Time.realtimeSinceStartupAsDouble-started<35)return;
 UnityEditor.EditorApplication.update-=tick;city.enabled=cityEnabled;network.enabled=networkEnabled;app.Clock.Paused=true;active=false;
 var report=new{kind="diagnostic manual main-thread driver; not a normal FPS benchmark",frames,focused,valid=frames>0&&frames==focused,map_max_ms=mapTimes.Max(),map_p95_ms=BusReplay.CityBenchmark.Percentile(mapTimes.ToArray(),.95),network_max_ms=networkTimes.Max(),network_work_samples=activeNetworkTimes.Count,network_work_max_ms=activeNetworkTimes.Count>0?activeNetworkTimes.Max():0,network_p95_ms=BusReplay.CityBenchmark.Percentile(networkTimes.ToArray(),.95),frame_max_ms=frameTimes.Max(),frame_p95_ms=BusReplay.CityBenchmark.Percentile(frameTimes.ToArray(),.95),details=city.DetailCount,pending=city.HasPendingBuild,slow_frames=rows};
 System.IO.File.WriteAllText(folder+"/phases.json",Newtonsoft.Json.JsonConvert.SerializeObject(report,Newtonsoft.Json.Formatting.Indented));save();
};
UnityEditor.EditorApplication.update+=tick;save();return folder;
