using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Threading.Tasks;
using Newtonsoft.Json;
using UnityEngine;

namespace BusReplay
{
    /// <summary>Lokalne paczki I3S z atomowym LOD, limitami pamięci i zwalnianiem niewidocznych danych.</summary>
    public class MsipStreamView : MonoBehaviour
    {
        [Serializable] public class Asset
        {
            public string key,file,sha256,mesh,texture;
            public long bytes,texture_bytes,mesh_bytes;
        }
        [Serializable] public class Group
        {
            public string id,coarse;public string[] detail;public float[] rect;
        }
        [Serializable] public class Manifest
        {
            public int schema_version;public string target,attribution;public Asset[] assets;public Group[] groups;
            public MsipTreePolicy.Node[] nodes;public string[] roots;
        }
        sealed class Tile
        {
            public Asset Spec;public long Token;public readonly MsipBundleOwner Owner=new MsipBundleOwner();
            public AssetBundle Bundle=>Owner.Bundle;public GameObject Object;public Material Material;
            public bool Canceled,Done,Failed;public long ActualTexture,ActualMesh;
        }
        public string manifestFile="msip_179/msip.json";
        public int textureBudgetMiB=256,geometryBudgetMiB=96,maxConcurrent=2;
        public float detailHeight=600,detailRadius=350;
        public long ReservedTextureBytes=>cache!=null?cache.TextureBytes:0;
        public long ReservedGeometryBytes=>cache!=null?cache.GeometryBytes:0;
        public long ActualTextureBytes=>tiles.Values.Sum(t=>t.ActualTexture);
        public int ResidentCount=>tiles.Values.Count(t=>t.Done&&!t.Failed);
        public int ActiveCount=>tiles.Values.Count(t=>t.Object!=null&&t.Object.activeSelf);
        public int InFlight{get;private set;}
        public int LoadedTotal{get;private set;}
        public int EvictedTotal{get;private set;}
        public int Failures{get;private set;}
        public string LastError{get;private set;}
        public bool Ready{get;private set;}
        public Manifest Data{get;private set;}
        CityTileCache cache;
        MsipTreePolicy tree;
        MsipTreePolicy.Node[] rootNodes;
        readonly Dictionary<string,MsipTreePolicy.Node> nodeByKey=new Dictionary<string,MsipTreePolicy.Node>();
        string root;
        readonly Dictionary<string,Asset> specs=new Dictionary<string,Asset>();
        readonly Dictionary<string,MsipGroupPolicy.Cost> costs=new Dictionary<string,MsipGroupPolicy.Cost>();
        readonly Dictionary<string,Tile> tiles=new Dictionary<string,Tile>();
        readonly HashSet<string> failed=new HashSet<string>();
        bool closing;float nextPlan;int retireAfter=-1;

