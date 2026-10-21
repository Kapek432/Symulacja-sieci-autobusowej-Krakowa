using System;
using System.Collections.Generic;
using System.Text;
using BusReplay.Core;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace BusReplay
{
    public class CityTileView : MonoBehaviour
    {
        public TerrainSurface Surface {get;private set;}
        public int Lod {get;private set;}
        public CityManifest.Tile Tile {get;private set;}
        public int[] Indices {get;private set;}
        public long TextureBytes {get;private set;}
        public long GeometryBytes {get;private set;}
        readonly List<Mesh> meshes=new List<Mesh>();
        readonly List<Material> materials=new List<Material>();
        readonly List<GameObject> osmObjects=new List<GameObject>();
        readonly List<(OsmMesh data,Mesh mesh,string layer)> osmMeshes=new List<(OsmMesh,Mesh,string)>();
        Mesh terrainMesh;
        Material groundMaterial;
        Texture2D photo,map;
        int lastMask=-1;

        public static CityTileView Load(string root,CityManifest manifest,CityManifest.Tile tile,int lod,Material ground,Material osm)
        {
            var go=new GameObject("City "+tile.Id+" L"+lod);
            var view=go.AddComponent<CityTileView>();
            try
            {
                view.Tile=tile;view.Lod=lod;
                view.Surface=manifest.LoadSurface(root,tile,lod);
                var level=tile.Levels[lod];
                view.photo=new Texture2D(2,2,TextureFormat.RGBA32,false);
                if(!view.photo.LoadImage(CityManifest.ReadFile(root,level.Texture,level.Files))||
                    view.photo.width!=manifest.Levels[lod].TextureSize||view.photo.height!=manifest.Levels[lod].TextureSize)
                    throw new ReplayDataException("Nieprawidlowa tekstura miasta");
                view.photo.wrapMode=TextureWrapMode.Clamp;
                view.photo.filterMode=FilterMode.Bilinear;
                view.groundMaterial=new Material(ground){mainTexture=view.photo,color=Color.white};
                view.materials.Add(view.groundMaterial);
                view.terrainMesh=TerrainView.BuildMesh(view.Surface);
                view.meshes.Add(view.terrainMesh);
                view.Indices=view.terrainMesh.triangles;
                go.AddComponent<MeshFilter>().sharedMesh=view.terrainMesh;
                var groundRenderer=go.AddComponent<MeshRenderer>();groundRenderer.sharedMaterial=view.groundMaterial;
                groundRenderer.shadowCastingMode=ShadowCastingMode.Off;groundRenderer.receiveShadows=false;
                if(level.MapTexture!=null)
                {
                    view.map=new Texture2D(2,2,TextureFormat.RGBA32,false);
                    if(!view.map.LoadImage(CityManifest.ReadFile(root,level.MapTexture,level.Files))||view.map.width!=level.MapTextureSize||view.map.height!=level.MapTextureSize)
                        throw new ReplayDataException("Nieprawidlowa wypalona tekstura mapy");
                    view.map.wrapMode=TextureWrapMode.Clamp;view.map.filterMode=FilterMode.Bilinear;
                }
                else try {view.LoadOsm(root,level,osm);} catch(Exception ex) {Debug.LogWarning("OSM "+tile.Id+": "+ex.Message);}
                view.SetMapStyle(true);
                view.UpdateMemory();
                return view;
            }
            catch {Release(go);throw;}
        }

        void LoadOsm(string root,CityManifest.TileLevel level,Material template)
        {
            var m=JObject.Parse(Encoding.UTF8.GetString(CityManifest.ReadFile(root,level.Osm,level.Files)));
            if((string)m["terrain_identity"]!=level.Files[level.Heights].Sha256)
                throw new ReplayDataException("OSM dla innej siatki terenu");
            foreach(var entry in (JArray)m["meshes"])
            {
                string layer=(string)entry["layer"],name=(string)entry["file"];
                if(!OsmStyle.IsLayer(layer)) throw new ReplayDataException("Nieznana warstwa OSM");
                var data=OsmMeshFile.Parse(CityManifest.ReadFile(root,name,level.Files),(int)entry["vertices"],(int)entry["indices"]);
                Mesh mesh=OsmView.BuildMesh(data,Surface,OsmStyle.Offset(layer));
                meshes.Add(mesh);osmMeshes.Add((data,mesh,layer));
                var material=new Material(template){color=OsmStyle.Color(layer),renderQueue=(int)RenderQueue.Geometry+OsmStyle.RenderOrder(layer)};
                materials.Add(material);
                var child=new GameObject(layer);child.transform.SetParent(transform,false);
                child.AddComponent<MeshFilter>().sharedMesh=mesh;
                var renderer=child.AddComponent<MeshRenderer>();renderer.sharedMaterial=material;
                renderer.shadowCastingMode=ShadowCastingMode.Off;renderer.receiveShadows=false;
                osmObjects.Add(child);
            }
        }

        public static int[] BuildIndices(TerrainSurface s,int neighbourMask)
        {
            int n=s.Size;var result=new List<int>((n-1)*(n-1)*6);
            int Map(int p)
            {
                int r=p/n,c=p%n;
                if((neighbourMask&1)!=0&&r==n-1&&(c&1)==1) c--;
                if((neighbourMask&2)!=0&&c==n-1&&(r&1)==1) r--;
                if((neighbourMask&4)!=0&&r==0&&(c&1)==1) c--;
                if((neighbourMask&8)!=0&&c==0&&(r&1)==1) r--;
                return r*n+c;
            }
            void Triangle(int a,int b,int c)
            {
                a=Map(a);b=Map(b);c=Map(c);if(a==b||b==c||a==c) return;
                if(!s.NodeValid(a/n,a%n)||!s.NodeValid(b/n,b%n)||!s.NodeValid(c/n,c%n)) return;
                result.Add(a);result.Add(b);result.Add(c);
            }
            for(int r=0;r<n-1;r++) for(int c=0;c<n-1;c++)
            {
                if(!s.CellValid(r,c)) continue;
                int i=r*n+c;
                Triangle(i,i+n,i+n+1);Triangle(i,i+n+1,i+1);
            }
            return result.ToArray();
        }

        public void Stitch(int mask,CitySurface city,bool force=false)
        {
            if(mask==lastMask)
            {
                if(force) city.SetTile(Tile.Id,Lod,Surface,Indices);
                return;
            }
            int previous=lastMask;lastMask=mask;
            Indices=BuildIndices(Surface,mask);
            if(mask!=0||previous>=0) {terrainMesh.SetTriangles(Indices,0);terrainMesh.RecalculateNormals();}
            city.SetTile(Tile.Id,Lod,Surface,Indices);
            if(mask!=0||previous>0) foreach(var item in osmMeshes)
            {
                var projected=ProjectOsm(item.data,Surface,Indices,OsmStyle.Offset(item.layer));
                item.mesh.Clear();item.mesh.vertices=projected.vertices;item.mesh.SetTriangles(projected.triangles,0);item.mesh.RecalculateBounds();
                if(Application.isPlaying) Destroy(projected);else DestroyImmediate(projected);
            }
            UpdateMemory();
        }

        public void SetMapStyle(bool on)
        {
            if(on&&map==null)
            {
                map=new Texture2D(photo.width,photo.height,TextureFormat.RGBA32,false){wrapMode=TextureWrapMode.Clamp};
                map.SetPixels32(TerrainView.MapStyle(photo.GetPixels32(),OsmStyle.MapSaturation,OsmStyle.MapBrightness));map.Apply();
            }
            groundMaterial.mainTexture=on?map:photo;
            foreach(var child in osmObjects) child.SetActive(on);
            UpdateMemory();
        }

        /// <summary>Clip OSM faces to the stitched ground; vertex-only draping can cut through a saddle.</summary>
        public static Mesh ProjectOsm(OsmMesh data,TerrainSurface surface,int[] groundIndices,float offset)
        {
            int n=surface.Size;var bounds=surface.Bounds;
            float sx=bounds.width/(n-1),sz=bounds.height/(n-1);
            var bins=new Dictionary<int,List<int>>();
            var ground=new List<(Vector3 a,Vector3 b,Vector3 c)>();
            for(int i=0;i<groundIndices.Length;i+=3)
            {
                Vector3 a=surface.Vertex(groundIndices[i]/n,groundIndices[i]%n),
                    b=surface.Vertex(groundIndices[i+1]/n,groundIndices[i+1]%n),
                    c=surface.Vertex(groundIndices[i+2]/n,groundIndices[i+2]%n);
                int x0=Mathf.Clamp(Mathf.FloorToInt((Mathf.Min(a.x,b.x,c.x)-bounds.xMin)/sx),0,n-2);
                int x1=Mathf.Clamp(Mathf.FloorToInt((Mathf.Max(a.x,b.x,c.x)-bounds.xMin)/sx),0,n-2);
                int z0=Mathf.Clamp(Mathf.FloorToInt((Mathf.Min(a.z,b.z,c.z)-bounds.yMin)/sz),0,n-2);
                int z1=Mathf.Clamp(Mathf.FloorToInt((Mathf.Max(a.z,b.z,c.z)-bounds.yMin)/sz),0,n-2);
                if(x0>1&&z0>1&&x1<n-3&&z1<n-3) continue;
                int index=ground.Count;ground.Add((a,b,c));
                for(int z=z0;z<=z1;z++)for(int x=x0;x<=x1;x++)
                {int key=z*n+x;if(!bins.TryGetValue(key,out var list))bins[key]=list=new List<int>();list.Add(index);}
            }
            var original=OsmView.BuildMesh(data,surface,offset);
            var v=original.vertices;var indices=original.triangles;
            var vertices=new List<Vector3>();var triangles=new List<int>();var copied=new Dictionary<int,int>();
            int Copy(int index)
            {if(!copied.TryGetValue(index,out int result)){result=vertices.Count;vertices.Add(v[index]);copied[index]=result;}return result;}
            for(int i=0;i<indices.Length;i+=3)
            {
                var a=v[indices[i]];var b=v[indices[i+1]];var c=v[indices[i+2]];
                var centre=(a+b+c)/3;
                bool edge=centre.x-bounds.xMin<=sx*1.01f||bounds.xMax-centre.x<=sx*1.01f||
                    centre.z-bounds.yMin<=sz*1.01f||bounds.yMax-centre.z<=sz*1.01f;
                if(!edge) {triangles.Add(Copy(indices[i]));triangles.Add(Copy(indices[i+1]));triangles.Add(Copy(indices[i+2]));continue;}
                int col=Mathf.Clamp(Mathf.FloorToInt((centre.x-bounds.xMin)/sx),0,n-2);
                int row=Mathf.Clamp(Mathf.FloorToInt((centre.z-bounds.yMin)/sz),0,n-2);
                if(!bins.TryGetValue(row*n+col,out var candidates)) continue;
                foreach(int candidate in candidates)
                {
                    var g=ground[candidate];
                    var poly=new List<Vector2>{new Vector2(a.x,a.z),new Vector2(b.x,b.z),new Vector2(c.x,c.z)};
                    var clip=new[]{new Vector2(g.a.x,g.a.z),new Vector2(g.b.x,g.b.z),new Vector2(g.c.x,g.c.z)};
                    for(int e=0;e<3&&poly.Count>0;e++)
                    {
                        Vector2 p=clip[e],q=clip[(e+1)%3],d=q-p;
                        float Distance(Vector2 point)=>d.x*(point.y-p.y)-d.y*(point.x-p.x);
                        var output=new List<Vector2>();Vector2 last=poly[poly.Count-1];float ld=Distance(last);
                        foreach(var point in poly)
                        {
                            float pd=Distance(point);bool inside=pd<=.0001f,wasInside=ld<=.0001f;
                            if(inside!=wasInside&&Mathf.Abs(ld-pd)>1e-8f) output.Add(Vector2.Lerp(last,point,ld/(ld-pd)));
                            if(inside) output.Add(point);last=point;ld=pd;
                        }
                        poly=output;
                    }
                    if(poly.Count<3) continue;
                    int start=vertices.Count;
                    foreach(var point in poly)
                    {
                        CitySurface.TriangleHeight(point.x,point.y,g.a,g.b,g.c,out float y);
                        vertices.Add(new Vector3(point.x,y+offset,point.y));
                    }
                    for(int j=1;j+1<poly.Count;j++)
                    {
                        var d=poly[j]-poly[0];var e=poly[j+1]-poly[0];
                        if(Mathf.Abs(d.x*e.y-d.y*e.x)<1e-5f) continue;
                        triangles.Add(start);triangles.Add(start+j);triangles.Add(start+j+1);
                    }
                }
            }
            if(Application.isPlaying) Destroy(original);else DestroyImmediate(original);
            var result=new Mesh{indexFormat=IndexFormat.UInt32};result.SetVertices(vertices);result.SetTriangles(triangles,0);result.RecalculateBounds();return result;
        }

        void UpdateMemory()
        {
            TextureBytes=(photo!=null?(long)photo.width*photo.height*4:0)+(map!=null?(long)map.width*map.height*4:0);
            GeometryBytes=0;foreach(var mesh in meshes) GeometryBytes+=(long)mesh.vertexCount*32+(long)mesh.GetIndexCount(0)*4;
        }
        void OnDestroy()
        {
            foreach(var mesh in meshes) Release(mesh);
            foreach(var material in materials) Release(material);
            Release(photo);Release(map);
        }
        static void Release(UnityEngine.Object value)
        {if(value==null)return;if(Application.isPlaying)Destroy(value);else DestroyImmediate(value);}
    }
}
