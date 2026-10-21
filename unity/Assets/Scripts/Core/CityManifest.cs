using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using Newtonsoft.Json;
using UnityEngine;

namespace BusReplay.Core
{
    /// <summary>Offline city bundle. Every file is content checked before decoding.</summary>
    public class CityManifest
    {
        public class Level { [JsonProperty("grid_size")] public int GridSize; [JsonProperty("texture_size")] public int TextureSize; }
        public class FileInfo { [JsonProperty("sha256")] public string Sha256; [JsonProperty("bytes")] public long Bytes; }
        public class TileLevel
        {
            [JsonProperty("heights")] public string Heights;
            [JsonProperty("mask")] public string Mask;
            [JsonProperty("texture")] public string Texture;
            [JsonProperty("osm")] public string Osm;
            [JsonProperty("map_texture")] public string MapTexture;
            [JsonProperty("map_texture_size")] public int MapTextureSize;
            [JsonProperty("files")] public Dictionary<string,FileInfo> Files;
        }
        public class Tile
        {
            [JsonProperty("id")] public string Id;
            [JsonProperty("ix")] public int IX;
            [JsonProperty("iz")] public int IZ;
            [JsonProperty("rect")] public float[] Rect;
            [JsonProperty("levels")] public TileLevel[] Levels;
            [JsonIgnore] public Rect Bounds => UnityEngine.Rect.MinMaxRect(Rect[0],Rect[1],Rect[2],Rect[3]);
        }
        public class RuntimeSettings
        {
            [JsonProperty("texture_budget_mib")] public int TextureBudgetMiB=256;
            [JsonProperty("geometry_budget_mib")] public int GeometryBudgetMiB=128;
            [JsonProperty("detail_tile_limit")] public int DetailTileLimit=32;
            [JsonProperty("build_budget_ms")] public float BuildBudgetMs=4;
            [JsonProperty("lod_pixels")] public float[] LodPixels={512,256,128};
            [JsonProperty("hysteresis")] public float Hysteresis=.15f;
            [JsonProperty("camera_settle_s")] public float CameraSettleSeconds=.2f;
        }
        [JsonProperty("schema_version")] public int SchemaVersion;
        [JsonProperty("origin")] public TerrainManifest.OriginData Origin;
        [JsonProperty("vertical_datum")] public string VerticalDatum;
        [JsonProperty("height_origin_m")] public float HeightOrigin;
        [JsonProperty("tile_size_m")] public float TileSize;
        [JsonProperty("local_rect")] public float[] LocalRect;
        [JsonProperty("generation")] public string Generation;
        [JsonProperty("levels")] public Level[] Levels;
        [JsonProperty("tiles")] public Tile[] Tiles;
        [JsonProperty("runtime")] public RuntimeSettings Runtime=new RuntimeSettings();
        [JsonProperty("bridges_file")] public string BridgesFile;
        [JsonProperty("extra_files")] public Dictionary<string,FileInfo> ExtraFiles;
        [JsonIgnore] public Rect Bounds => Rect.MinMaxRect(LocalRect[0],LocalRect[1],LocalRect[2],LocalRect[3]);

        public void CheckNetworkOrigin(NetworkData network)
        {
            if(network==null||!double.IsFinite(network.OriginLat)||!double.IsFinite(network.OriginLon)||
                Math.Abs(network.OriginLat-Origin.lat)>1e-7||Math.Abs(network.OriginLon-Origin.lon)>1e-7)
                throw new ReplayDataException("Origin sieci niezgodny z ukladem miasta");
        }

        public static string SafePath(string name)
        {
            if(string.IsNullOrEmpty(name)||name.Contains("\\")||name.Contains(":")||Path.IsPathRooted(name))
                throw new ReplayDataException("Niebezpieczna sciezka miasta: "+name);
            foreach(string part in name.Split('/')) if(part==".."||part=="."||part=="")
                throw new ReplayDataException("Niebezpieczna sciezka miasta: "+name);
            return name;
        }

