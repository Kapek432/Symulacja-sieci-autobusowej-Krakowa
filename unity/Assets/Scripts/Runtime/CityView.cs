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
        readonly Dictionary<string,int> masks=new Dictionary<string,int>();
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
            if(!File.Exists(manifestPath)) throw new ReplayDataException("Brak city.json; uruchom uv run --group geodata export-city --stage all --resume (docs/UNITY_CITY.md)");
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
                Surface.SetTile(tile.Id,lod,view.Surface,view.Indices);masks[tile.Id]=0;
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
            if(!cameraMotion.Ready(camera.transform.position,camera.transform.rotation,camera.fieldOfView,camera.pixelHeight,Time.unscaledTime))return;
            if(Time.unscaledTime-lastSelection>=.25f&&(desired==null||lastView!=camera.worldToCameraMatrix||lastProjection!=camera.projectionMatrix||lastPixelHeight!=camera.pixelHeight))
            {
                desired=CityTileSelection.Limit(Manifest,selection.Select(Manifest,camera),camera.transform.position,overviewGeometry,OverviewTextureBytes);
                lastSelection=Time.unscaledTime;lastView=camera.worldToCameraMatrix;lastProjection=camera.projectionMatrix;lastPixelHeight=camera.pixelHeight;
            }
            if(desired==null) return;
            int max=Manifest.Levels.Length-1;
            var watch=System.Diagnostics.Stopwatch.StartNew();
            // Coarsening first frees resources. Refine at most one level, retaining 2:1 transitions.
            for(int pass=0;pass<2;pass++) foreach(var tile in Manifest.Tiles)
            {
                int current=Current(tile.Id).Lod,wanted=desired[tile.Id];
                if(current==wanted||(wanted>current)!=(pass==0)) continue;
                int next=current+(wanted>current?1:-1);
                if(!NeighboursAllow(tile,next)) continue;
                string failure=tile.Id+":"+next;
                if(failures.Contains(failure)) continue;
                if(next==max)
                {
                    Retire(tile.Id);overview[tile.Id].gameObject.SetActive(true);
                    Restitch(tile);UpdateMemory();
                }
                else if(wanted<current||wanted>current)
                {
                    string key=tile.Id+":"+next;
                    long token=cache.Request(key);
                    long textureBytes=CityTileSelection.EstimateTextures(Manifest,tile,next);
                    long geometry=CityTileSelection.EstimateGeometry(Manifest,tile,next);
                    if(!cache.TryReserve(key,token,textureBytes,geometry,details.TryGetValue(tile.Id,out var replacing)?tile.Id+":"+replacing.Lod:null)) {cache.Release(key,token);continue;}
                    CityTileView loaded=null;
                    try {loaded=CityTileView.Load(root,Manifest,tile,next,groundMaterial,osmMaterial);}
                    catch(Exception ex) {LastError=ex.Message;failures.Add(failure);Debug.LogWarning("Kafelek miasta: "+ex.Message);NoticeOverlay.Show(ex.Message);}
                    if(loaded==null) {cache.Release(key,token);continue;}
                    loaded.transform.SetParent(transform,false);loaded.SetMapStyle(MapStyle);
                    Retire(tile.Id);details[tile.Id]=loaded;tokens[tile.Id]=token;
                    overview[tile.Id].gameObject.SetActive(false);
                    Restitch(tile);UpdateMemory();
                }
                if(watch.Elapsed.TotalMilliseconds>=Manifest.Runtime.BuildBudgetMs) return;
            }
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
        void Restitch(CityManifest.Tile tile)
        {
            Stitch(tile.Id,true);
            foreach(var d in Directions) {string id=$"{tile.IX+d.x}_{tile.IZ+d.y}";if(overview.ContainsKey(id)) Stitch(id);}
        }
        void Stitch(string id,bool force=false)
        {
            var view=Current(id);var tile=view.Tile;int mask=0;
            for(int i=0;i<4;i++)
            {
                string other=$"{tile.IX+Directions[i].x}_{tile.IZ+Directions[i].y}";
                if(overview.ContainsKey(other)&&Current(other).Lod>view.Lod) mask|=1<<i;
            }
            // Always notify the replaced surface, even if the stitching mask stayed equal.
            masks[id]=mask;view.Stitch(mask,Surface,force);
        }
        void Retire(string id)
        {
            if(!details.TryGetValue(id,out var old)) return;
            cache.Release(id+":"+old.Lod,tokens[id]);details.Remove(id);tokens.Remove(id);
            Destroy(old.gameObject);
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
    }
}
