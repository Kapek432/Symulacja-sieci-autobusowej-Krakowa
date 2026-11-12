// Play Mode, after initialization. No MCP queries or captures during each measured interval.
var demo=UnityEngine.Object.FindFirstObjectByType<MsipCorridorDemo>();
if(demo==null||!demo.Ready)throw new Exception("Corridor is not ready");
string folder=Application.dataPath+"/../Logs/msip_corridor_2026-11-12/trial_"+DateTime.UtcNow.ToString("HHmmss");
System.IO.Directory.CreateDirectory(folder);
var input=Newtonsoft.Json.Linq.JObject.Parse(System.IO.File.ReadAllText(Application.streamingAssetsPath+"/data/msip_179/camera_tour.json"));
var points=new System.Collections.Generic.List<Vector2>();foreach(var p in input["points"])points.Add(new Vector2((float)p[0],(float)p[1]));
var lengths=new double[points.Count];for(int i=1;i<points.Count;i++)lengths[i]=lengths[i-1]+Vector2.Distance(points[i-1],points[i]);
string[] labels={"dworzec","muzeum","kurdwanow","camera_tour"};int phase=0,last=-1,focused=0,observed=0;
long maxTexture=0,maxGeometry=0;int maxPending=0;bool configured=false,measuring=false;double setupAt=0,startAt=0;
var frames=new System.Collections.Generic.List<float>();var errors=new System.Collections.Generic.List<string>();
Application.LogCallback capture=(message,stack,type)=>{if(type==LogType.Error||type==LogType.Exception)errors.Add(message);};
Application.logMessageReceived+=capture;
UnityEditor.EditorApplication.CallbackFunction tick=null;
System.Action status=()=>System.IO.File.WriteAllText(folder+"/status.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{phase,label=phase<labels.Length?labels[phase]:"done",measuring,complete=phase==labels.Length}));
tick=()=>{
    if(!UnityEditor.EditorApplication.isPlaying||demo==null){UnityEditor.EditorApplication.update-=tick;Application.logMessageReceived-=capture;return;}
    var stream=demo.Stream;double now=Time.realtimeSinceStartupAsDouble;
    if(!configured)
    {
        demo.Clock.Paused=false;demo.Clock.Speed=5;
        demo.FocusPlace(phase<3?phase:0);demo.Rig.height=350;
        setupAt=now;configured=true;status();return;
    }
    if(!measuring)
    {
        if(now-setupAt<3||(stream.InFlight>0&&now-setupAt<12))return;
        frames.Clear();focused=observed=0;maxTexture=maxGeometry=0;maxPending=0;last=-1;startAt=now;measuring=true;status();return;
    }
    double elapsed=now-startAt,duration=phase<3?6:30;
    if(phase==3)
    {
        double distance=Math.Min(1,elapsed/duration)*lengths[lengths.Length-1];int i=1;while(i<lengths.Length-1&&lengths[i]<distance)i++;
        float f=lengths[i]>lengths[i-1]?(float)((distance-lengths[i-1])/(lengths[i]-lengths[i-1])):0;
        demo.Rig.focus=Vector2.Lerp(points[i-1],points[i],f);
    }
    if(last!=Time.frameCount)
    {
        last=Time.frameCount;observed++;if(Application.isFocused&&UnityEditorInternal.InternalEditorUtility.isApplicationActive)focused++;
        frames.Add(Time.unscaledDeltaTime*1000);maxTexture=Math.Max(maxTexture,stream.ReservedTextureBytes);maxGeometry=Math.Max(maxGeometry,stream.ReservedGeometryBytes);maxPending=Math.Max(maxPending,stream.InFlight);
    }
    if(elapsed<duration)return;
    var report=new{label=labels[phase],duration_s=duration,samples=frames.Count,observed_frames=observed,focused_frames=focused,
        focus_valid=observed>0&&observed==focused,median_ms=BusReplay.CityBenchmark.Percentile(frames.ToArray(),.5),p95_ms=BusReplay.CityBenchmark.Percentile(frames.ToArray(),.95),max_ms=frames.Max(),
        max_reserved_texture_bytes=maxTexture,max_reserved_mesh_bytes=maxGeometry,max_in_flight=maxPending,
        memory_valid=maxTexture<=stream.textureBudgetMiB*1048576L&&maxGeometry<=stream.geometryBudgetMiB*1048576L,
        resident=stream.ResidentCount,active=stream.ActiveCount,stream.LoadedTotal,stream.EvictedTotal,stream.Failures,stream.LastError,
        demo.Tracks,demo.InArea,demo.GroundTiles,width=Screen.width,height=Screen.height,gpu=SystemInfo.graphicsDeviceName,cpu=SystemInfo.processorType,
        vsync=QualitySettings.vSyncCount,target_fps=Application.targetFrameRate,unity=Application.unityVersion,errors=errors.ToArray()};
    System.IO.File.WriteAllText(folder+"/"+labels[phase]+".json",Newtonsoft.Json.JsonConvert.SerializeObject(report,Newtonsoft.Json.Formatting.Indented));
    phase++;configured=measuring=false;status();
    if(phase==labels.Length){demo.FocusPlace(1);demo.Clock.Speed=5;UnityEditor.EditorApplication.update-=tick;Application.logMessageReceived-=capture;}
};
UnityEditor.EditorApplication.update+=tick;status();return new{folder,phases=labels};
