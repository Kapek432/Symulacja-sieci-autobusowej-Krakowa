// Runtime diagnostic snippet for Unity MCP execute_code; not an Assets script.
var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
if(app==null || app.City==null || !app.City.Ready)throw new System.Exception("City/buildings not ready");

var network=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>();
var rig=UnityEngine.Camera.main.GetComponent<BusReplay.CameraRig>();
var benchmark=new UnityEngine.GameObject("Demo benchmark session").AddComponent<BusReplay.CityBenchmark>();
var folder=UnityEngine.Application.dataPath+"/../Logs/demo_sampling_keys_2026-10-24";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Choose a new output folder; previous measurements must be preserved");
System.IO.Directory.CreateDirectory(folder);
var specs=new[]{new {name="city537_near_sampling_keys",near=true,on=false},new {name="city537_far_sampling_keys",near=false,on=false}};
int index=0,attempt=0,focusedFrames=0,observedFrames=0,lastFrame=-1;
int gcStart=0;
int armFrame=-1;bool active=false;double trialStart=0;
var transitionFrames=new System.Collections.Generic.List<float>();int peakDetail=0;
string path=null;
System.Action saveStatus=()=>System.IO.File.WriteAllText(folder+"/status_city537.json",Newtonsoft.Json.JsonConvert.SerializeObject(new {index,total=specs.Length,active,attempt,trial=index<specs.Length?specs[index].name:"complete"}));
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
    if(!UnityEditor.EditorApplication.isPlaying || app==null){UnityEditor.EditorApplication.update-=tick;return;}
    if(active){
        if(UnityEngine.Time.frameCount!=lastFrame){
            transitionFrames.Add(UnityEngine.Time.unscaledDeltaTime*1000);peakDetail=System.Math.Max(peakDetail,app.City.DetailCount);
            observedFrames++;if(UnityEngine.Application.isFocused && UnityEditorInternal.InternalEditorUtility.isApplicationActive)focusedFrames++;
            lastFrame=UnityEngine.Time.frameCount;
        }
        if(benchmark.Running)return;
        var spec=specs[index];
        var meta=new {gc0_delta=System.GC.CollectionCount(0)-gcStart,spec.name,spec.near,peak_detail_tiles=peakDetail,end_lods=app.City.GetComponentsInChildren<BusReplay.CityTileView>().GroupBy(v=>v.Lod).Select(g=>new{lod=g.Key,count=g.Count()}).ToArray(),end_pending=app.City.HasPendingBuild,end_network_pending=network!=null&&network.HasPendingBuild,transition_window_s=35,transition_samples=transitionFrames.Count,transition_max_ms=transitionFrames.Count>0?transitionFrames.Max():0,transition_p95_ms=transitionFrames.Count>0?BusReplay.CityBenchmark.Percentile(transitionFrames.ToArray(),.95):0,buildings_visible=app.BuildingsVisible,focus_frames=focusedFrames,observed_frames=observedFrames,
            focus_fraction=observedFrames>0?(double)focusedFrames/observedFrames:0,valid=observedFrames>0 && focusedFrames==observedFrames,
            buildings=app.Buildings!=null?app.Buildings.BuildingCount:0,building_tiles=app.Buildings!=null?app.Buildings.GetComponentsInChildren<UnityEngine.MeshRenderer>().Length:0,
            layers=app.Layers.Select(l=>new {l.Source,tracks=l.Positions.Tracks.Count,visible=l.Fleet.VisibleCount,rendered=l.Fleet.RenderedCount,l.Metadata.RunId}).ToArray(),
            city_sha256=app.City.ManifestSha256,quality=UnityEngine.QualitySettings.names[UnityEngine.QualitySettings.GetQualityLevel()],
            vsync=UnityEngine.QualitySettings.vSyncCount,target_fps=UnityEngine.Application.targetFrameRate,baseline_commit="aa8a1a3d5bdb00076d473193a6cccc4c2e3b4c8e"};
        System.IO.File.WriteAllText(path+".context.json",Newtonsoft.Json.JsonConvert.SerializeObject(meta,Newtonsoft.Json.Formatting.Indented));
        active=false;if(meta.valid)index++;
        else {rig.focus=app.City.Surface.Bounds.center;rig.height=24800;rig.pitch=55;rig.yaw=0;app.Clock.Paused=true;armFrame=-1;}
        saveStatus();
        if(index==specs.Length){UnityEditor.EditorApplication.update-=tick;app.Clock.Paused=true;return;}
        if(attempt>=3 && !meta.valid){UnityEditor.EditorApplication.update-=tick;return;}
    }
    if(!UnityEngine.Application.isFocused || !UnityEditorInternal.InternalEditorUtility.isApplicationActive)return;
    if(index==0&&(app.City.HasPendingBuild||app.City.DetailCount!=0||network==null||network.HasPendingBuild)) {network=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>();return;}
    if(armFrame<0){armFrame=UnityEngine.Time.frameCount;return;}
    if(UnityEngine.Time.frameCount<armFrame+2)return;
    var next=specs[index];attempt++;
    app.Clock.Speed=1;app.Clock.Paused=false;app.SeekNormalized((app.Clock.TMin+300-app.Clock.TMin)/(app.Clock.TMax-app.Clock.TMin));
    app.SetBusDisplayScale(1);foreach(var layer in app.Layers)app.SetSourceVisible(layer.Source,true);
    app.City.SetMapStyle(true);if(app.Buildings!=null)app.Buildings.Visible=next.on;
    rig.focus=next.near?new UnityEngine.Vector2(-977,-140):app.City.Surface.Bounds.center;rig.height=next.near?650:24800;rig.pitch=55;rig.yaw=0;
    path=folder+"/"+next.name+"_attempt"+attempt+".json";
    transitionFrames.Clear();peakDetail=0;observedFrames=focusedFrames=0;lastFrame=UnityEngine.Time.frameCount;trialStart=UnityEngine.Time.realtimeSinceStartupAsDouble;active=true;
    gcStart=System.GC.CollectionCount(0);benchmark.Begin(path,next.name,30,5,false);saveStatus();
};
rig.focus=app.City.Surface.Bounds.center;rig.height=24800;rig.pitch=55;rig.yaw=0;app.Clock.Paused=true;
UnityEditor.EditorApplication.update+=tick;saveStatus();
return new {folder,trials=specs.Length,seconds_per_trial=35};
