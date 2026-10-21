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

        public static Dictionary<string,int> Limit(CityManifest manifest,Dictionary<string,int> desired,Vector3 camera)
        {
            int max=manifest.Levels.Length-1;
            var result=new Dictionary<string,int>();foreach(var tile in manifest.Tiles) result[tile.Id]=max;
            var ordered=new List<CityManifest.Tile>(manifest.Tiles);
            ordered.Sort((a,b)=>Vector2.Distance(a.Bounds.center,new Vector2(camera.x,camera.z)).CompareTo(Vector2.Distance(b.Bounds.center,new Vector2(camera.x,camera.z))));
            long baseTextures=(long)manifest.Tiles.Length*manifest.Levels[max].TextureSize*manifest.Levels[max].TextureSize*8;
            foreach(var tile in ordered)
            {
                if(!desired.TryGetValue(tile.Id,out int wanted)) continue;
                for(int next=wanted;next<max;next++)
                {
                    var candidate=new Dictionary<string,int>(result);candidate[tile.Id]=next;Balance(candidate,max);
                    int count=0;long bytes=baseTextures;
                    foreach(var p in candidate) if(p.Value<max) {count++;long t=manifest.Levels[p.Value].TextureSize;bytes+=t*t*8;}
                    if(count<=manifest.Runtime.DetailTileLimit&&bytes<=manifest.Runtime.TextureBudgetMiB*1048576L*.85)
                    {result=candidate;break;}
                }
            }
            return result;
        }
    }
}