        void Start()
        {
            try
            {
                string path=Path.Combine(Application.streamingAssetsPath,"data",manifestFile);
                root=Path.GetDirectoryName(path);Data=JsonConvert.DeserializeObject<Manifest>(File.ReadAllText(path));
                if(Data==null||Data.schema_version!=1||Data.assets==null||(Data.groups==null&&Data.nodes==null))throw new InvalidDataException("Niepoprawny manifest MSIP");
                if(Data.target!=Application.platform.ToString())throw new InvalidDataException("Paczki MSIP zbudowano dla innej platformy: "+Data.target);
                if(textureBudgetMiB<=0||geometryBudgetMiB<=0||maxConcurrent<1||maxConcurrent>8)throw new InvalidDataException("Niepoprawne limity MSIP");
                foreach(var a in Data.assets)
                {
                    if(a==null||string.IsNullOrEmpty(a.key)||string.IsNullOrEmpty(a.file)||Path.IsPathRooted(a.file)||a.file.Contains("..")||
                       a.bytes<=0||a.texture_bytes<0||a.mesh_bytes<0||a.sha256==null||a.sha256.Length!=64||specs.ContainsKey(a.key))throw new InvalidDataException("Niepoprawny zasób MSIP");
                    specs.Add(a.key,a);
                    costs.Add(a.key,new MsipGroupPolicy.Cost(a.texture_bytes,a.mesh_bytes));
                }
                if(Data.nodes!=null||Data.roots!=null)
                {
                    tree=new MsipTreePolicy(Data.nodes,Data.roots,costs);
                    foreach(var node in Data.nodes)nodeByKey.Add(node.key,node);
                    rootNodes=Data.roots.Select(key=>nodeByKey[key]).ToArray();
                }
                foreach(var g in Data.groups??Array.Empty<Group>())
                    if(g==null||g.rect==null||g.rect.Length!=4||!g.rect.All(float.IsFinite)||g.rect[0]>=g.rect[2]||g.rect[1]>=g.rect[3]||!specs.ContainsKey(g.coarse)||g.detail==null||g.detail.Any(k=>!specs.ContainsKey(k)))throw new InvalidDataException("Niepoprawna grupa MSIP");
                cache=new CityTileCache((long)textureBudgetMiB*1024*1024,(long)geometryBudgetMiB*1024*1024,256);Ready=true;
            }
            catch(Exception e){LastError=e.Message;Failures++;Debug.LogError("MSIP: "+e.Message);}
        }

        public bool CoversLoaded(float x,float z)
        {
            if(!Ready)return false;
            if(tree!=null)
            {
                // Gotowe korzenie pokrywają zwykle cały model; zapytanie floty nie skanuje drzewa.
                foreach(var n in rootNodes)
                    if(x>=n.rect[0]&&x<=n.rect[2]&&z>=n.rect[1]&&z<=n.rect[3]&&
                       tiles.TryGetValue(n.key,out var rootTile)&&rootTile.Done&&!rootTile.Canceled&&rootTile.Object!=null)return true;
                // Prostokąty dzieci mogą wychodzić poza rodzica. Sprawdzamy wyłącznie ograniczony cache.
                foreach(var entry in tiles)
                {
                    var tile=entry.Value;
                    if(!tile.Done||tile.Canceled||tile.Object==null||!nodeByKey.TryGetValue(entry.Key,out var node))continue;
                    if(x>=node.rect[0]&&x<=node.rect[2]&&z>=node.rect[1]&&z<=node.rect[3])return true;
                }
                return false;
            }
            foreach(var g in Data.groups)
                if(x>=g.rect[0]&&x<=g.rect[2]&&z>=g.rect[1]&&z<=g.rect[3])
                {
                    Tile coarse;if(tiles.TryGetValue(g.coarse,out coarse)&&coarse.Object!=null)return true;
                }
            return false;
        }

