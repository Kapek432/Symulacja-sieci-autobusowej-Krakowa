using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using BusReplay.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace BusReplay
{
    /// <summary>Loads only an explicitly selected terrain bundle; owns generated GPU resources.</summary>
    public class TerrainView : MonoBehaviour
    {
        public TerrainSurface Surface { get; private set; }
        /// <summary>SHA-256 bajtow terrain.json; paczka OSM zapisuje, dla ktorego terenu powstala.</summary>
        public string ManifestSha256 { get; private set; }
        Mesh mesh;
        Material material;
        Texture2D texture, mapTexture;

        public static TerrainView Load(string manifestPath, Material template)
        {
            if (!File.Exists(manifestPath))
                throw new ReplayDataException("Brak terenu: " + manifestPath +
                    "\nPrzygotuj dane poleceniami z docs/UNITY_TERRAIN.md albo otworz scene BusReplay.");
            string json = File.ReadAllText(manifestPath);
            var m = TerrainManifest.Parse(json);
            string dir = Path.GetDirectoryName(manifestPath);
            byte[] h = ReadFile(dir, m.HeightsFile, m.GridSize*m.GridSize*4, m);
            byte[] mask = ReadFile(dir, m.ValidFile, m.GridSize*m.GridSize, m);
            var surface = TerrainSurface.Parse(json,h,mask);
            byte[] png = ReadFile(dir,m.TextureFile,64*1024*1024,m);
            var go = new GameObject("Terrain179");
            var view = go.AddComponent<TerrainView>();
            try
            {
                view.Surface = surface;
                using (var sha = SHA256.Create())
                    view.ManifestSha256 = BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(manifestPath))).Replace("-","").ToLowerInvariant();
                view.texture = new Texture2D(2,2,TextureFormat.RGBA32,false);
                if (!view.texture.LoadImage(png)) throw new ReplayDataException("Nieprawidlowy PNG terenu");
                if (view.texture.width > 4096 || view.texture.height > 4096)
                    throw new ReplayDataException("Tekstura terenu przekracza 4096 pikseli");
                view.texture.wrapMode = TextureWrapMode.Clamp;
                view.material = new Material(template) { name="Ortofotomapa GUGiK", mainTexture=view.texture, color=Color.white };
                view.mesh = BuildMesh(surface);
                go.AddComponent<MeshFilter>().sharedMesh = view.mesh;
                var renderer = go.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = view.material;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                return view;
            }
            catch { Destroy(go); throw; }
        }

        static byte[] ReadFile(string dir, string name, int maxBytes, TerrainManifest manifest)
        {
            string path = Path.Combine(dir,name);
            if (!File.Exists(path)) throw new ReplayDataException("Brak pliku terenu: " + path);
            if (new FileInfo(path).Length > maxBytes) throw new ReplayDataException("Za duzy plik terenu: " + path);
            byte[] bytes = File.ReadAllBytes(path);
            if (manifest.Hashes != null && manifest.Hashes.TryGetValue(name,out string expected))
            {
                using (var sha = SHA256.Create())
                {
                    string actual = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
                    if (actual != expected) throw new ReplayDataException("Niezgodne SHA-256 terenu: " + name);
                }
            }
            return bytes;
        }

        public static Mesh BuildMesh(TerrainSurface s)
        {
            int n=s.Size;
            var vertices=new Vector3[n*n];
            var uv=new Vector2[n*n];
            var indices=new List<int>((n-1)*(n-1)*6);
            for(int r=0;r<n;r++) for(int c=0;c<n;c++)
            {
                int i=r*n+c;
                vertices[i]=s.Vertex(r,c);
                uv[i]=new Vector2((float)c/(n-1),(float)r/(n-1));
                if(r==n-1 || c==n-1 || !s.CellValid(r,c)) continue;
                indices.Add(i); indices.Add(i+n); indices.Add(i+n+1);
                indices.Add(i); indices.Add(i+n+1); indices.Add(i+1);
            }
            var mesh=new Mesh {name="NMT179",indexFormat=IndexFormat.UInt32,vertices=vertices,uv=uv};
            mesh.SetTriangles(indices,0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        /// <summary>Styl mapy OSM: przygaszona i odbarwiona ortofotomapa; false przywraca oryginal.</summary>
        public void SetMapStyle(bool on)
        {
            if (on && mapTexture == null)
            {
                mapTexture = new Texture2D(texture.width, texture.height, TextureFormat.RGBA32, false)
                    { name = "Ortofotomapa (styl mapy)", wrapMode = TextureWrapMode.Clamp };
                mapTexture.SetPixels32(MapStyle(texture.GetPixels32(), OsmStyle.MapSaturation, OsmStyle.MapBrightness));
                mapTexture.Apply();
            }
            material.mainTexture = on ? mapTexture : texture;
        }

        /// <summary>Luminancja Rec. 601; rgb = lerp(lum, rgb, saturation) * brightness, alfa bez zmian.</summary>
        public static Color32[] MapStyle(Color32[] pixels, float saturation, float brightness)
        {
            var result = new Color32[pixels.Length];
            for (int i = 0; i < pixels.Length; i++)
            {
                var p = pixels[i];
                float lum = .299f*p.r + .587f*p.g + .114f*p.b;
                byte Channel(byte c) => (byte)Mathf.Clamp(Mathf.RoundToInt((lum + (c - lum)*saturation) * brightness), 0, 255);
                result[i] = new Color32(Channel(p.r), Channel(p.g), Channel(p.b), p.a);
            }
            return result;
        }

        void OnDestroy()
        {
            if(mapTexture!=null) Destroy(mapTexture);
            if(mesh!=null) Destroy(mesh);
            if(material!=null) Destroy(material);
            if(texture!=null) Destroy(texture);
        }
    }
}
