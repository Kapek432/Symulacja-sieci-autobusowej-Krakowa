// Diagnostic CPU Profiler view sampling; overhead means this is not an FPS benchmark.
var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
if(app==null||app.City==null||!app.City.Ready)throw new System.Exception("Wait for city readiness");
var network=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>();
var rig=Camera.main.GetComponent<BusReplay.CameraRig>();
var folder=Application.dataPath+"/../Logs/demo_slow_frames_2026-10-24";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Choose a fresh output folder");
System.IO.Directory.CreateDirectory(folder);
bool previousProfiler=UnityEditorInternal.ProfilerDriver.enabled;
bool previousCpu=UnityEditorInternal.ProfilerDriver.IsAreaEnabled(UnityEngine.Profiling.ProfilerArea.CPU);
var rows=new System.Collections.Generic.List<object>();
var frameTimes=new System.Collections.Generic.List<float>();
int stage=0,arm=-1,last=-1,focused=0,frames=0;double started=0;
rig.focus=app.City.Surface.Bounds.center;rig.height=24800;rig.pitch=55;rig.yaw=0;app.Clock.Paused=true;
System.Action restore=()=>{UnityEditorInternal.ProfilerDriver.enabled=previousProfiler;UnityEditorInternal.ProfilerDriver.SetAreaEnabled(UnityEngine.Profiling.ProfilerArea.CPU,previousCpu);};
System.Action status=()=>System.IO.File.WriteAllText(folder+"/status.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{stage,frames,focused}));
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
 try {
  if(!UnityEditor.EditorApplication.isPlaying||app==null){UnityEditor.EditorApplication.update-=tick;restore();return;}
  if(stage==0){
   if(!Application.isFocused||!UnityEditorInternal.InternalEditorUtility.isApplicationActive||app.City.HasPendingBuild||app.City.DetailCount!=0||network==null||network.HasPendingBuild)return;
   UnityEditorInternal.ProfilerDriver.SetAreaEnabled(UnityEngine.Profiling.ProfilerArea.CPU,true);
   UnityEditorInternal.ProfilerDriver.enabled=true;arm=Time.frameCount;stage=1;status();return;
  }
  if(stage==1){
   if(Time.frameCount<arm+2)return;
   rig.focus=new Vector2(-977,-140);rig.height=650;app.Clock.Speed=1;app.Clock.Paused=false;app.SeekNormalized(300/(app.Clock.TMax-app.Clock.TMin));
   started=Time.realtimeSinceStartupAsDouble;last=UnityEditorInternal.ProfilerDriver.lastFrameIndex;stage=2;status();return;
  }
  int frame=UnityEditorInternal.ProfilerDriver.lastFrameIndex;
  if(frame!=last&&frame>=0){
   last=frame;
   using(var v=UnityEditorInternal.ProfilerDriver.GetRawFrameDataView(frame,0)){
    if(v.valid){
     frames++;bool focus=Application.isFocused&&UnityEditorInternal.InternalEditorUtility.isApplicationActive;if(focus)focused++;
     frameTimes.Add(v.frameTimeMs);
     if(v.frameTimeMs>=30){
      var watch=System.Diagnostics.Stopwatch.StartNew();
      var heavy=new System.Collections.Generic.List<System.Tuple<string,string,float,float>>();
      var parents=new System.Collections.Generic.List<int>();var ends=new System.Collections.Generic.List<int>();float playerMs=0;
      for(int i=0;i<v.sampleCount;i++){
       while(ends.Count>0&&i>ends[ends.Count-1]){ends.RemoveAt(ends.Count-1);parents.RemoveAt(parents.Count-1);}
       float total=v.GetSampleTimeMs(i);
       if(parents.Count==1&&v.GetSampleName(i)=="PlayerLoop")playerMs+=total;int end=i+v.GetSampleChildrenCountRecursive(i);float self=total;
       for(int child=i+1;child<=end;child+=v.GetSampleChildrenCountRecursive(child)+1)self-=v.GetSampleTimeMs(child);
       if(self>=1||total>=10){string name=v.GetSampleName(i);
        heavy.Add(System.Tuple.Create(name,parents.Count>0?v.GetSampleName(parents[parents.Count-1]):null,total,self));}
       if(end>i){parents.Add(i);ends.Add(end);}
      }
      rows.Add(new{frame,elapsed_s=Time.realtimeSinceStartupAsDouble-started,focused=focus,frame_ms=v.frameTimeMs,player_ms=playerMs,
       observer_ms=watch.Elapsed.TotalMilliseconds,details=app.City.DetailCount,map_pending=app.City.HasPendingBuild,network_pending=network.HasPendingBuild,
       samples=heavy.OrderByDescending(x=>x.Item4).Take(20).Select(x=>new{name=x.Item1,parent=x.Item2,total_ms=x.Item3,self_ms=x.Item4}).ToArray()});
     }
    }
   }
  }
  if(Time.realtimeSinceStartupAsDouble-started<35)return;
  UnityEditor.EditorApplication.update-=tick;restore();app.Clock.Paused=true;stage=3;
  var report=new{kind="diagnostic CPU Profiler view sampling; includes EditorLoop and observer overhead; not normal FPS benchmark",frames,focused,valid=frames>0&&frames==focused,
   frame_max_ms=frameTimes.Count>0?frameTimes.Max():0,details=app.City.DetailCount,map_pending=app.City.HasPendingBuild,network_pending=network.HasPendingBuild,slow_frames=rows};
  System.IO.File.WriteAllText(folder+"/slow_frames.json",Newtonsoft.Json.JsonConvert.SerializeObject(report,Newtonsoft.Json.Formatting.Indented));status();
 } catch(System.Exception e){UnityEditor.EditorApplication.update-=tick;restore();stage=-1;System.IO.File.WriteAllText(folder+"/error.txt",e.ToString());status();}
};
UnityEditor.EditorApplication.update+=tick;status();return folder;
