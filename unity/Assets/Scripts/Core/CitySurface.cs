using System;
using System.Collections.Generic;
using UnityEngine;

namespace BusReplay.Core
{
    /// <summary>CPU height data survives texture eviction. Sampling follows displayed edge triangles.</summary>
    public class CitySurface : IReplaySurface
    {
        public sealed class Patch
        {
            public TerrainSurface Surface;
            public int Lod;
            public Dictionary<int,List<(Vector3 a,Vector3 b,Vector3 c)>> EdgeCells;
        }
        readonly Dictionary<(int x,int z),Patch> patches=new Dictionary<(int,int),Patch>();
        readonly float tileSize;
        public Rect Bounds {get; private set;}
        public event Action<Rect> Changed;
        public int LastTriangleTests {get;private set;}
        public CitySurface(Rect bounds,float size) {Bounds=bounds;tileSize=size;}
        public bool Contains(float x,float z) => float.IsFinite(x)&&float.IsFinite(z)&&
            x>=Bounds.xMin&&x<=Bounds.xMax&&z>=Bounds.yMin&&z<=Bounds.yMax;

        public void SetTile(string id,int lod,TerrainSurface tile,int[] indices)
        {
            SetTile(id,PrepareTile(lod,tile,indices));
        }

        public static Patch PrepareTile(int lod,TerrainSurface tile,int[] indices)
        {
            var patch=new Patch{Surface=tile,Lod=lod};
            if(indices!=null)
            {
                patch.EdgeCells=new Dictionary<int,List<(Vector3,Vector3,Vector3)>>();
                int n=tile.Size;
                for(int i=0;i<indices.Length;i+=3)
                {
                    int a=indices[i],b=indices[i+1],c=indices[i+2];
                    bool Edge(int p) => p/n<=1||p/n>=n-2||p%n<=1||p%n>=n-2;
                    if(!Edge(a)&&!Edge(b)&&!Edge(c))continue;
                    var va=tile.Vertex(a/n,a%n);var vb=tile.Vertex(b/n,b%n);var vc=tile.Vertex(c/n,c%n);
                    var bounds=tile.Bounds;float step=bounds.width/(n-1);
                    int loX=Mathf.Clamp(Mathf.FloorToInt((Mathf.Min(va.x,vb.x,vc.x)-bounds.xMin)/step-.0001f),0,n-2);
                    int hiX=Mathf.Clamp(Mathf.FloorToInt((Mathf.Max(va.x,vb.x,vc.x)-bounds.xMin)/step+.0001f),0,n-2);
                    int loZ=Mathf.Clamp(Mathf.FloorToInt((Mathf.Min(va.z,vb.z,vc.z)-bounds.yMin)/step-.0001f),0,n-2);
                    int hiZ=Mathf.Clamp(Mathf.FloorToInt((Mathf.Max(va.z,vb.z,vc.z)-bounds.yMin)/step+.0001f),0,n-2);
                    for(int z=loZ;z<=hiZ;z++)for(int x=loX;x<=hiX;x++)
                    {
                        int key=z*(n-1)+x;
                        if(!patch.EdgeCells.TryGetValue(key,out var triangles))patch.EdgeCells[key]=triangles=new List<(Vector3,Vector3,Vector3)>();
                        triangles.Add((va,vb,vc));
                    }
                }
            }
            return patch;
        }

        public void SetTile(string id,Patch patch)
        {
            // IDs are parsed only when a patch is published, never for each height query.
            int separator=id.IndexOf('_');
            var key=(int.Parse(id.Substring(0,separator),System.Globalization.CultureInfo.InvariantCulture),
                int.Parse(id.Substring(separator+1),System.Globalization.CultureInfo.InvariantCulture));
            patches[key]=patch;
            Changed?.Invoke(patch.Surface.Bounds);
        }

        /// <summary>Capture dictionary membership; prepared patches are immutable after publication.</summary>
        public CitySurface Snapshot()
        {
            var copy=new CitySurface(Bounds,tileSize);
            foreach(var p in patches) copy.patches.Add(p.Key,p.Value);
            return copy;
        }

        public float SpacingAt(float x,float z)
        {
            var id=(Mathf.FloorToInt(x/tileSize),Mathf.FloorToInt(z/tileSize));
            return patches.TryGetValue(id,out var p) ? p.Surface.SpacingAt(x,z) : tileSize/32;
        }

        public bool TryHeight(float x,float z,out float y)
        {
            y=0;LastTriangleTests=0;
            if(!Contains(x,z)) return false;
            int ix=Mathf.FloorToInt(x/tileSize),iz=Mathf.FloorToInt(z/tileSize);
            // At shared edges an adjacent valid tile is allowed to own the point.
            for(int dz=0;dz>=-1;dz--) for(int dx=0;dx>=-1;dx--)
            {
                if(!patches.TryGetValue((ix+dx,iz+dz),out var p)||!p.Surface.Contains(x,z)) continue;
                var b=p.Surface.Bounds; float step=p.Surface.SpacingAt(x,z);
                bool edge=x-b.xMin<=step*1.01f||b.xMax-x<=step*1.01f||z-b.yMin<=step*1.01f||b.yMax-z<=step*1.01f;
                if(p.EdgeCells!=null&&edge)
                {
                    int size=p.Surface.Size-1;
                    int col=Mathf.Clamp(Mathf.FloorToInt((x-b.xMin)/step),0,size-1),row=Mathf.Clamp(Mathf.FloorToInt((z-b.yMin)/step),0,size-1);
                    if(p.EdgeCells.TryGetValue(row*size+col,out var triangles))
                        foreach(var t in triangles){LastTriangleTests++;if(TriangleHeight(x,z,t.a,t.b,t.c,out y))return true;}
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
