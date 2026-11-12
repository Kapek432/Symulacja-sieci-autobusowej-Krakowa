// Play Mode. Records focus for every observed frame; no captures while measuring.
var controls=UnityEngine.Object.FindFirstObjectByType<MsipMeshProbeControls>();
if(controls==null||!UnityEditor.EditorApplication.isPlaying)throw new System.Exception("Play the MSIP probe first");
string folder=UnityEngine.Application.dataPath+"/../Logs/msip_mesh_probe_"+System.DateTime.UtcNow.ToString("yyyyMMdd_HHmmss");
if(System.IO.File.Exists(folder+"/complete.json"))throw new System.Exception("Preserve previous benchmark results");
System.IO.Directory.CreateDirectory(folder);
var benchmark=new UnityEngine.GameObject("MSIP frame sample").AddComponent<BusReplay.CityBenchmark>();
string[] views={"aerial","street"};int index=0,lastFrame=-1,observed=0,focused=0;bool running=false;
double start=0;UnityEngine.Vector3 position=UnityEngine.Vector3.zero;float maxDisplacement=0;
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
    if(!UnityEditor.EditorApplication.isPlaying||controls==null){UnityEditor.EditorApplication.update-=tick;return;}
    if(!running)
    {
        controls.SetView(views[index]);position=controls.ViewCamera.transform.position;
        observed=focused=0;lastFrame=-1;maxDisplacement=0;start=UnityEngine.Time.realtimeSinceStartupAsDouble;
        benchmark.Begin(folder+"/"+views[index]+".json",views[index],15,3,false);running=true;return;
    }
    if(UnityEngine.Time.realtimeSinceStartupAsDouble-start>=3&&lastFrame!=UnityEngine.Time.frameCount)
    {
        observed++;lastFrame=UnityEngine.Time.frameCount;
        if(UnityEngine.Application.isFocused&&UnityEditorInternal.InternalEditorUtility.isApplicationActive)focused++;
        maxDisplacement=UnityEngine.Mathf.Max(maxDisplacement,UnityEngine.Vector3.Distance(position,controls.ViewCamera.transform.position));
    }
    if(benchmark.Running)return;
    var context=new{view=views[index],observed_frames=observed,focused_frames=focused,max_camera_displacement_m=maxDisplacement,
        valid=observed>0&&observed==focused&&maxDisplacement<.001f,camera_position=new[]{position.x,position.y,position.z},
        tiles=58,triangles=255442,scope="isolated static patch, no replay, no streaming, unlit, existing editor settings"};
    System.IO.File.WriteAllText(folder+"/"+views[index]+".context.json",Newtonsoft.Json.JsonConvert.SerializeObject(context,Newtonsoft.Json.Formatting.Indented));
    index++;running=false;
    if(index==views.Length)
    {
        System.IO.File.WriteAllText(folder+"/complete.json","{\"complete\":true}");
        controls.SetView("aerial");UnityEditor.EditorApplication.update-=tick;
    }
};
UnityEditor.EditorApplication.update+=tick;
return new{folder,views,seconds_per_view=18};
