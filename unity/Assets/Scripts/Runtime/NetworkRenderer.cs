using System.Collections.Generic;
using System.Linq;
using BusReplay.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace BusReplay
{
    /// <summary>Buduje statyczna geometrie sieci: plansze, wstegi tras i kolka przystankow.</summary>
    public static class NetworkRenderer
    {
        public const float RouteWidth = 6f;
        public const float StopDiameter = 12f;
        public const int StopSides = 16;
        public const float GroundMargin = 1000f;
        // Opposite directions can share a polyline. Keep the audit colour above that overlap.
        const float ReviewHeightOffset = .8f;

        public static GameObject Build(NetworkData net, Material ground, Material route, Material stop,
                                       IReplaySurface surface = null, ISet<string> modeledStops = null, BridgeProfiles bridges = null, Material reviewRoute = null)
        {
            var root = new GameObject("Network");
            var data=Prepare(net,surface,modeledStops,bridges,reviewRoute!=null);
            for(int i=0;i<data.Length;i++) UploadPart(root,i,data[i],ground,route,stop,reviewRoute);
            return root;
        }

        /// <summary>Pure managed geometry calculation; the supplied surface must be an immutable snapshot.</summary>
        public static CityMeshData[] Prepare(NetworkData net,IReplaySurface surface=null,ISet<string> modeledStops=null,BridgeProfiles bridges=null,bool highlightReview=false)
        {
            var segments=surface==null?net.Segments:Densify(net.Segments,surface);
            var reviewed = highlightReview ? segments.Where(s => s.RequiresReview).ToArray() : System.Array.Empty<NetworkSegment>();
            if (reviewed.Length > 0) segments = segments.Where(s => !s.RequiresReview).ToArray();
            var parts = new List<CityMeshData> {
                BuildGround(net.Bbox,surface),
                OnSurface(BuildRoutes(segments,surface,bridges),surface),
                OnSurface(BuildRouteLines(segments,surface,bridges),surface),
                OnSurface(BuildStops(modeledStops==null?net.Stops:net.Stops.Where(s=>!modeledStops.Contains(s.StopId)).ToArray()),surface)
            };
            if (reviewed.Length > 0)
            {
                parts.Add(OnSurface(BuildRoutes(reviewed,surface,bridges,ReviewHeightOffset),surface));
                parts.Add(OnSurface(BuildRouteLines(reviewed,surface,bridges,ReviewHeightOffset),surface));
            }
            return parts.ToArray();
        }

        public static void UploadPart(GameObject root,int part,CityMeshData data,Material ground,Material route,Material stop,Material reviewRoute=null)
        {
            string name = part switch
            {
                0 => "Ground",
                1 => "Routes",
                2 => "RouteLines",
                3 => "Stops",
                4 => "ReviewRoutes",
                _ => "ReviewRouteLines"
            };
            Material material = part == 0 ? ground : part == 3 ? stop : part >= 4 ? reviewRoute : route;
            AddMeshObject(root,name,data.Upload(name),material);
        }

        // Terrain has a few-metre grid: original long route segments would cut through hills.
        static NetworkSegment[] Densify(NetworkSegment[] segments, IReplaySurface surface)
        {
            var result = new NetworkSegment[segments.Length];

            for (int k=0; k<segments.Length; k++)
            {
                var seg=segments[k];
                var points=new List<Vector2>();
                for (int i=0; i+1<seg.Points.Length; i++)
                {
                    Vector2 a=seg.Points[i], b=seg.Points[i+1];
                    float step=Mathf.Min(surface.SpacingAt(a.x,a.y),surface.SpacingAt(b.x,b.y));
                    var rect=Rect.MinMaxRect(Mathf.Min(a.x,b.x)-1,Mathf.Min(a.y,b.y)-1,
                                            Mathf.Max(a.x,b.x)+1,Mathf.Max(a.y,b.y)+1);
                    int count=surface.Bounds.Overlaps(rect) ? Mathf.CeilToInt(Vector2.Distance(a,b)/step) : 1;
                    count=Mathf.Max(1,count);
                    for(int j=0;j<count;j++) points.Add(Vector2.Lerp(a,b,(float)j/count));
                }
                if(seg.Points.Length>0) points.Add(seg.Points[seg.Points.Length-1]);
                result[k]=new NetworkSegment {FromStop=seg.FromStop,ToStop=seg.ToStop,Routes=seg.Routes,RequiresReview=seg.RequiresReview,Points=points.ToArray()};
            }
            return result;
        }

        static CityMeshData OnSurface(CityMeshData mesh, IReplaySurface surface)
        {
            if(surface==null) return mesh;
            var v=mesh.Vertices;
            var valid=new bool[v.Length];
            for(int i=0;i<v.Length;i++)
            {
                valid[i]=TerrainSurface.TryGround(surface,v[i].x,v[i].z,out float y);
                v[i].y=y+v[i].y+0.25f;
            }
            mesh.Vertices=v;
            var topology=mesh.Topology;
            int stride=topology==MeshTopology.Lines ? 2 : 3;
            var original=mesh.Indices;
            var indices=new List<int>();
            for(int i=0;i<original.Length;i+=stride)
            {
                bool ok=true;
                for(int j=0;j<stride;j++) ok &= valid[original[i+j]];
                if(ok) for(int j=0;j<stride;j++) indices.Add(original[i+j]);
            }
            mesh.Indices=indices.ToArray();
            return mesh;
        }

        /// <summary>Cienkie linie 1 px, widoczne z duzej wysokosci.</summary>
        static CityMeshData BuildRouteLines(NetworkSegment[] segments,IReplaySurface surface,BridgeProfiles bridges,float heightOffset=0f)
        {
            var verts = new List<Vector3>();
            var idx = new List<int>();
            foreach (var seg in segments)
            {
                var p = seg.Points;
                for (int i = 0; i + 1 < p.Length; i++)
                {
                    int b = verts.Count;
                    verts.Add(RouteVertex(p[i],.06f+heightOffset,seg,surface,bridges));
                    verts.Add(RouteVertex(p[i+1],.06f+heightOffset,seg,surface,bridges));
                    idx.Add(b); idx.Add(b + 1);
                }
            }
            return new CityMeshData{Vertices=verts.ToArray(),Indices=idx.ToArray(),Topology=MeshTopology.Lines};
        }

        static void AddMeshObject(GameObject parent, string name, Mesh mesh, Material mat)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent.transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.receiveShadows = false;
        }

        static CityMeshData BuildGround(Rect bbox, IReplaySurface surface)
        {
            float x0 = bbox.xMin - GroundMargin, x1 = bbox.xMax + GroundMargin;
            float z0 = bbox.yMin - GroundMargin, z1 = bbox.yMax + GroundMargin;
            if(surface!=null)
            {
                var b=surface.Bounds;
                var vertices=new List<Vector3>();
                var triangles=new List<int>();
                void Quad(float a,float c,float d,float e)
                {
                    if(a>=d || c>=e) return;
                    int i=vertices.Count;
                    vertices.Add(new Vector3(a,0,c)); vertices.Add(new Vector3(a,0,e));
                    vertices.Add(new Vector3(d,0,e)); vertices.Add(new Vector3(d,0,c));
                    triangles.AddRange(new[] {i,i+1,i+2,i,i+2,i+3});
                }
                float left=Mathf.Clamp(b.xMin,x0,x1), right=Mathf.Clamp(b.xMax,x0,x1);
                float bottom=Mathf.Clamp(b.yMin,z0,z1), top=Mathf.Clamp(b.yMax,z0,z1);
                Quad(x0,z0,left,z1); Quad(right,z0,x1,z1);
                Quad(left,z0,right,bottom); Quad(left,top,right,z1);
                return new CityMeshData{Vertices=vertices.ToArray(),Indices=triangles.ToArray()};
            }
            return new CityMeshData {
                Vertices=new[] {
                    new Vector3(x0,0,z0),new Vector3(x0,0,z1),
                    new Vector3(x1,0,z1),new Vector3(x1,0,z0)
                },
                Indices=new[]{0,1,2,0,2,3}
            };
        }

        static Vector3 RouteVertex(Vector2 point,float offset,NetworkSegment segment,IReplaySurface surface,BridgeProfiles bridges)
        {
            float extra=0;
            if(bridges!=null&&bridges.TryHeight(segment.FromStop+">"+segment.ToStop,point.x,point.y,out float deck)&&
                TerrainSurface.TryGround(surface,point.x,point.y,out float ground)) extra=deck-ground;
            return new Vector3(point.x,offset+extra,point.y);
        }

        static CityMeshData BuildRoutes(NetworkSegment[] segments,IReplaySurface surface,BridgeProfiles bridges,float heightOffset=0f)
        {
            var verts = new List<Vector3>();
            var tris = new List<int>();
            const float half = RouteWidth * 0.5f;
            foreach (var seg in segments)
            {
                var p = seg.Points;
                for (int i = 0; i + 1 < p.Length; i++)
                {
                    Vector2 d = p[i + 1] - p[i];
                    float len = d.magnitude;
                    if (len < 1e-3f) continue;
                    d /= len;
                    Vector2 r = new Vector2(d.y, -d.x) * half;
                    int b = verts.Count;
                    verts.Add(RouteVertex(p[i]-r,.05f+heightOffset,seg,surface,bridges));
                    verts.Add(RouteVertex(p[i+1]-r,.05f+heightOffset,seg,surface,bridges));
                    verts.Add(RouteVertex(p[i+1]+r,.05f+heightOffset,seg,surface,bridges));
                    verts.Add(RouteVertex(p[i]+r,.05f+heightOffset,seg,surface,bridges));
                    tris.Add(b); tris.Add(b + 1); tris.Add(b + 2);
                    tris.Add(b); tris.Add(b + 2); tris.Add(b + 3);
                }
            }
            return new CityMeshData{Vertices=verts.ToArray(),Indices=tris.ToArray()};
        }

        static CityMeshData BuildStops(NetworkStop[] stops)
        {
            var verts = new List<Vector3>(stops.Length * (StopSides + 1));
            var tris = new List<int>(stops.Length * StopSides * 3);
            const float rad = StopDiameter * 0.5f;
            foreach (var s in stops)
            {
                int b = verts.Count;
                verts.Add(new Vector3(s.Pos.x, 0.1f, s.Pos.y));
                for (int i = 0; i < StopSides; i++)
                {
                    float a = i * Mathf.PI * 2f / StopSides;
                    verts.Add(new Vector3(s.Pos.x + Mathf.Cos(a) * rad, 0.1f, s.Pos.y + Mathf.Sin(a) * rad));
                }
                for (int i = 0; i < StopSides; i++)
                {
                    tris.Add(b);
                    tris.Add(b + 1 + (i + 1) % StopSides);
                    tris.Add(b + 1 + i);
                }
            }
            return new CityMeshData{Vertices=verts.ToArray(),Indices=tris.ToArray()};
        }
    }
}
