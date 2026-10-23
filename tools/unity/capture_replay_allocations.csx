// Enable ProfilerDriver.enabled and memoryRecordMode=GCAlloc, advance a few game frames, then execute.
// Diagnostic only; capture uses the last completed ReplayApp.Update frame and disables recording afterward.
var captureName="after"; // Choose a new name before every capture.
var folder=Application.dataPath+"/../Logs/demo_allocations_2026-10-24";
System.IO.Directory.CreateDirectory(folder);
int f=UnityEditorInternal.ProfilerDriver.lastFrameIndex;
var groups=new System.Collections.Generic.Dictionary<string,long[]>();
var examples=new System.Collections.Generic.Dictionary<string,object>();
long total=0;int allocs=0;float frameMs=0;
using(var v=UnityEditorInternal.ProfilerDriver.GetRawFrameDataView(f,0)){
 frameMs=v.frameTimeMs;int begin=-1,end=-1;
 for(int i=0;i<v.sampleCount;i++)if(v.GetSampleName(i).Contains("ReplayApp.Update")){begin=i;end=i+v.GetSampleChildrenCountRecursive(i);break;}
 var stack=new System.Collections.Generic.List<ulong>();
 for(int i=begin+1;begin>=0&&i<=end;i++)if(v.GetSampleName(i)=="GC.Alloc"){
  long bytes=v.GetSampleMetadataCount(i)>0?v.GetSampleMetadataAsLong(i,0):0;stack.Clear();v.GetSampleCallstack(i,stack);
  var methods=stack.Select(a=>v.ResolveMethodInfo(a)).Where(m=>m.methodName!=null).ToArray();
  string site=methods.Where(m=>m.methodName.StartsWith("BusReplay")).Select(m=>m.methodName+":"+m.sourceFileLine).FirstOrDefault()??"external";
  long[] pair;if(!groups.TryGetValue(site,out pair)){pair=new long[2];groups[site]=pair;examples[site]=methods;}
  pair[0]+=bytes;pair[1]++;total+=bytes;allocs++;
 }
}
UnityEditorInternal.ProfilerDriver.memoryRecordMode=UnityEditorInternal.ProfilerMemoryRecordMode.None;
UnityEditorInternal.ProfilerDriver.enabled=false;
var report=new{kind="diagnostic allocation census of one ReplayApp.Update frame; profiler stack recording enabled; not FPS benchmark",frame=f,frame_ms=frameMs,total_bytes=total,allocations=allocs,groups=groups.OrderByDescending(k=>k.Value[0]).Select(k=>new{site=k.Key,bytes=k.Value[0],count=k.Value[1],stack=examples[k.Key]}).ToArray()};
string path=folder+"/"+captureName+".json";if(System.IO.File.Exists(path))throw new System.Exception("Preserve old census");
System.IO.File.WriteAllText(path,Newtonsoft.Json.JsonConvert.SerializeObject(report,Newtonsoft.Json.Formatting.Indented));
return new{path,total,allocs,groups=groups.OrderByDescending(k=>k.Value[0]).Select(k=>new{site=k.Key,bytes=k.Value[0],count=k.Value[1]}).ToArray()};
