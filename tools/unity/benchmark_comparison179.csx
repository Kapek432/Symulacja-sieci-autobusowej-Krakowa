// Runtime diagnostic snippet for Unity MCP execute_code; not an Assets script.
var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
if(app==null || app.City==null || !app.City.Ready || app.Buildings==null)throw new System.Exception("City/buildings not ready");

var rig=UnityEngine.Camera.main.GetComponent<BusReplay.CameraRig>();
var benchmark=new UnityEngine.GameObject("Demo benchmark session").AddComponent<BusReplay.CityBenchmark>();
var folder=UnityEngine.Application.dataPath+"/../Logs/demo_comparison179_rerun";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Choose a new output folder; previous measurements must be preserved");
System.IO.Directory.CreateDirectory(folder);
var specs=new[]{
    new {name="179_near_on_r1",near=true,on=true},new {name="179_near_off_r1",near=true,on=false},
    new {name="179_far_on_r1",near=false,on=true},new {name="179_far_off_r1",near=false,on=false},
    new {name="179_near_off_r2",near=true,on=false},new {name="179_near_on_r2",near=true,on=true},
    new {name="179_far_off_r2",near=false,on=false},new {name="179_far_on_r2",near=false,on=true}};
int index=0,attempt=0,focusedFrames=0,observedFrames=0,lastFrame=-1;
bool active=false;double trialStart=0;
string path=null;
System.Action saveStatus=()=>System.IO.File.WriteAllText(folder+"/status.json",Newtonsoft.Json.JsonConvert.SerializeObject(new {index,total=specs.Length,active,attempt,trial=index<specs.Length?specs[index].name:"complete"}));
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
    if(!UnityEditor.EditorApplication.isPlaying || app==null){UnityEditor.EditorApplication.update-=tick;return;}
    if(active){
        if(UnityEngine.Time.frameCount!=lastFrame && UnityEngine.Time.realtimeSinceStartupAsDouble-trialStart>=5){
            observedFrames++;if(UnityEngine.Application.isFocused && UnityEditorInternal.InternalEditorUtility.isApplicationActive)focusedFrames++;
            lastFrame=UnityEngine.Time.frameCount;
        }
        if(benchmark.Running)return;
        var spec=specs[index];
        var meta=new {spec.name,spec.near,buildings_visible=app.BuildingsVisible,focus_frames=focusedFrames,observed_frames=observedFrames,
            focus_fraction=observedFrames>0?(double)focusedFrames/observedFrames:0,valid=observedFrames>0 && focusedFrames==observedFrames,
            buildings=app.Buildings.BuildingCount,building_tiles=app.Buildings.GetComponentsInChildren<UnityEngine.MeshRenderer>().Length,
            layers=app.Layers.Select(l=>new {l.Source,tracks=l.Positions.Tracks.Count,visible=l.Fleet.VisibleCount,rendered=l.Fleet.RenderedCount,l.Metadata.RunId}).ToArray(),
            city_sha256=app.City.ManifestSha256,quality=UnityEngine.QualitySettings.names[UnityEngine.QualitySettings.GetQualityLevel()],
            vsync=UnityEngine.QualitySettings.vSyncCount,target_fps=UnityEngine.Application.targetFrameRate,baseline_commit="aa8a1a3d5bdb00076d473193a6cccc4c2e3b4c8e"};
        System.IO.File.WriteAllText(path+".context.json",Newtonsoft.Json.JsonConvert.SerializeObject(meta,Newtonsoft.Json.Formatting.Indented));
        active=false;if(meta.valid)index++;
        saveStatus();
        if(index==specs.Length){UnityEditor.EditorApplication.update-=tick;app.Clock.Paused=true;return;}
        if(attempt>=3 && !meta.valid){UnityEditor.EditorApplication.update-=tick;return;}
    }
    if(!UnityEngine.Application.isFocused || !UnityEditorInternal.InternalEditorUtility.isApplicationActive)return;
    var next=specs[index];attempt++;
    app.Clock.Speed=1;app.Clock.Paused=false;app.SeekNormalized((app.Clock.TMin+300-app.Clock.TMin)/(app.Clock.TMax-app.Clock.TMin));
    app.SetBusDisplayScale(2);foreach(var layer in app.Layers)app.SetSourceVisible(layer.Source,true);
    app.City.SetMapStyle(true);app.Buildings.Visible=next.on;
    rig.focus=next.near?new UnityEngine.Vector2(-977,-140):app.City.Surface.Bounds.center;rig.height=next.near?650:7200;rig.pitch=55;rig.yaw=0;
    path=folder+"/"+next.name+"_attempt"+attempt+".json";
    observedFrames=focusedFrames=0;lastFrame=-1;trialStart=UnityEngine.Time.realtimeSinceStartupAsDouble;active=true;
    benchmark.Begin(path,next.name,30,5,false);saveStatus();
};
UnityEditor.EditorApplication.update+=tick;saveStatus();
return new {folder,trials=specs.Length,seconds_per_trial=35};
