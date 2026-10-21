using System;
using System.Collections.Generic;
using UnityEngine;

namespace BusReplay.Core
{
    /// <summary>CPU height data survives texture eviction. Sampling follows displayed edge triangles.</summary>
    public class CitySurface : IReplaySurface
    {
        class Patch
        {
            public TerrainSurface Surface;
            public int Lod;
            public List<(Vector3 a,Vector3 b,Vector3 c)> Edges;
        }
        readonly Dictionary<string,Patch> patches=new Dictionary<string,Patch>();
        readonly float tileSize;
        public Rect Bounds {get; private set;}
        public event Action<Rect> Changed;
        public CitySurface(Rect bounds,float size) {Bounds=bounds;tileSize=size;}
        public bool Contains(float x,float z) => float.IsFinite(x)&&float.IsFinite(z)&&
            x>=Bounds.xMin&&x<=Bounds.xMax&&z>=Bounds.yMin&&z<=Bounds.yMax;

        public void SetTile(string id,int lod,TerrainSurface tile,int[] indices)
        {
            var patch=new Patch{Surface=tile,Lod=lod};
            if(indices!=null)
            {
                patch.Edges=new List<(Vector3,Vector3,Vector3)>();
                int n=tile.Size;
                for(int i=0;i<indices.Length;i+=3)
                {
                    int a=indices[i],b=indices[i+1],c=indices[i+2];
                    bool Edge(int p) => p/n<=1||p/n>=n-2||p%n<=1||p%n>=n-2;
                    if(Edge(a)||Edge(b)||Edge(c)) patch.Edges.Add((tile.Vertex(a/n,a%n),tile.Vertex(b/n,b%n),tile.Vertex(c/n,c%n)));
                }
            }
            patches[id]=patch;
            Changed?.Invoke(tile.Bounds);
        }

        public float SpacingAt(float x,float z)
        {
            string id=$"{Mathf.FloorToInt(x/tileSize)}_{Mathf.FloorToInt(z/tileSize)}";
            return patches.TryGetValue(id,out var p) ? p.Surface.SpacingAt(x,z) : tileSize/32;
        }

        public bool TryHeight(float x,float z,out float y)
        {
            y=0;
            if(!Contains(x,z)) return false;
            int ix=Mathf.FloorToInt(x/tileSize),iz=Mathf.FloorToInt(z/tileSize);
            // At shared edges an adjacent valid tile is allowed to own the point.
            for(int dz=0;dz>=-1;dz--) for(int dx=0;dx>=-1;dx--)
            {
                if(!patches.TryGetValue($"{ix+dx}_{iz+dz}",out var p)||!p.Surface.Contains(x,z)) continue;
                var b=p.Surface.Bounds; float step=p.Surface.SpacingAt(x,z);
                bool edge=x-b.xMin<=step*1.01f||b.xMax-x<=step*1.01f||z-b.yMin<=step*1.01f||b.yMax-z<=step*1.01f;
                if(p.Edges!=null&&edge)
                {
                    foreach(var t in p.Edges) if(TriangleHeight(x,z,t.a,t.b,t.c,out y)) return true;
                    continue;
                }
                if(p.Surface.TryHeight(x,z,out y)) return true;
            }
            return false;
        }

        public static bool TriangleHeight(float x,float z,Vector3 a,Vector3 b,Vector3 c,out float y)
        {
            y=0;
            float d=(b.z-c.z)*(a.x-c.x)+(c.x-b.x)*(a.z-c.z);
            if(Mathf.Abs(d)<1e-8f) return false;
            float u=((b.z-c.z)*(x-c.x)+(c.x-b.x)*(z-c.z))/d;
            float v=((c.z-a.z)*(x-c.x)+(a.x-c.x)*(z-c.z))/d;
            float w=1-u-v;
            if(u<-.00001f||v<-.00001f||w<-.00001f) return false;
            y=u*a.y+v*b.y+w*c.y;return true;
        }
    }
}
