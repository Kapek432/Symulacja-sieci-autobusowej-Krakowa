var demo=UnityEngine.Object.FindFirstObjectByType<MsipCorridorDemo>();
if(demo==null||!UnityEditor.EditorApplication.isPlaying)throw new Exception("Uruchom scenę MSIP");
string output="Logs/"+(demo.wholeCity?"msip_city_2026-11-12":"msip_corridor_2026-11-12");
var report=new System.Collections.Generic.Dictionary<string,object>();
var failures=new System.Collections.Generic.List<string>();
Action<bool,string> check=(ok,name)=>{report[name]=ok;if(!ok)failures.Add(name);};
int phase=0;double next=UnityEditor.EditorApplication.timeSinceStartup+1,deadline=next+30;
Vector2 expected=Vector2.zero;double pausedTime=0;
UnityEditor.EditorApplication.CallbackFunction tick=null;
Action save=()=>{report["failures"]=failures;report["utc"]=DateTime.UtcNow.ToString("O");System.IO.Directory.CreateDirectory(output);System.IO.File.WriteAllText(output+"/controls.json",Newtonsoft.Json.JsonConvert.SerializeObject(report,Newtonsoft.Json.Formatting.Indented));UnityEditor.EditorApplication.update-=tick;};
tick=()=>
{
    if(UnityEditor.EditorApplication.timeSinceStartup<next)return;
    try
    {
        if(!demo.Ready||demo.Stream.InFlight>0)
        {if(UnityEditor.EditorApplication.timeSinceStartup>deadline)throw new Exception("Timeout readiness");return;}
        var app=demo.App;
        var controls=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayControls>();
        var panel=UnityEngine.Object.FindFirstObjectByType<BusReplay.SelectionPanel>();
        var presentation=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayPresentation>();
        var buttons=controls.GetComponentsInChildren<UnityEngine.UI.Button>();
        Func<string,UnityEngine.UI.Button> button=name=>buttons.Single(b=>b.name==name);
        if(phase==0)
        {
            demo.Clock.Paused=true;demo.Seek(1793946929);demo.FocusPlace(1);app.SetBusDisplayScale(1);
            check(UnityEngine.Object.FindObjectsByType<BusReplay.ReplayApp>(FindObjectsSortMode.None).Length==1,"one_app");
            check(UnityEngine.Object.FindObjectsByType<BusReplay.ReplayControls>(FindObjectsSortMode.None).Length==1,"one_controls");
            check(UnityEngine.Object.FindObjectsByType<BusReplay.BusFleet>(FindObjectsSortMode.None).Length==1,"one_fleet");
            var bus=app.Fleet.Views.Values.First(v=>v.gameObject.activeInHierarchy);
            panel.Select(bus);check(panel.Selected==bus&&bus.IsHighlighted,"selection_highlight");
            foreach(float scale in new[]{2f,4f,1f}){button("BusSize").onClick.Invoke();check(app.busDisplayScale==scale&&app.Fleet.Views.Values.All(v=>Mathf.Abs(v.transform.localScale.x-scale)<.001),"scale_"+scale);}
            foreach(int speed in new[]{1,10,60}){button("Speed"+speed).onClick.Invoke();check(app.Clock.Speed==speed,"speed_"+speed);}
            button("Pause").onClick.Invoke();check(!app.Clock.Paused,"resume");button("Pause").onClick.Invoke();check(app.Clock.Paused,"pause");
            controls.GetComponentInChildren<UnityEngine.UI.Slider>().value=.35f;
            check(Math.Abs(app.Clock.NormalizedTime-.35)<.001,"timeline");
            button("DesToggle").onClick.Invoke();check(!app.Fleet.gameObject.activeSelf,"hide_des");button("DesToggle").onClick.Invoke();check(app.Fleet.gameObject.activeSelf,"show_des");
            button("Restart").onClick.Invoke();check(app.Clock.T==app.Clock.TMin,"restart");
            demo.Seek(1793946929);demo.FollowNext();check(demo.FollowId!=null,"follow_started");
            int index=presentation.Presets.Length-1;expected=presentation.Presets[index].Focus;presentation.ApplyPreset(index);
            next=UnityEditor.EditorApplication.timeSinceStartup+.4;phase=1;
        }
        else if(phase==1)
        {
            check(demo.FollowId==null&&(demo.Rig.focus-expected).sqrMagnitude<.001,"preset_cancels_follow");
            demo.FocusPlace(1);next=UnityEditor.EditorApplication.timeSinceStartup+2;deadline=next+30;phase=2;
        }
        else if(phase==2)
        {
            demo.FollowNext();
            var field=presentation.GetComponentInChildren<TMPro.TMP_InputField>();
            field.text="";field.text="Jubilat";
            var searchButton=presentation.GetComponentsInChildren<UnityEngine.UI.Button>().Single(b=>b.name=="Wynik 1");
            searchButton.onClick.Invoke();expected=demo.Rig.focus;
            check(field.text.Contains("Jubilat"),"stop_search_result");
            next=UnityEditor.EditorApplication.timeSinceStartup+.4;phase=3;
        }
        else
        {
            check(demo.FollowId==null&&(demo.Rig.focus-expected).sqrMagnitude<.001,"stop_search_cancels_follow");
            demo.FocusPlace(1);demo.Seek(1793946929);app.SetBusDisplayScale(2);app.Clock.Speed=10;app.Clock.Paused=true;
            Physics.SyncTransforms();BusReplay.BusView bus=null;
            foreach(var candidate in app.Fleet.Views.Values.Where(v=>v.gameObject.activeInHierarchy))
            {
                var collider=candidate.GetComponent<Collider>();if(collider==null)continue;
                var screen=Camera.main.WorldToScreenPoint(collider.bounds.center);
                if(screen.z<=0||screen.x<0||screen.x>Screen.width||screen.y<0||screen.y>Screen.height)continue;
                RaycastHit hit;
                if(Physics.Raycast(Camera.main.ScreenPointToRay(screen),out hit)&&hit.collider.GetComponentInParent<BusReplay.BusView>()==candidate){bus=candidate;break;}
            }
            check(bus!=null,"bus_raycast");if(bus!=null)panel.Select(bus);
            report["tracks"]=demo.Tracks;report["ground_tiles"]=demo.GroundTiles;report["loader_failures"]=demo.Stream.Failures;
            report["width"]=Screen.width;report["height"]=Screen.height;report["selected_vehicle"]=bus!=null?bus.VehicleId:null;
            check(demo.Stream.Failures==0,"loader_ok");pausedTime=app.Clock.T;report["paused_time"]=pausedTime;
            save();
        }
    }
    catch(Exception e){failures.Add(e.ToString());save();Debug.LogException(e);}
};
UnityEditor.EditorApplication.update+=tick;
return "Controls verification scheduled";
