// Uruchom w Play Mode po wczytaniu mapy. A/B dotyczy tego samego kadru i czasu replayu.
var app = UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
var presentation = UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayPresentation>();
var selection = UnityEngine.Object.FindFirstObjectByType<BusReplay.SelectionPanel>();
var rig = UnityEngine.Camera.main.GetComponent<BusReplay.CameraRig>();
if (app == null || presentation == null || (app.City != null && !app.City.Ready)) throw new System.Exception("Mapa niegotowa");
bool cityMode = app.Positions.Tracks.Count > 100;
var folder = UnityEngine.Application.dataPath + "/../Logs/presentation_20261028/" + (cityMode ? "city-paired" : "paired");
if (System.IO.Directory.Exists(folder)) throw new System.Exception("Zachowaj poprzedni pomiar; wybierz nowy katalog");
System.IO.Directory.CreateDirectory(folder);
app.Clock.Paused = true; app.SeekNormalized(.5);
rig.SetView(cityMode ? app.Surface.Bounds.center : new UnityEngine.Vector2(-740,-600), cityMode ? 7000 : 1700);
var focus = rig.focus;
var bus = UnityEngine.Object.FindObjectsByType<BusReplay.BusView>(UnityEngine.FindObjectsSortMode.None)
    .Where(b => b.Current.Visible && (b.Source == "obs" || !app.ShowSourceMarkers)).OrderBy(b => UnityEngine.Vector2.Distance(b.Current.Pos, focus)).First();
var benchmark = new UnityEngine.GameObject("Presentation A-B").AddComponent<BusReplay.CityBenchmark>();
var trials = cityMode ? new[] {false,true} : new[] {false,true,true,false};
int index=0,focused=0,frames=0,lastFrame=-1;
bool measuring=false;
string path=null;
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=> {
    if (!UnityEditor.EditorApplication.isPlaying || app==null) {UnityEditor.EditorApplication.update-=tick;return;}
    if (measuring)
    {
        if (UnityEngine.Time.frameCount!=lastFrame)
        {
            frames++; if (UnityEngine.Application.isFocused && UnityEditorInternal.InternalEditorUtility.isApplicationActive) focused++;
            lastFrame=UnityEngine.Time.frameCount;
        }
        if (benchmark.Running) return;
        var context=new {index,enabled=trials[index],focused_frames=focused,observed_frames=frames,valid=frames>0&&focused==frames,
            scene=UnityEngine.SceneManagement.SceneManager.GetActiveScene().name,
            vertices=presentation.RouteOverlay.GetComponent<UnityEngine.MeshFilter>().sharedMesh?.vertexCount??0,
            rebuilds=presentation.RouteOverlay.RebuildCount,actual_camera=UnityEngine.Camera.main.transform.position.ToString(),
            frame=UnityEngine.Time.frameCount,replay_time=app.Clock.T};
        System.IO.File.WriteAllText(path+".context.json",Newtonsoft.Json.JsonConvert.SerializeObject(context,Newtonsoft.Json.Formatting.Indented));
        measuring=false;index++;
        if (index==trials.Length) {UnityEditor.EditorApplication.update-=tick;presentation.gameObject.SetActive(true);selection.Select(bus);return;}
    }
    if (!UnityEngine.Application.isFocused || !UnityEditorInternal.InternalEditorUtility.isApplicationActive) return;
    presentation.gameObject.SetActive(trials[index]);selection.Select(trials[index]?bus:null);
    path=folder+"/"+index+"_"+(trials[index]?"on":"off")+".json";
    focused=frames=0;lastFrame=-1;measuring=true;
    benchmark.Begin(path,"presentation "+(trials[index]?"on":"off"),cityMode ? 15 : 20,5);
};
UnityEditor.EditorApplication.update+=tick;
return new {folder,trials=trials.Length,seconds=cityMode ? 40 : 100};