        void Update()
        {
            if(!Ready||closing)return;
            if(retireAfter>=0&&Time.frameCount>=retireAfter){cache.CollectReleased();retireAfter=-1;}
            if(Time.unscaledTime<nextPlan)return;nextPlan=Time.unscaledTime+.15f;
            var camera=Camera.main;if(camera==null)return;
            var rig=camera.GetComponent<CameraRig>();
            var focus=rig!=null?rig.focus:new Vector2(camera.transform.position.x,camera.transform.position.z);
            float height=rig!=null?rig.height:camera.transform.position.y;
            var ordered=(Data.groups??Array.Empty<Group>()).OrderBy(g=>Distance(g,focus)).ToArray();
            var wantedGroups=new HashSet<string>();var fineGroups=new HashSet<string>();
            var wanted=new HashSet<string>();var priority=new List<string>();
            var planes=GeometryUtility.CalculateFrustumPlanes(camera);
            MsipTreePolicy.Selection selection=null;
            if(tree!=null)
            {
                selection=tree.Plan(focus.x,focus.y,height,n=>Intersects(n.rect,planes),failed,
                    (long)textureBudgetMiB*1024*1024,(long)geometryBudgetMiB*1024*1024,256,
                    tiles.Where(p=>!p.Value.Done).Select(p=>p.Key));
                wanted=selection.Wanted;priority=selection.Priority;
            }
            else
            {
            foreach(var g in ordered)
            {
                var b=new Bounds(new Vector3((g.rect[0]+g.rect[2])/2,30,(g.rect[1]+g.rect[3])/2),new Vector3(g.rect[2]-g.rect[0]+120,180,g.rect[3]-g.rect[1]+120));
                if(!GeometryUtility.TestPlanesAABB(planes,b))continue;
                wantedGroups.Add(g.id);wanted.Add(g.coarse);priority.Add(g.coarse);
                if(height<=detailHeight&&Distance(g,focus)<detailRadius&&!g.detail.Any(failed.Contains))fineGroups.Add(g.id);
            }
            fineGroups=MsipGroupPolicy.Admit(ordered.Where(g=>fineGroups.Contains(g.id)).Select(g=>new MsipGroupPolicy.DetailRequest(g.id,g.detail)),
                wanted,costs,(long)textureBudgetMiB*1024*1024,(long)geometryBudgetMiB*1024*1024,256);
            foreach(var g in ordered)if(fineGroups.Contains(g.id))foreach(var key in g.detail)if(wanted.Add(key))priority.Add(key);
            }
            foreach(var key in tiles.Keys.ToArray())if(!wanted.Contains(key))Release(key);
            foreach(var key in priority)
            {
                if(InFlight>=Mathf.Max(1,maxConcurrent))break;
                if(tiles.ContainsKey(key)||failed.Contains(key))continue;
                var spec=specs[key];long token=cache.Request(key);
                if(!cache.TryReserve(key,token,spec.texture_bytes,spec.mesh_bytes)){cache.Release(key,token);continue;}
                var tile=new Tile{Spec=spec,Token=token};tiles[key]=tile;InFlight++;StartCoroutine(Load(tile));
            }
            var ready=new HashSet<string>(tiles.Where(p=>p.Value.Done&&!p.Value.Failed&&!p.Value.Canceled&&p.Value.Object!=null).Select(p=>p.Key));
            var visible=new HashSet<string>();
            if(tree!=null)visible.UnionWith(tree.Visible(selection,ready));
            else foreach(var g in ordered)foreach(var key in MsipGroupPolicy.Visible(wantedGroups.Contains(g.id),fineGroups.Contains(g.id),g.coarse,g.detail,ready))visible.Add(key);
            foreach(var p in tiles)if(p.Value.Object!=null)p.Value.Object.SetActive(visible.Contains(p.Key));
        }

