using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using BusReplay.Core;
using UnityEngine;

namespace BusReplay
{
    /// <summary>Partition the replay geometry, so a terrain LOD change rebuilds only affected tiles.</summary>
    public class CityNetworkView : MonoBehaviour
    {
        IReplaySurface surface;
        float tileSize;
        Material ground,route,stop,reviewRoute;
        ISet<string> modeled;
        readonly Dictionary<string,NetworkData> chunks=new Dictionary<string,NetworkData>();
        readonly Dictionary<string,GameObject> roots=new Dictionary<string,GameObject>();
        readonly HashSet<string> dirty=new HashSet<string>();
        readonly Dictionary<string,List<NetworkSegment>> segments=new Dictionary<string,List<NetworkSegment>>();
        readonly Dictionary<string,List<NetworkStop>> stops=new Dictionary<string,List<NetworkStop>>();
        public BridgeProfiles Bridges;
        readonly Dictionary<string,int> revisions=new Dictionary<string,int>();
        sealed class BuildJob
        {
            public string Id;
            public int Revision,Part;
            public Task<CityMeshData[]> Task;
            public GameObject Root;
        }
        BuildJob pending;
        Task retired;
        public bool HasPendingBuild => pending!=null||dirty.Count>0||(retired!=null&&!retired.IsCompleted);

        public void Bind(NetworkData net,IReplaySurface source,float size,Material groundMaterial,Material routeMaterial,Material stopMaterial,ISet<string> modeledStops,Material reviewMaterial=null)
        {
            surface=source;tileSize=size;ground=groundMaterial;route=routeMaterial;stop=stopMaterial;reviewRoute=reviewMaterial;modeled=modeledStops==null?null:new HashSet<string>(modeledStops);
            foreach(var seg in net.Segments) for(int i=0;i+1<seg.Points.Length;i++)
            {
                Vector2 a=seg.Points[i],b=seg.Points[i+1];
                int x0=Mathf.FloorToInt(Mathf.Min(a.x,b.x)/size),x1=Mathf.FloorToInt(Mathf.Max(a.x,b.x)/size);
                int z0=Mathf.FloorToInt(Mathf.Min(a.y,b.y)/size),z1=Mathf.FloorToInt(Mathf.Max(a.y,b.y)/size);
                for(int z=z0;z<=z1;z++) for(int x=x0;x<=x1;x++)
                {
                    Rect rect=new Rect(x*size,z*size,size,size);
                    if(!source.Bounds.Overlaps(rect)||!Clip(a,b,rect,out Vector2 start,out Vector2 end)) continue;
                    string key=$"{x}_{z}";
                    if(!segments.TryGetValue(key,out var list)) segments[key]=list=new List<NetworkSegment>();
                    list.Add(new NetworkSegment{FromStop=seg.FromStop,ToStop=seg.ToStop,Routes=seg.Routes,RequiresReview=seg.RequiresReview,Points=new[]{start,end}});
                }
            }
            foreach(var st in net.Stops)
            {
                if(!source.Contains(st.Pos.x,st.Pos.y)) continue;
                string key=$"{Mathf.FloorToInt(st.Pos.x/size)}_{Mathf.FloorToInt(st.Pos.y/size)}";
                if(!stops.TryGetValue(key,out var list)) stops[key]=list=new List<NetworkStop>();list.Add(st);
            }
            var keys=new HashSet<string>(segments.Keys);keys.UnionWith(stops.Keys);
            foreach(string key in keys)
            {
                string[] xy=key.Split('_');
                chunks[key]=new NetworkData{Bbox=new Rect(int.Parse(xy[0])*size,int.Parse(xy[1])*size,size,size),
                    OriginLat=net.OriginLat,OriginLon=net.OriginLon,Gtfs=net.Gtfs,
                    Segments=segments.TryGetValue(key,out var lines)?lines.ToArray():new NetworkSegment[0],
                    Stops=stops.TryGetValue(key,out var points)?points.ToArray():new NetworkStop[0]};
                dirty.Add(key);revisions[key]=0;
            }
            surface.Changed+=Changed;
        }

