// Execute in Edit Mode. Uses the existing DisableDomainReload setting; never changes it.
if(UnityEditor.EditorApplication.isPlaying)throw new System.Exception("Stop Play before measuring full startup");
if(!UnityEditor.EditorSettings.enterPlayModeOptionsEnabled||
 (UnityEditor.EditorSettings.enterPlayModeOptions&UnityEditor.EnterPlayModeOptions.DisableDomainReload)==0)
 throw new System.Exception("This diagnostic needs existing DisableDomainReload; settings were not changed");
string folder=UnityEngine.Application.dataPath+"/../Logs/city_buildings_optimized_2026-10-24";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Choose a new folder and preserve old measurements");
System.IO.Directory.CreateDirectory(folder);
double started=-1,firstApp=-1,firstMap=-1,firstComplete=-1;int stable=0,observed=0,focused=0,lastFrame=-1;
System.Action<string> status=s=>System.IO.File.WriteAllText(folder+"/startup_status.json",s);
status("waiting_for_active_editor");
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
 if(started<0){if(!UnityEditorInternal.InternalEditorUtility.isApplicationActive)return;started=UnityEditor.EditorApplication.timeSinceStartup;status("starting_play");UnityEditor.EditorApplication.isPlaying=true;return;}
 double elapsed=UnityEditor.EditorApplication.timeSinceStartup-started;
 if(elapsed>180){status("timeout");UnityEditor.EditorApplication.update-=tick;return;}
 if(!UnityEditor.EditorApplication.isPlaying)return;
 var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
 if(app==null||app.Clock==null||app.Fleet==null)return;
 if(firstApp<0)firstApp=elapsed;
 if(app.City!=null&&app.City.Ready&&firstMap<0)firstMap=elapsed;
 var network=UnityEngine.Object.FindFirstObjectByType<BusReplay.CityNetworkView>();
 bool ready=app.City!=null&&app.City.Ready&&!app.City.HasPendingBuild&&network!=null&&!network.HasPendingBuild;
 if(UnityEngine.Time.frameCount==lastFrame)return;lastFrame=UnityEngine.Time.frameCount;
 observed++;if(UnityEngine.Application.isFocused&&UnityEditorInternal.InternalEditorUtility.isApplicationActive)focused++;
 if(ready){if(firstComplete<0)firstComplete=elapsed;stable++;}else{stable=0;firstComplete=-1;}
 if(stable<30)return;
 var result=new{scene=UnityEngine.SceneManagement.SceneManager.GetActiveScene().name,first_app_ms=firstApp*1000,first_overview_ms=firstMap*1000,
 fully_ready_ms=firstComplete*1000,confirmed_after_ms=elapsed*1000,stable_frames=stable,observed_frames=observed,focused_frames=focused,
 focus_valid=observed>0&&focused==observed,buildings=app.Buildings!=null?app.Buildings.BuildingCount:0,
 buildings_policy=app.Buildings!=null&&app.Buildings.DistanceOptimization,building_tiles_enabled=app.Buildings!=null?app.Buildings.EnabledTileCount:0,
 overview_tiles=app.City.OverviewCount,detail_tiles=app.City.DetailCount,city_sha256=app.City.ManifestSha256,
 tracks=app.Fleet.Views.Count,unity=UnityEngine.Application.unityVersion,width=UnityEngine.Screen.width,height=UnityEngine.Screen.height,
 domain_reload_disabled=true,notes="Warm open Editor and filesystem cache; includes synchronous replay/building load plus overview and async route completion; not cold editor launch"};
 System.IO.File.WriteAllText(folder+"/startup.json",Newtonsoft.Json.JsonConvert.SerializeObject(result,Newtonsoft.Json.Formatting.Indented));
 status("complete");app.Clock.Paused=true;UnityEditor.EditorApplication.update-=tick;
};
UnityEditor.EditorApplication.update+=tick;
return new{folder,status="armed; waits for active Editor before entering Play"};