        public static CityManifest Parse(string json)
        {
            try
            {
                var m=JsonConvert.DeserializeObject<CityManifest>(json);
                if(m==null||m.SchemaVersion!=1||m.VerticalDatum!="PL-EVRF2007-NH"||m.Origin==null||
                    !double.IsFinite(m.Origin.lat)||!double.IsFinite(m.Origin.lon)||
                    Math.Abs(m.Origin.lat-50.0617)>1e-7||Math.Abs(m.Origin.lon-19.9373)>1e-7||
                    !float.IsFinite(m.HeightOrigin)||!float.IsFinite(m.TileSize)||m.TileSize<=0)
                    throw new ReplayDataException("city.json: niezgodny format lub uklad miasta");
                CheckRect(m.LocalRect);
                if(m.Generation!=null) SafePath(m.Generation);
                if(m.BridgesFile!=null)
                {
                    SafePath(m.BridgesFile);
                    if(m.ExtraFiles==null||!m.ExtraFiles.ContainsKey(m.BridgesFile)) throw new ReplayDataException("city.json: brak SHA profili mostow");
                }
                if(m.Levels==null||m.Levels.Length==0||m.Levels.Length>8||m.Tiles==null||m.Tiles.Length==0||m.Tiles.Length>10000)
                    throw new ReplayDataException("city.json: brak lub nadmiar poziomow/kafelkow");
                for(int i=0;i<m.Levels.Length;i++)
                {
                    int n=m.Levels[i].GridSize,t=m.Levels[i].TextureSize;
                    if(n<3||n>2049||((n-1)&(n-2))!=0||t<16||t>4096||
                        (i>0&&(n-1!=(m.Levels[i-1].GridSize-1)/2||t!=m.Levels[i-1].TextureSize/2)))
                        throw new ReplayDataException("city.json: niezagniezdzone poziomy");
                }
                var ids=new HashSet<string>();
                foreach(var tile in m.Tiles)
                {
                    CheckRect(tile.Rect);
                    if(tile.Id!=$"{tile.IX}_{tile.IZ}"||!ids.Add(tile.Id)||tile.Levels==null||tile.Levels.Length!=m.Levels.Length||
                        tile.Rect[0]!=tile.IX*m.TileSize||tile.Rect[1]!=tile.IZ*m.TileSize||
                        tile.Rect[2]!=(tile.IX+1)*m.TileSize||tile.Rect[3]!=(tile.IZ+1)*m.TileSize||
                        tile.Rect[0]<m.Bounds.xMin||tile.Rect[1]<m.Bounds.yMin||tile.Rect[2]>m.Bounds.xMax||tile.Rect[3]>m.Bounds.yMax)
                        throw new ReplayDataException("city.json: niezgodny lub powtorzony kafelek");
                    foreach(var level in tile.Levels)
                    {
                        if(level.Files==null) throw new ReplayDataException("city.json: brak SHA plikow");
                        foreach(string name in new[]{level.Heights,level.Mask,level.Texture,level.Osm})
                        {
                            SafePath(name);
                            if(!level.Files.ContainsKey(name)) throw new ReplayDataException("city.json: brak pliku w indeksie");
                        }
                        if(level.MapTexture!=null)
                        {
                            SafePath(level.MapTexture);
                            if(!level.Files.ContainsKey(level.MapTexture)||level.MapTextureSize<16||level.MapTextureSize>4096)
                                throw new ReplayDataException("city.json: niepoprawna tekstura mapy");
                        }
                        foreach(var pair in level.Files)
                        {
                            SafePath(pair.Key);
                            if(pair.Value==null||pair.Value.Bytes<0||pair.Value.Bytes>64L*1024*1024||
                                !Regex.IsMatch(pair.Value.Sha256??"","^[a-f0-9]{64}$"))
                                throw new ReplayDataException("city.json: niepoprawne SHA lub rozmiar");
                        }
                    }
                }
                if(m.Runtime==null||m.Runtime.TextureBudgetMiB<1||m.Runtime.GeometryBudgetMiB<1||m.Runtime.DetailTileLimit<1||
                    !float.IsFinite(m.Runtime.CameraSettleSeconds)||m.Runtime.CameraSettleSeconds<0||m.Runtime.CameraSettleSeconds>5||
                    !float.IsFinite(m.Runtime.BuildBudgetMs)||m.Runtime.BuildBudgetMs<=0||m.Runtime.LodPixels==null||
                    m.Runtime.LodPixels.Length!=m.Levels.Length-1||!float.IsFinite(m.Runtime.Hysteresis)||
                    m.Runtime.Hysteresis<0||m.Runtime.Hysteresis>=1)
                    throw new ReplayDataException("city.json: niepoprawny budzet runtime");
                return m;
            }
            catch(JsonException ex) { throw new ReplayDataException("city.json: "+ex.Message); }
            catch(NullReferenceException) { throw new ReplayDataException("city.json: brak wymaganych pol"); }
        }

        static void CheckRect(float[] r)
        {
            if(r==null||r.Length!=4||!Array.TrueForAll(r,float.IsFinite)||r[0]>=r[2]||r[1]>=r[3])
                throw new ReplayDataException("city.json: nieprawidlowe granice");
        }

        public static byte[] ReadFile(string root,string name,Dictionary<string,FileInfo> files)
        {
            string path=Path.Combine(root,SafePath(name));
            if(!files.TryGetValue(name,out var entry)||!File.Exists(path)||new System.IO.FileInfo(path).Length!=entry.Bytes)
                throw new ReplayDataException("Brak/uszkodzony plik miasta: "+name);
            byte[] bytes=File.ReadAllBytes(path);
            using(var sha=SHA256.Create())
                if(BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant()!=entry.Sha256)
                    throw new ReplayDataException("Niezgodne SHA miasta: "+name);
            return bytes;
        }

        public TerrainSurface LoadSurface(string root,Tile tile,int lod)
        {
            var level=tile.Levels[lod];
            string json=JsonConvert.SerializeObject(new {
                schema_version=1,origin=new{lat=Origin.lat,lon=Origin.lon},vertical_datum=VerticalDatum,
                height_origin_m=HeightOrigin,x_min=tile.Rect[0],z_min=tile.Rect[1],x_max=tile.Rect[2],z_max=tile.Rect[3],
                grid_size=Levels[lod].GridSize,heights_file="h.f32",valid_file="h.mask",texture_file="t.png"});
            return TerrainSurface.Parse(json,ReadFile(root,level.Heights,level.Files),ReadFile(root,level.Mask,level.Files));
        }
    }
}
