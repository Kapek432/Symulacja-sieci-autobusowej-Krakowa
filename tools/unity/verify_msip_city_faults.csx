var demo=UnityEngine.Object.FindFirstObjectByType<MsipCorridorDemo>();
if(demo==null||!demo.Ready||!demo.wholeCity)throw new Exception("Uruchom MsipCity");
var initial=demo.Stream;int tex=initial.textureBudgetMiB,geo=initial.geometryBudgetMiB,concurrent=initial.maxConcurrent;
string root=Application.streamingAssetsPath+"/data/msip_city",parentKey=null,target=null;
var records=new System.Collections.Generic.List<object>();var failures=new System.Collections.Generic.List<string>();
int phase=0;double next=UnityEditor.EditorApplication.timeSinceStartup+3,deadline=next+45,settledAt=0;
demo.Clock.Paused=true;demo.FocusPlace(1);demo.Seek(1793946929);
UnityEditor.EditorApplication.CallbackFunction tick=null;
Action finish=()=>{UnityEditor.EditorApplication.update-=tick;System.IO.Directory.CreateDirectory("Logs/msip_city_2026-11-12");System.IO.File.WriteAllText("Logs/msip_city_2026-11-12/faults.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{records,failures,target,parentKey},Newtonsoft.Json.Formatting.Indented));};
Func<string,BusReplay.MsipStreamView> create=file=>{var s=new GameObject("MSIP "+file).AddComponent<BusReplay.MsipStreamView>();s.manifestFile="msip_city/"+file;s.textureBudgetMiB=tex;s.geometryBudgetMiB=geo;s.maxConcurrent=concurrent;demo.Stream=s;return s;};
Action destroy=()=>{var s=demo.Stream;demo.Stream=null;UnityEngine.Object.Destroy(s.gameObject);};
tick=()=>
{
    double now=UnityEditor.EditorApplication.timeSinceStartup;if(now<next)return;
    try
    {
        if(phase==0)
        {
            if(!initial.Ready||initial.InFlight>0){if(now>deadline)throw new Exception("Initial settle timeout");return;}
            var active=new System.Collections.Generic.HashSet<string>();foreach(Transform child in initial.transform)if(child.gameObject.activeSelf)active.Add(child.name);
            target=initial.Data.nodes.Where(n=>active.Contains(n.key)&&!initial.Data.roots.Contains(n.key)).OrderBy(n=>BusReplay.MsipTreePolicy.Distance(n,demo.Rig.focus.x,demo.Rig.focus.y)).Select(n=>n.key).FirstOrDefault();
            if(target==null)throw new Exception("No refined active node for fault probe");
            parentKey=initial.Data.nodes.Single(n=>n.children.Contains(target)).key;
            var manifest=Newtonsoft.Json.Linq.JObject.Parse(System.IO.File.ReadAllText(root+"/msip.json"));
            var missing=(Newtonsoft.Json.Linq.JObject)manifest.DeepClone();var spec=missing["assets"].Single(a=>(string)a["key"]==target);spec["file"]="tests/missing.bundle";
            System.IO.File.WriteAllText(root+"/fault_missing.json",missing.ToString());
            var corrupt=(Newtonsoft.Json.Linq.JObject)manifest.DeepClone();spec=corrupt["assets"].Single(a=>(string)a["key"]==target);
            var bytes=System.IO.File.ReadAllBytes(root+"/"+(string)spec["file"]);bytes[128]^=1;System.IO.Directory.CreateDirectory(root+"/tests");System.IO.File.WriteAllBytes(root+"/tests/corrupt.bundle",bytes);spec["file"]="tests/corrupt.bundle";System.IO.File.WriteAllText(root+"/fault_corrupt.json",corrupt.ToString());
            destroy();phase=1;next=now+.3;
        }
        else if(phase==1||phase==3)
        {
            int bundles=AssetBundle.GetAllLoadedAssetBundles().Count();records.Add(new{phase="teardown",bundles});if(bundles!=0)failures.Add("Bundles remained after teardown");
            create(phase==1?"fault_missing.json":"fault_corrupt.json");phase++;next=now+.5;deadline=now+45;settledAt=0;
        }
        else if(phase==2||phase==4)
        {
            var s=demo.Stream;if(!s.Ready||s.Failures==0||s.InFlight>0){if(now>deadline)throw new Exception("Fault settle timeout "+phase);return;}
            if(settledAt==0){settledAt=now;return;}if(now-settledAt<.4)return;
            var parent=s.transform.Find(parentKey);bool coarse=parent!=null&&parent.gameObject.activeSelf;
            bool budget=s.ReservedTextureBytes<=tex*1048576L&&s.ReservedGeometryBytes<=geo*1048576L;
            records.Add(new{phase=phase==2?"missing":"corrupt",s.Failures,s.LastError,parent_visible=coarse,budget_valid=budget,s.ReservedTextureBytes,s.ReservedGeometryBytes});
            if(!coarse||!budget||s.Failures!=1)failures.Add("Invalid fallback or budget "+phase);
            destroy();phase++;next=now+.3;
        }
        else if(phase==5)
        {
            int bundles=AssetBundle.GetAllLoadedAssetBundles().Count();records.Add(new{phase="teardown",bundles});if(bundles!=0)failures.Add("Bundles remained before restore");
            create("msip.json");phase=6;next=now+.5;deadline=now+45;
        }
        else
        {
            if(!demo.Stream.Ready||demo.Stream.InFlight>0){if(now>deadline)throw new Exception("Restore timeout");return;}
            records.Add(new{phase="restored",demo.Stream.Failures,demo.Stream.ResidentCount});if(demo.Stream.Failures!=0)failures.Add("Original manifest failed after restore");finish();
        }
    }
    catch(Exception e){failures.Add(e.ToString());finish();Debug.LogException(e);}
};
UnityEditor.EditorApplication.update+=tick;
return "City hierarchy missing/SHA/teardown probes scheduled";
