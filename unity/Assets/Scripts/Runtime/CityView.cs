using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using BusReplay.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace BusReplay
{
    /// <summary>Local-only city map: permanent overview, bounded detail and frame-budgeted builds.</summary>
    public class CityView : MonoBehaviour
    {
        public CityManifest Manifest {get;private set;}
        public string ManifestSha256 {get;private set;}
        public CitySurface Surface {get;private set;}
        public bool Ready {get;private set;}
        public int OverviewCount=>overview.Count;
        public int DetailCount=>details.Count;
        public long TextureBytes {get;private set;}
        public long GeometryBytes {get;private set;}
        public bool MapStyle {get;private set;}=true;
        public event Action ReadyChanged;
        public BridgeProfiles Bridges {get;private set;}
        string root;
        Material groundMaterial,osmMaterial;
        readonly Dictionary<string,CityTileView> overview=new Dictionary<string,CityTileView>();
        readonly Dictionary<string,CityTileView> details=new Dictionary<string,CityTileView>();
        readonly Dictionary<string,long> tokens=new Dictionary<string,long>();
        CityTileTransition pending;
        int selectionVersion;
        Matrix4x4 pendingView,pendingProjection;
        int pendingPixelHeight;
        public bool HasPendingBuild=>pending!=null;
        readonly HashSet<string> failures=new HashSet<string>();
        readonly CityTileSelection selection=new CityTileSelection();
        CityTileCache cache;
        long overviewGeometry;
        CityCameraMotion cameraMotion;
        float lastSelection=-100;
        Matrix4x4 lastView,lastProjection;
        int lastPixelHeight;
        public double LoadTimeMs {get;private set;}
        Dictionary<string,int> desired;
        GameObject attribution;
        public string LastError {get;private set;}

        public static CityView Load(string manifestPath,Material ground,Material osm)
        {
            if(!File.Exists(manifestPath)) throw new ReplayDataException("Brak city.json; uruchom uv run --group geodata export-city --stage all --resume (docs/unity/UNITY_CITY.md)");
            var manifest=CityManifest.Parse(File.ReadAllText(manifestPath));
            var go=new GameObject("KrakowCity");var view=go.AddComponent<CityView>();
            view.Manifest=manifest;view.root=Path.GetDirectoryName(manifestPath);
            using(var sha=System.Security.Cryptography.SHA256.Create())
                view.ManifestSha256=BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(manifestPath))).Replace("-","").ToLowerInvariant();
            if(manifest.Generation!=null) view.root=Path.Combine(view.root,CityManifest.SafePath(manifest.Generation));
            view.Surface=new CitySurface(manifest.Bounds,manifest.TileSize);
            view.groundMaterial=ground;view.osmMaterial=osm;
            if(manifest.BridgesFile!=null)
                view.Bridges=BridgeProfiles.Parse(System.Text.Encoding.UTF8.GetString(CityManifest.ReadFile(view.root,manifest.BridgesFile,manifest.ExtraFiles)));
            if(view.Bridges!=null&&Math.Abs(view.Bridges.HeightOrigin-manifest.HeightOrigin)>.0001f)
                throw new ReplayDataException("Profile mostow maja inne odniesienie wysokosci niz teren");
            return view;
        }

        IEnumerator Start() => Initialize();
        public IEnumerator Initialize()
        {
            var total=System.Diagnostics.Stopwatch.StartNew();
            var clock=System.Diagnostics.Stopwatch.StartNew();int lod=Manifest.Levels.Length-1;
            foreach(var tile in Manifest.Tiles)
            {
                CityTileView view=null;
                try {view=CityTileView.Load(root,Manifest,tile,lod,groundMaterial,osmMaterial);}
                catch(Exception ex) {LastError=ex.Message;Debug.LogError("Miasto "+tile.Id+": "+ex.Message);}
                if(view==null) {NoticeOverlay.Show(LastError);yield break;}
                view.transform.SetParent(transform,false);overview[tile.Id]=view;
                view.SetMapStyle(MapStyle);
                Surface.SetTile(tile.Id,lod,view.Surface,view.Indices);
                if(clock.Elapsed.TotalMilliseconds>=Manifest.Runtime.BuildBudgetMs) {yield return null;clock.Restart();}
            }
            UpdateMemory();
            overviewGeometry=GeometryBytes;
            long textureLimit=Math.Max(1,Manifest.Runtime.TextureBudgetMiB*1048576L-TextureBytes);
            long geometryLimit=Math.Max(1,Manifest.Runtime.GeometryBudgetMiB*1048576L-GeometryBytes);
            cache=new CityTileCache(textureLimit,geometryLimit,Manifest.Runtime.DetailTileLimit);
            var canvas=HudView.CreateCanvas(transform,"CityAttribution",11);
            var text=HudView.MakeText(canvas.transform,"Text",18,TMPro.TextAlignmentOptions.BottomRight);
            text.text="© OpenStreetMap contributors · NMT / ortofotomapa GUGiK";
            var rect=text.rectTransform;rect.anchorMin=rect.anchorMax=rect.pivot=new Vector2(1,0);
            rect.anchoredPosition=new Vector2(-16,10);rect.sizeDelta=new Vector2(740,30);attribution=canvas.gameObject;
            attribution.SetActive(MapStyle);
            LoadTimeMs=total.Elapsed.TotalMilliseconds;
            Ready=true;ReadyChanged?.Invoke();
            Debug.Log($"Mapa Krakowa: {OverviewCount} kafelkow ogolnych, tekstury {TextureBytes/1048576f:F1} MiB, geometria {GeometryBytes/1048576f:F1} MiB");
        }

        public void Tick(Camera camera)
        {
            if(!Ready||camera==null) return;
            cache.CollectReleased();
            if(cameraMotion==null)cameraMotion=new CityCameraMotion(Manifest.Runtime.CameraSettleSeconds);
            bool settled=cameraMotion.Ready(camera.transform.position,camera.transform.rotation,camera.fieldOfView,camera.pixelHeight,Time.unscaledTime);
            if(settled&&Time.unscaledTime-lastSelection>=.25f&&(desired==null||lastView!=camera.worldToCameraMatrix||lastProjection!=camera.projectionMatrix||lastPixelHeight!=camera.pixelHeight))
            {
                desired=CityTileSelection.Limit(Manifest,selection.Select(Manifest,camera),camera.transform.position,overviewGeometry,OverviewTextureBytes);
                selectionVersion++;
                lastSelection=Time.unscaledTime;lastView=camera.worldToCameraMatrix;lastProjection=camera.projectionMatrix;lastPixelHeight=camera.pixelHeight;
            }
            if(pending!=null)
            {
                pending.Cancelled|=!settled||pending.Version!=selectionVersion||pendingView!=camera.worldToCameraMatrix||
                    pendingProjection!=camera.projectionMatrix||pendingPixelHeight!=camera.pixelHeight;
                AdvancePending();return;
            }
            if(!settled||desired==null||lastView!=camera.worldToCameraMatrix||
                lastProjection!=camera.projectionMatrix||lastPixelHeight!=camera.pixelHeight)return;
            int max=Manifest.Levels.Length-1;
            // Coarsening first frees resources; only one transition owns a reservation at a time.
            for(int pass=0;pass<2;pass++) foreach(var tile in Manifest.Tiles)
            {
                int current=Current(tile.Id).Lod,wanted=desired[tile.Id];
                if(current==wanted||(wanted>current)!=(pass==0))continue;
                int next=current+(wanted>current?1:-1);
                if(!NeighboursAllow(tile,next)||failures.Contains(tile.Id+":"+next))continue;
                string key=null;long token=0;
                if(next!=max)
                {
                    key=tile.Id+":"+next;token=cache.Request(key);
                    if(!cache.TryReserve(key,token,CityTileSelection.EstimateTextures(Manifest,tile,next),
                        CityTileSelection.EstimateGeometry(Manifest,tile,next),details.TryGetValue(tile.Id,out var old)?tile.Id+":"+old.Lod:null))
                    {cache.Release(key,token);continue;}
                }
                var targets=new List<CityTileView>();var inputs=new List<CityTilePreparation.StitchInput>();
                if(next==max) {targets.Add(overview[tile.Id]);inputs.Add(overview[tile.Id].CaptureStitch(MaskFor(tile,next,tile.Id,next)));}
                foreach(var d in Directions)
                {
                    string id=$"{tile.IX+d.x}_{tile.IZ+d.y}";
                    if(!overview.ContainsKey(id))continue;
                    var neighbour=Current(id);var input=neighbour.CaptureStitch(MaskFor(neighbour.Tile,neighbour.Lod,tile.Id,next));
                    if(input.Mask!=input.PreviousMask) {targets.Add(neighbour);inputs.Add(input);}
                }
                pending=new CityTileTransition(root,Manifest,tile,next,MaskFor(tile,next,tile.Id,next),selectionVersion,
                    key,token,next!=max,targets.ToArray(),inputs.ToArray());
                pendingView=camera.worldToCameraMatrix;pendingProjection=camera.projectionMatrix;pendingPixelHeight=camera.pixelHeight;
                return;
            }
        }

        void AdvancePending()
        {
            var job=pending;
            try
            {
                if(job.Key!=null&&!cache.IsCurrent(job.Key,job.Token))job.Cancelled=true;
                if(!job.Advance(transform,groundMaterial,osmMaterial))return;
                if(!job.Cancelled)
                {
                    var candidate=job.Loaded!=null?job.Loaded:overview[job.Tile.Id];
                    candidate.SetMapStyle(MapStyle);
                    job.Commit(Surface);
                    Retire(job.Tile.Id);
                    if(job.Loaded!=null)
                    {
                        details[job.Tile.Id]=candidate;tokens[job.Tile.Id]=job.Token;
                        overview[job.Tile.Id].gameObject.SetActive(false);
                    }
                    candidate.gameObject.SetActive(true);UpdateMemory();
                }
                else if(job.Key!=null)cache.Release(job.Key,job.Token);
            }
            catch(Exception ex)
            {
                LastError=ex.GetBaseException().Message;failures.Add(job.Tile.Id+":"+job.Lod);
                Debug.LogWarning("Kafelek miasta: "+LastError);NoticeOverlay.Show(LastError);
                if(job.Key!=null)cache.Release(job.Key,job.Token);
            }
            job.Dispose();pending=null;
        }

        int MaskFor(CityManifest.Tile tile,int lod,string replaced,int next)
        {
            int mask=0;
            for(int i=0;i<4;i++)
            {
                string id=$"{tile.IX+Directions[i].x}_{tile.IZ+Directions[i].y}";
                if(overview.ContainsKey(id)&&(id==replaced?next:Current(id).Lod)>lod)mask|=1<<i;
            }
            return mask;
        }

        bool NeighboursAllow(CityManifest.Tile tile,int lod)
        {
            foreach(var d in Directions)
            {
                string id=$"{tile.IX+d.x}_{tile.IZ+d.y}";
                if(overview.ContainsKey(id)&&Math.Abs(Current(id).Lod-lod)>1) return false;
            }
            return true;
        }
        static readonly Vector2Int[] Directions={new Vector2Int(0,1),new Vector2Int(1,0),new Vector2Int(0,-1),new Vector2Int(-1,0)};
        CityTileView Current(string id) => details.TryGetValue(id,out var view)?view:overview[id];
        void Retire(string id)
        {
            if(!details.TryGetValue(id,out var old)) return;
            cache.Release(id+":"+old.Lod,tokens[id]);details.Remove(id);tokens.Remove(id);
            old.gameObject.SetActive(false);
            if(Application.isPlaying)Destroy(old.gameObject);else DestroyImmediate(old.gameObject);
        }
        public void SetMapStyle(bool on)
        {
            MapStyle=on;foreach(var v in overview.Values) v.SetMapStyle(on);foreach(var v in details.Values) v.SetMapStyle(on);
            if(attribution!=null) attribution.SetActive(on);UpdateMemory();
        }
        long OverviewTextureBytes {get {long bytes=0;foreach(var v in overview.Values)bytes+=v.TextureBytes;return bytes;}}
        void UpdateMemory()
        {
            TextureBytes=0;GeometryBytes=0;
            foreach(var v in overview.Values) {TextureBytes+=v.TextureBytes;GeometryBytes+=v.GeometryBytes;}
            foreach(var v in details.Values) {TextureBytes+=v.TextureBytes;GeometryBytes+=v.GeometryBytes;}
        }
        void Update() {Tick(Camera.main);}
        void OnDestroy() {pending?.Dispose();}
    }
}
