using System;
using System.Collections.Generic;
using System.Text;
using BusReplay.Core;
using Newtonsoft.Json.Linq;

namespace BusReplay
{
    /// <summary>Immutable inputs and managed output only: no Unity objects are touched by worker preparation.</summary>
    public sealed class CityTilePreparation
    {
        public sealed class Layer
        {
            public string Name;
            public OsmMesh Source;
            public CityMeshData Mesh;
        }
        public sealed class StitchInput
        {
            public TerrainSurface Surface;
            public int Lod,Mask,PreviousMask;
            public Layer[] Layers;
        }
        public sealed class StitchData
        {
            public int Mask;
            public int[] Indices;
            public bool ReplaceTerrain;
            public CityMeshData Terrain;
            public CityMeshData[] Layers;
            public CitySurface.Patch Patch;
        }
        public TerrainSurface Surface;
        public CityMeshData Terrain;
        public CityManifest.Tile Tile;
        public int Lod,Mask,TextureSize,MapTextureSize;
        public byte[] Photo,Map;
        public Layer[] Layers;
        public string Warning;
        public CitySurface.Patch Patch;

        public static CityTilePreparation Load(string root,CityManifest manifest,CityManifest.Tile tile,int lod,int mask)
        {
            var level=tile.Levels[lod];
            var result=new CityTilePreparation {Tile=tile,Lod=lod,Mask=mask,
                Surface=manifest.LoadSurface(root,tile,lod),TextureSize=manifest.Levels[lod].TextureSize,
                MapTextureSize=level.MapTextureSize};
            result.Photo=CityManifest.ReadFile(root,level.Texture,level.Files);
            result.Terrain=TerrainView.PrepareMesh(result.Surface);
            result.Terrain.Indices=CityTileView.BuildIndices(result.Surface,mask);
            result.Patch=CitySurface.PrepareTile(lod,result.Surface,result.Terrain.Indices);
            var layers=new List<Layer>();
            if(level.MapTexture!=null)result.Map=CityManifest.ReadFile(root,level.MapTexture,level.Files);
            else try
            {
                var json=JObject.Parse(Encoding.UTF8.GetString(CityManifest.ReadFile(root,level.Osm,level.Files)));
                if((string)json["terrain_identity"]!=level.Files[level.Heights].Sha256)
                    throw new ReplayDataException("OSM dla innej siatki terenu");
                foreach(var entry in (JArray)json["meshes"])
                {
                    string name=(string)entry["layer"],file=(string)entry["file"];
                    if(!OsmStyle.IsLayer(name))throw new ReplayDataException("Nieznana warstwa OSM");
                    var data=OsmMeshFile.Parse(CityManifest.ReadFile(root,file,level.Files),(int)entry["vertices"],(int)entry["indices"]);
                    layers.Add(new Layer {Name=name,Source=data,Mesh=mask==0
                        ?OsmView.PrepareMesh(data,result.Surface,OsmStyle.Offset(name))
                        :CityTileView.PrepareProjection(data,result.Surface,result.Terrain.Indices,OsmStyle.Offset(name))});
                }
            }
            catch(Exception ex){result.Warning=ex.Message;}
            result.Layers=layers.ToArray();return result;
        }

        public static StitchData Stitch(StitchInput input)
        {
            var indices=CityTileView.BuildIndices(input.Surface,input.Mask);
            var result=new StitchData {Mask=input.Mask,Indices=indices,
                ReplaceTerrain=input.Mask!=input.PreviousMask&&(input.Mask!=0||input.PreviousMask>=0),
                Patch=CitySurface.PrepareTile(input.Lod,input.Surface,indices)};
            if(result.ReplaceTerrain)
            {
                result.Terrain=TerrainView.PrepareMesh(input.Surface);result.Terrain.Indices=indices;
            }
            if(input.Mask!=input.PreviousMask&&(input.Mask!=0||input.PreviousMask>0))
            {
                result.Layers=new CityMeshData[input.Layers.Length];
                for(int i=0;i<input.Layers.Length;i++)
                    result.Layers[i]=CityTileView.PrepareProjection(input.Layers[i].Source,input.Surface,indices,OsmStyle.Offset(input.Layers[i].Name));
            }
            return result;
        }
    }
}
