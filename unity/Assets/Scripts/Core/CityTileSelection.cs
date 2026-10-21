using System;
using System.Collections.Generic;
using UnityEngine;

namespace BusReplay.Core
{
    public class CityTileSelection
    {
        readonly Dictionary<string,int> previous=new Dictionary<string,int>();
        public Dictionary<string,int> Select(CityManifest manifest,Camera camera)
        {
            var result=new Dictionary<string,int>();
            int max=manifest.Levels.Length-1;
            var planes=GeometryUtility.CalculateFrustumPlanes(camera);
            foreach(var tile in manifest.Tiles)
            {
                var b=tile.Bounds;
                var box=new Bounds(new Vector3(b.center.x,100,b.center.y),new Vector3(b.width,1000,b.height));
                int lod=max;
                if(GeometryUtility.TestPlanesAABB(planes,box))
                {
                    float distance=Mathf.Max(1,Vector3.Distance(camera.transform.position,box.center));
                    float pixels=manifest.TileSize*camera.pixelHeight/(2*distance*Mathf.Tan(camera.fieldOfView*Mathf.Deg2Rad/2));
                    for(int i=0;i<max;i++)
                    {
                        float threshold=manifest.Runtime.LodPixels[i];
                        if(previous.TryGetValue(tile.Id,out int before)) threshold*=before<=i ? 1-manifest.Runtime.Hysteresis : 1+manifest.Runtime.Hysteresis;
                        if(pixels>=threshold) {lod=i;break;}
                    }
                }
                result[tile.Id]=lod;
            }
            Balance(result,max);
            previous.Clear();foreach(var p in result) previous[p.Key]=p.Value;
            return result;
        }

        public static void Balance(Dictionary<string,int> choices,int max)
        {
            bool changed;
            do
            {
                changed=false;
                foreach(string key in new List<string>(choices.Keys))
                {
                    string[] p=key.Split('_');int x=int.Parse(p[0]),z=int.Parse(p[1]);
                    foreach(var d in new[]{new Vector2Int(1,0),new Vector2Int(-1,0),new Vector2Int(0,1),new Vector2Int(0,-1)})
                    {
                        string other=$"{x+d.x}_{z+d.y}";
                        if(choices.TryGetValue(other,out int value)&&value>choices[key]+1)
                        {choices[other]=Math.Min(max,choices[key]+1);changed=true;}
                    }
                }
            } while(changed);
        }

        public static long EstimateTextures(CityManifest manifest,CityManifest.Tile tile,int lod)
        {
            long photo=manifest.Levels[lod].TextureSize,map=tile.Levels[lod].MapTexture!=null?tile.Levels[lod].MapTextureSize:photo;
            return (photo*photo+map*map)*4;
        }
        public static long EstimateGeometry(CityManifest manifest,CityManifest.Tile tile,int lod)
        {
            long bytes=0;foreach(var f in tile.Levels[lod].Files) if(tile.Levels[lod].MapTexture==null&&f.Key.EndsWith(".bin"))bytes+=f.Value.Bytes*4;
            int n=manifest.Levels[lod].GridSize;
            return bytes+(long)n*n*32+(long)(n-1)*(n-1)*24;
        }

        public static Dictionary<string,int> Limit(CityManifest manifest,Dictionary<string,int> desired,Vector3 camera,long? residentOverviewGeometry=null,long? residentOverviewTextures=null)
        {
            int max=manifest.Levels.Length-1;
            int countTiles=manifest.Tiles.Length;
            var indices=new Dictionary<Vector2Int,int>();
            var byId=new Dictionary<string,int>();
            var values=new int[countTiles];var ordered=new List<int>();
            for(int i=0;i<countTiles;i++)
            {
                var tile=manifest.Tiles[i];indices[new Vector2Int(tile.IX,tile.IZ)]=i;
                byId[tile.Id]=i;values[i]=max;ordered.Add(i);
            }
            var neighbours=new List<int>[countTiles];
            var directions=new[]{Vector2Int.up,Vector2Int.right,Vector2Int.down,Vector2Int.left};
            for(int i=0;i<countTiles;i++)
            {
                neighbours[i]=new List<int>(4);var tile=manifest.Tiles[i];
                foreach(var d in directions)
                    if(indices.TryGetValue(new Vector2Int(tile.IX,tile.IZ)+d,out int n)) neighbours[i].Add(n);
            }
            var focus=new Vector2(camera.x,camera.z);
            ordered.Sort((a,b)=>(manifest.Tiles[a].Bounds.center-focus).sqrMagnitude.CompareTo((manifest.Tiles[b].Bounds.center-focus).sqrMagnitude));
            long baseTextures=0;foreach(var tile in manifest.Tiles)baseTextures+=EstimateTextures(manifest,tile,max);
            if(residentOverviewTextures.HasValue)baseTextures=residentOverviewTextures.Value;
            long baseGeometry=0;
            var geometryCosts=new long[countTiles,max+1];
            for(int i=0;i<countTiles;i++) for(int lod=0;lod<=max;lod++)
            {
                long cost=EstimateGeometry(manifest,manifest.Tiles[i],lod);geometryCosts[i,lod]=cost;
                if(lod==max)baseGeometry+=cost;
            }
            if(residentOverviewGeometry.HasValue)baseGeometry=residentOverviewGeometry.Value;
            var queue=new Queue<int>();
            foreach(int index in ordered)
            {
                if(!desired.TryGetValue(manifest.Tiles[index].Id,out int wanted)) continue;
                for(int next=wanted;next<max;next++)
                {
                    var candidate=(int[])values.Clone();candidate[index]=Math.Min(candidate[index],next);
                    queue.Clear();queue.Enqueue(index);
                    while(queue.Count>0)
                    {
                        int current=queue.Dequeue();
                        foreach(int neighbour in neighbours[current])
                            if(candidate[neighbour]>candidate[current]+1)
                            {candidate[neighbour]=candidate[current]+1;queue.Enqueue(neighbour);}
                    }
                    int count=0;long bytes=baseTextures,geometry=baseGeometry,textureHeadroom=0,geometryHeadroom=0;
                    for(int i=0;i<countTiles;i++) if(candidate[i]<max)
                    {count++;long texture=EstimateTextures(manifest,manifest.Tiles[i],candidate[i]);bytes+=texture;geometry+=geometryCosts[i,candidate[i]];textureHeadroom=Math.Max(textureHeadroom,texture);geometryHeadroom=Math.Max(geometryHeadroom,geometryCosts[i,candidate[i]]);}
                    if(count<=manifest.Runtime.DetailTileLimit&&bytes+textureHeadroom<=manifest.Runtime.TextureBudgetMiB*1048576L*.85&&
                        geometry+geometryHeadroom<=manifest.Runtime.GeometryBudgetMiB*1048576L*.85)
                    {values=candidate;break;}
                }
            }
            var result=new Dictionary<string,int>(countTiles);
            foreach(var tile in manifest.Tiles) result[tile.Id]=values[byId[tile.Id]];
            return result;
        }
    }
}
