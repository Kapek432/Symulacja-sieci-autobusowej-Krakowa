// Runtime diagnostic snippet for Unity MCP execute_code; not an Assets script.
var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
if(app==null || app.City==null || !app.City.Ready)throw new System.Exception("City/buildings not ready");

var network=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>();
if(network==null)throw new System.Exception("Network missing");
var pending=(System.Collections.Generic.HashSet<string>)typeof(BusReplay.CityNetworkView).GetField("dirty",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(network);
if(pending.Count!=0 || app.City.DetailCount!=0)throw new System.Exception("Wait for the initial far view: no detail tiles and all network chunks built");
var renderers=app.Fleet.GetComponentsInChildren<UnityEngine.Renderer>(true).Concat(app.City.GetComponentsInChildren<UnityEngine.Renderer>(true)).ToArray();
var saved=renderers.Select(r=>r.forceRenderingOff).ToArray();
var rig=UnityEngine.Camera.main.GetComponent<BusReplay.CameraRig>();
var benchmark=new UnityEngine.GameObject("Demo benchmark session").AddComponent<BusReplay.CityBenchmark>();
var folder=UnityEngine.Application.dataPath+"/../Logs/demo_layers_2026-10-23_rerun";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Choose a new output folder; previous measurements must be preserved");
System.IO.Directory.CreateDirectory(folder);
var specs=new[]{new {name="fleet_render_off",near=false,on=true},new {name="map_render_off",near=false,on=true},new {name="all_on_control",near=false,on=true}};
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
        var meta=new {spec.name,spec.near,hidden_layer=spec.name,controlled_renderers=renderers.Length,buildings_visible=app.BuildingsVisible,focus_frames=focusedFrames,observed_frames=observedFrames,
            focus_fraction=observedFrames>0?(double)focusedFrames/observedFrames:0,valid=observedFrames>0 && focusedFrames==observedFrames,
            buildings=app.Buildings!=null?app.Buildings.BuildingCount:0,building_tiles=app.Buildings!=null?app.Buildings.GetComponentsInChildren<UnityEngine.MeshRenderer>().Length:0,
            layers=app.Layers.Select(l=>new {l.Source,tracks=l.Positions.Tracks.Count,visible=l.Fleet.VisibleCount,rendered=l.Fleet.RenderedCount,l.Metadata.RunId}).ToArray(),
            city_sha256=app.City.ManifestSha256,quality=UnityEngine.QualitySettings.names[UnityEngine.QualitySettings.GetQualityLevel()],
            vsync=UnityEngine.QualitySettings.vSyncCount,target_fps=UnityEngine.Application.targetFrameRate,baseline_commit="aa8a1a3d5bdb00076d473193a6cccc4c2e3b4c8e"};
        System.IO.File.WriteAllText(path+".context.json",Newtonsoft.Json.JsonConvert.SerializeObject(meta,Newtonsoft.Json.Formatting.Indented));
        active=false;if(meta.valid)index++;
        saveStatus();
        if(index==specs.Length){UnityEditor.EditorApplication.update-=tick;app.Clock.Paused=true;for(int j=0;j<renderers.Length;j++)if(renderers[j]!=null)renderers[j].forceRenderingOff=saved[j];return;}
        if(attempt>=6 && !meta.valid){UnityEditor.EditorApplication.update-=tick;app.Clock.Paused=true;for(int j=0;j<renderers.Length;j++)if(renderers[j]!=null)renderers[j].forceRenderingOff=saved[j];return;}
    }
    if(!UnityEngine.Application.isFocused || !UnityEditorInternal.InternalEditorUtility.isApplicationActive)return;
    var next=specs[index];attempt++;
    app.Clock.Speed=1;app.Clock.Paused=false;app.SeekNormalized((app.Clock.TMin+300-app.Clock.TMin)/(app.Clock.TMax-app.Clock.TMin));
    app.SetBusDisplayScale(1);foreach(var layer in app.Layers)app.SetSourceVisible(layer.Source,true);
    app.City.SetMapStyle(true);for(int j=0;j<renderers.Length;j++)if(renderers[j]!=null)renderers[j].forceRenderingOff=saved[j] || (next.name=="fleet_render_off" && renderers[j].transform.IsChildOf(app.Fleet.transform)) || (next.name=="map_render_off" && renderers[j].transform.IsChildOf(app.City.transform));
    rig.focus=next.near?new UnityEngine.Vector2(-977,-140):app.City.Surface.Bounds.center;rig.height=next.near?650:24800;rig.pitch=55;rig.yaw=0;
    path=folder+"/"+next.name+"_attempt"+attempt+".json";
    observedFrames=focusedFrames=0;lastFrame=-1;trialStart=UnityEngine.Time.realtimeSinceStartupAsDouble;active=true;
    benchmark.Begin(path,next.name,20,5,false);saveStatus();
};
app.Clock.Paused=true;rig.focus=app.City.Surface.Bounds.center;rig.height=24800;rig.pitch=55;rig.yaw=0;
UnityEditor.EditorApplication.update+=tick;saveStatus();
return new {folder,trials=specs.Length,seconds_per_trial=25};
