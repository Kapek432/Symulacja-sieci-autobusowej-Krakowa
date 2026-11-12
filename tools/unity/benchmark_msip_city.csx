// Play Mode. Zmiany kamery według czasu rzeczywistego; bez zapytań/capture w przedziale pomiaru.
var demo=UnityEngine.Object.FindFirstObjectByType<MsipCorridorDemo>();
if(demo==null||!demo.Ready||!demo.wholeCity)throw new Exception("Uruchom i wczytaj MsipCity");
string folder=Application.dataPath+"/../Logs/msip_city_2026-11-12/trial_"+DateTime.UtcNow.ToString("HHmmss");
System.IO.Directory.CreateDirectory(folder);
string[] labels={"city","museum","nowa_huta","zoom_tour"};
var places=new[]{Vector2.zero,new Vector2(-950,-155),new Vector2(8500,2300)};
float[] heights={22000,350,600};
var tour=new[]{new Vector3(-950,350,-155),new Vector3(2000,20000,1000),new Vector3(8500,600,2300),new Vector3(1500,18000,-1000),new Vector3(1500,400,-6000),new Vector3(-5000,600,2500)};
int phase=0,last=-1,focused=0,observed=0,maxPending=0,maxActive=0;long maxTexture=0,maxGeometry=0;
bool configured=false,measuring=false;double setupAt=0,startAt=0;
var frames=new System.Collections.Generic.List<float>();var errors=new System.Collections.Generic.List<string>();
Application.LogCallback capture=(message,stack,type)=>{if(type==LogType.Error||type==LogType.Exception)errors.Add(message);};Application.logMessageReceived+=capture;
UnityEditor.EditorApplication.CallbackFunction tick=null;
Action status=()=>System.IO.File.WriteAllText(folder+"/status.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{phase,label=phase<labels.Length?labels[phase]:"done",measuring,complete=phase==labels.Length}));
tick=()=>
{
    if(!UnityEditor.EditorApplication.isPlaying||demo==null){UnityEditor.EditorApplication.update-=tick;Application.logMessageReceived-=capture;return;}
    double now=Time.realtimeSinceStartupAsDouble;var stream=demo.Stream;
    if(!configured)
    {
        demo.Clock.Speed=10;demo.Clock.Paused=false;
        if(phase==0)demo.FocusCity();else if(phase<3)demo.Rig.SetView(places[phase],heights[phase]);
        else demo.Rig.SetView(new Vector2(tour[0].x,tour[0].z),tour[0].y);
        setupAt=now;configured=true;status();return;
    }
    if(!measuring)
    {
        if(!Application.isFocused||!UnityEditorInternal.InternalEditorUtility.isApplicationActive){setupAt=now;return;}
        if(now-setupAt<4||(stream.InFlight>0&&now-setupAt<20))return;
        frames.Clear();focused=observed=maxPending=maxActive=0;maxTexture=maxGeometry=0;last=-1;startAt=now;measuring=true;status();return;
    }
    double elapsed=now-startAt,duration=phase<3?8:45;
    if(phase==3)
    {
        float step=Mathf.Clamp01((float)(elapsed/duration))*(tour.Length-1);int i=Mathf.Min(tour.Length-2,(int)step);float f=step-i;
        demo.Rig.focus=Vector2.Lerp(new Vector2(tour[i].x,tour[i].z),new Vector2(tour[i+1].x,tour[i+1].z),f);
        demo.Rig.height=Mathf.Exp(Mathf.Lerp(Mathf.Log(tour[i].y),Mathf.Log(tour[i+1].y),f));
    }
    if(last!=Time.frameCount)
    {
        last=Time.frameCount;observed++;if(Application.isFocused&&UnityEditorInternal.InternalEditorUtility.isApplicationActive)focused++;
        frames.Add(Time.unscaledDeltaTime*1000);maxTexture=Math.Max(maxTexture,stream.ReservedTextureBytes);maxGeometry=Math.Max(maxGeometry,stream.ReservedGeometryBytes);
        maxPending=Math.Max(maxPending,stream.InFlight);maxActive=Math.Max(maxActive,stream.ActiveCount);
    }
    if(elapsed<duration)return;
    var report=new{label=labels[phase],duration_s=duration,samples=frames.Count,focused_frames=focused,focus_valid=observed>0&&observed==focused,
        median_ms=BusReplay.CityBenchmark.Percentile(frames.ToArray(),.5),p95_ms=BusReplay.CityBenchmark.Percentile(frames.ToArray(),.95),max_ms=frames.Max(),
        max_reserved_texture_bytes=maxTexture,max_reserved_mesh_bytes=maxGeometry,max_in_flight=maxPending,max_active=maxActive,
        memory_valid=maxTexture<=stream.textureBudgetMiB*1048576L&&maxGeometry<=stream.geometryBudgetMiB*1048576L,
        stream.LoadedTotal,stream.EvictedTotal,stream.Failures,stream.LastError,demo.Tracks,demo.InArea,demo.GroundTiles,demo.StartupSeconds,demo.StartupMaxFrameMs,
        time=demo.Clock.T,speed=demo.Clock.Speed,visible_tracks=demo.Fleet.VisibleCount,fleet_frustum_count_before_msip_mask=demo.Fleet.RenderedCount,width=Screen.width,height=Screen.height,gpu=SystemInfo.graphicsDeviceName,ram_mb=SystemInfo.systemMemorySize,
        vsync=QualitySettings.vSyncCount,target_fps=Application.targetFrameRate,unity=Application.unityVersion,errors=errors.ToArray()};
    System.IO.File.WriteAllText(folder+"/"+labels[phase]+".json",Newtonsoft.Json.JsonConvert.SerializeObject(report,Newtonsoft.Json.Formatting.Indented));
    phase++;configured=measuring=false;status();
    if(phase==labels.Length){demo.FocusCity();demo.Clock.Paused=true;UnityEditor.EditorApplication.update-=tick;Application.logMessageReceived-=capture;}
};
UnityEditor.EditorApplication.update+=tick;status();return folder;
