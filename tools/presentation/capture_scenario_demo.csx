// Run in ready BusReplayComparison179 Play Mode. Captures an illustrative clip, not a benchmark.
var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
if(app==null||!app.Comparing||app.City==null||!app.City.Ready)throw new System.Exception("Ready comparison required");
string folder=UnityEngine.Application.dataPath+"/../Logs/meeting_smoke_2026-10-24/frames";
if(System.IO.Directory.Exists(folder))throw new System.Exception("Choose a fresh folder; preserve existing frames");
System.IO.Directory.CreateDirectory(folder);
app.Clock.Paused=true;if(!app.SwitchScenario(0))throw new System.Exception("Cannot load base");
app.SeekNormalized(300f/(app.Clock.TMax-app.Clock.TMin));app.SetBusDisplayScale(2);app.City.SetMapStyle(true);
var view=app.GetLayer("sim").Fleet.Views["20261013_1|179-14"];
var rig=UnityEngine.Camera.main.GetComponent<BusReplay.CameraRig>();rig.focus=new UnityEngine.Vector2(view.transform.position.x,view.transform.position.z);rig.height=650;
UnityEngine.Object.FindFirstObjectByType<BusReplay.SelectionPanel>().Select(view);
app.Clock.Speed=10;app.Clock.Paused=false;
int index=0;double next=UnityEngine.Time.realtimeSinceStartupAsDouble+2;
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
 if(!UnityEditor.EditorApplication.isPlaying||app==null){UnityEditor.EditorApplication.update-=tick;return;}
 if(UnityEngine.Time.realtimeSinceStartupAsDouble<next)return;
 if(index==16){app.Clock.Paused=true;if(!app.SwitchScenario(1)){UnityEditor.EditorApplication.update-=tick;return;}UnityEngine.Object.FindFirstObjectByType<BusReplay.SelectionPanel>().Select(app.GetLayer("sim").Fleet.Views["20261013_1|179-14"]);app.Clock.Paused=false;}
 if(index==32){app.Clock.Paused=true;System.IO.File.WriteAllText(folder+"/complete.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{frames=index,fps=2,notes="Sampled captures outside FPS benchmarking; scenario switches after frame15, preserves clock; simulated speed10. Video duration differs from capture wall time."}));UnityEditor.EditorApplication.update-=tick;return;}
 UnityEngine.ScreenCapture.CaptureScreenshot(folder+"/frame_"+index.ToString("D3")+".png");index++;next=UnityEngine.Time.realtimeSinceStartupAsDouble+.5;
};UnityEditor.EditorApplication.update+=tick;return folder;