        static bool Clip(Vector2 a,Vector2 b,Rect rect,out Vector2 start,out Vector2 end)
        {
            float lo=0,hi=1;Vector2 d=b-a;
            bool Test(float p,float q)
            {
                if(Mathf.Abs(p)<1e-7f) return q>=0;
                float r=q/p;if(p<0) {if(r>hi)return false;lo=Mathf.Max(lo,r);} else {if(r<lo)return false;hi=Mathf.Min(hi,r);}return true;
            }
            bool ok=Test(-d.x,a.x-rect.xMin)&&Test(d.x,rect.xMax-a.x)&&Test(-d.y,a.y-rect.yMin)&&Test(d.y,rect.yMax-a.y)&&hi>lo;
            start=a+d*lo;end=a+d*hi;return ok;
        }
        void Changed(Rect rect)
        {
            foreach(var p in chunks) if(p.Value.Bbox.Overlaps(rect))
            {dirty.Add(p.Key);revisions[p.Key]++;}
        }
        public void Refresh(float budgetMs=4)
        {
            DiscardPending();
            var timer=System.Diagnostics.Stopwatch.StartNew();
            foreach(string id in dirty.ToArray())
            {
                if(roots.TryGetValue(id,out var old))
                {
                    old.SetActive(false);
                    if(Application.isPlaying) Destroy(old);else DestroyImmediate(old);
                }
                var go=NetworkRenderer.Build(chunks[id],ground,route,stop,surface,modeled,Bridges,reviewRoute);
                go.name="Network "+id;go.transform.SetParent(transform,false);
                go.AddComponent<CityMeshOwner>();roots[id]=go;dirty.Remove(id);
                if(timer.Elapsed.TotalMilliseconds>=budgetMs) break;
            }
        }
        /// <summary>One CPU job at a time; only ready buffers are uploaded within the main-thread budget.</summary>
        public void RefreshIncremental(float budgetMs=4)
        {
            if(retired!=null) {if(!retired.IsCompleted)return;retired=null;}
            if(pending==null)
            {
                if(dirty.Count==0) return;
                string id=dirty.First();
                var snapshot=surface is CitySurface city?city.Snapshot():surface;
                var bridges=Bridges?.SnapshotForSampling();
                var chunk=chunks[id];var modeledStops=modeled;bool highlightReview=reviewRoute!=null;
                pending=new BuildJob{Id=id,Revision=revisions[id],Task=Task.Run(()=>NetworkRenderer.Prepare(chunk,snapshot,modeledStops,bridges,highlightReview))};
                return;
            }
            if(!pending.Task.IsCompleted) return;
            if(pending.Task.IsFaulted)
            {
                Debug.LogException(pending.Task.Exception);DiscardPending();enabled=false;return;
            }
            if(pending.Revision!=revisions[pending.Id]) {DiscardPending();return;}
            var data=pending.Task.Result;
            if(pending.Root==null)
            {
                pending.Root=new GameObject("Network "+pending.Id);
                pending.Root.SetActive(false);pending.Root.transform.SetParent(transform,false);
                pending.Root.AddComponent<CityMeshOwner>();
            }
            var timer=System.Diagnostics.Stopwatch.StartNew();
            do
            {
                NetworkRenderer.UploadPart(pending.Root,pending.Part,data[pending.Part],ground,route,stop,reviewRoute);
                pending.Part++;
            } while(pending.Part<data.Length&&timer.Elapsed.TotalMilliseconds<budgetMs);
            if(pending.Part<data.Length) return;
            if(roots.TryGetValue(pending.Id,out var old)) RemoveRoot(old);
            pending.Root.SetActive(true);roots[pending.Id]=pending.Root;
            dirty.Remove(pending.Id);pending=null;
        }
        void DiscardPending()
        {
            if(pending==null)return;
            if(pending.Root!=null)RemoveRoot(pending.Root);
            // Observe worker faults even if the scene is destroyed before preparation finishes.
            pending.Task.ContinueWith(t=>{var observed=t.Exception;},TaskContinuationOptions.OnlyOnFaulted);
            if(!pending.Task.IsCompleted)retired=pending.Task;
            pending=null;
        }
        static void RemoveRoot(GameObject root)
        {
            root.SetActive(false);
            root.GetComponent<CityMeshOwner>()?.ReleaseMeshes();
            if(Application.isPlaying) Destroy(root);else DestroyImmediate(root);
        }
        void LateUpdate() {RefreshIncremental();}
        void OnDestroy() {if(surface!=null) surface.Changed-=Changed;DiscardPending();}
    }
    public class CityMeshOwner : MonoBehaviour
    {
        public void ReleaseMeshes()
        {
            foreach(var f in GetComponentsInChildren<MeshFilter>(true))
                if(f.sharedMesh!=null)
                {
                    var mesh=f.sharedMesh;f.sharedMesh=null;
                    if(Application.isPlaying) Destroy(mesh);else DestroyImmediate(mesh);
                }
        }
        void OnDestroy() {ReleaseMeshes();}
    }
}