        static bool Intersects(float[] rect,Plane[] planes)
        {
            var bounds=new Bounds(new Vector3((rect[0]+rect[2])/2,30,(rect[1]+rect[3])/2),
                new Vector3(rect[2]-rect[0]+120,180,rect[3]-rect[1]+120));
            return GeometryUtility.TestPlanesAABB(planes,bounds);
        }
        static float Distance(Group g,Vector2 p)
        {
            float dx=Mathf.Max(g.rect[0]-p.x,0,p.x-g.rect[2]),dz=Mathf.Max(g.rect[1]-p.y,0,p.y-g.rect[3]);return Mathf.Sqrt(dx*dx+dz*dz);
        }
        static void Verify(string path,Asset spec)
        {
            if(!File.Exists(path)||new FileInfo(path).Length!=spec.bytes)throw new InvalidDataException("Brak lub zły rozmiar paczki "+spec.file);
            using(var sha=SHA256.Create())using(var file=File.OpenRead(path))
                if(BitConverter.ToString(sha.ComputeHash(file)).Replace("-","").ToLowerInvariant()!=spec.sha256)throw new InvalidDataException("Niezgodny SHA paczki "+spec.file);
        }
        bool Current(Tile t)=>!closing&&!t.Canceled&&cache.IsCurrent(t.Spec.key,t.Token);
        IEnumerator Load(Tile tile)
        {
            var steps=LoadSteps(tile);
            while(true)
            {
                bool more=false;object current=null;Exception error=null;
                try{more=steps.MoveNext();if(more)current=steps.Current;}catch(Exception e){error=e;}
                if(error!=null){if(Current(tile))Fail(tile,error.Message);else FinishCanceled(tile);yield break;}
                if(!more)yield break;
                yield return current;
            }
        }
        IEnumerator LoadSteps(Tile tile)
        {
            string path=Path.Combine(root,tile.Spec.file);
            var verify=Task.Run(()=>Verify(path,tile.Spec));
            while(!verify.IsCompleted)yield return null;
            if(!Current(tile)){FinishCanceled(tile);yield break;}
            if(verify.IsFaulted){Fail(tile,verify.Exception.GetBaseException().Message);yield break;}
            var request=AssetBundle.LoadFromFileAsync(path);
            request.completed+=_=>tile.Owner.Adopt(request.assetBundle);
            yield return request;
            if(tile.Bundle==null&&request.assetBundle!=null)tile.Owner.Adopt(request.assetBundle);
            if(!Current(tile)){FinishCanceled(tile);yield break;}
            if(tile.Bundle==null){Fail(tile,"Nie można wczytać paczki "+tile.Spec.file);yield break;}
            var meshRequest=tile.Bundle.LoadAssetAsync<Mesh>(tile.Spec.mesh);
            var textureRequest=tile.Bundle.LoadAssetAsync<Texture2D>(tile.Spec.texture);
            yield return meshRequest;yield return textureRequest;
            if(!Current(tile)){FinishCanceled(tile);yield break;}
            var mesh=meshRequest.asset as Mesh;var texture=textureRequest.asset as Texture2D;
            if(mesh==null||texture==null){Fail(tile,"Brak siatki/tekstury w "+tile.Spec.file);yield break;}
            tile.ActualTexture=UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(texture);
            tile.ActualMesh=UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(mesh);
            if(tile.ActualTexture>tile.Spec.texture_bytes||tile.ActualMesh>tile.Spec.mesh_bytes){Fail(tile,"Zasób przekracza rezerwację pamięci "+tile.Spec.key);yield break;}
            tile.Material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));tile.Material.SetTexture("_BaseMap",texture);tile.Material.SetFloat("_Cull",0);
            tile.Object=new GameObject(tile.Spec.key);tile.Object.SetActive(false);tile.Object.transform.SetParent(transform,false);
            tile.Object.AddComponent<MeshFilter>().sharedMesh=mesh;tile.Object.AddComponent<MeshRenderer>().sharedMaterial=tile.Material;
            tile.Done=true;LoadedTotal++;InFlight--;
        }
        void Fail(Tile tile,string message)
        {
            failed.Add(tile.Spec.key);Failures++;LastError=message;Debug.LogWarning("MSIP: "+message);InFlight--;tile.Done=true;Release(tile.Spec.key);
        }
        void FinishCanceled(Tile tile)
        {
            InFlight--;tile.Done=true;Release(tile.Spec.key);
        }
        void Release(string key)
        {
            Tile tile;if(!tiles.TryGetValue(key,out tile))return;
            tile.Canceled=true;
            // Trwający odczyt utrzymuje rezerwację aż do ukończenia; jego spóźniony
            // wynik nie może ominąć limitu przez zwolnienie budżetu przed alokacją.
            if(!tile.Done&&!closing)return;
            tiles.Remove(key);cache.Release(key,tile.Token);retireAfter=Time.frameCount+2;
            if(tile.Object!=null)Destroy(tile.Object);
            if(tile.Material!=null)Destroy(tile.Material);
            tile.Owner.Dispose();
            EvictedTotal++;
        }
        void OnDestroy()
        {
            closing=true;
            if(cache==null)return;
            foreach(var key in tiles.Keys.ToArray())Release(key);
            cache.CollectReleased();
        }
    }
}
