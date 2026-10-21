using System;
using System.IO;
using System.Security.Cryptography;
using BusReplay.Core;
using Newtonsoft.Json.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using System.Text.RegularExpressions;

namespace BusReplay.Tests
{
    public class CityTileFilesTests
    {
        static string Hash(byte[] bytes)
        {using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();}
        static void FileEntry(JObject files,string root,string name,byte[] bytes)
        {
            File.WriteAllBytes(Path.Combine(root,name),bytes);
            files[name]=new JObject{["sha256"]=Hash(bytes),["bytes"]=bytes.Length};
        }
        static CityManifest Bundle(string root)
        {
            Directory.CreateDirectory(Path.Combine(root,"0_0"));
            var json=CityManifestTests.Fixture();var tile=(JObject)json["tiles"][0];var levels=new JArray();
            for(int lod=0;lod<4;lod++)
            {
                int n=(int)json["levels"][lod]["grid_size"],size=(int)json["levels"][lod]["texture_size"];
                var heights=new byte[n*n*4];var mask=new byte[n*n];
                for(int i=0;i<n*n;i++){Array.Copy(BitConverter.GetBytes(220f),0,heights,i*4,4);mask[i]=1;}
                string stem="0_0/L"+lod;var files=new JObject();
                FileEntry(files,root,stem+".f32",heights);FileEntry(files,root,stem+".mask",mask);
                var texture=new Texture2D(size,size,TextureFormat.RGBA32,false);
                var pixels=new Color32[size*size];for(int i=0;i<pixels.Length;i++)pixels[i]=new Color32(255,255,255,255);
                texture.SetPixels32(pixels);texture.Apply();
                FileEntry(files,root,stem+".png",texture.EncodeToPNG());UnityEngine.Object.DestroyImmediate(texture);
                var osm=new JObject{["schema_version"]=1,["terrain_identity"]=Hash(heights),["meshes"]=new JArray()};
                FileEntry(files,root,stem+"_osm.json",System.Text.Encoding.UTF8.GetBytes(osm.ToString()));
                levels.Add(new JObject{["heights"]=stem+".f32",["mask"]=stem+".mask",["texture"]=stem+".png",["osm"]=stem+"_osm.json",["files"]=files});
            }
            tile["levels"]=levels;return CityManifest.Parse(json.ToString());
        }
        [Test] public void BakedOverviewUsesMapTextureAndAccurateMemory()
        {
            string root=Path.Combine(Path.GetTempPath(),"city-test-"+Guid.NewGuid());
            var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));CityTileView view=null;
            try
            {
                var manifest=Bundle(root);var level=manifest.Tiles[0].Levels[3];
                var texture=new Texture2D(256,256,TextureFormat.RGBA32,false);
                var pixels=new Color32[256*256];for(int i=0;i<pixels.Length;i++)pixels[i]=new Color32(120,185,100,255);
                texture.SetPixels32(pixels);texture.Apply();var data=texture.EncodeToPNG();UnityEngine.Object.DestroyImmediate(texture);
                level.MapTexture="0_0/baked.png";level.MapTextureSize=256;
                File.WriteAllBytes(Path.Combine(root,level.MapTexture),data);
                level.Files[level.MapTexture]=new CityManifest.FileInfo{Sha256=Hash(data),Bytes=data.Length};
                // Valid baked mode must not load vector OSM at all.
                File.WriteAllText(Path.Combine(root,level.Osm),"broken unused OSM");
                view=CityTileView.Load(root,manifest,manifest.Tiles[0],3,material,material);
                Assert.AreEqual(0,view.transform.childCount);
                Assert.AreEqual((128L*128+256L*256)*4,view.TextureBytes);
                Assert.AreEqual(256,view.GetComponent<MeshRenderer>().sharedMaterial.mainTexture.width);
                view.SetMapStyle(false);Assert.AreEqual(128,view.GetComponent<MeshRenderer>().sharedMaterial.mainTexture.width);
                view.SetMapStyle(true);Assert.AreEqual(256,view.GetComponent<MeshRenderer>().sharedMaterial.mainTexture.width);
            }
            finally
            {
                if(view!=null)UnityEngine.Object.DestroyImmediate(view.gameObject);
                UnityEngine.Object.DestroyImmediate(material);if(Directory.Exists(root))Directory.Delete(root,true);
            }
        }
        [Test] public void CoarseReactivationUpdatesSamplerEvenWhenMaskUnchanged()
        {
            string root=Path.Combine(Path.GetTempPath(),"city-test-"+Guid.NewGuid());
            var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));CityTileView view=null;
            try
            {
                var manifest=Bundle(root);
                view=CityTileView.Load(root,manifest,manifest.Tiles[0],3,material,material);
                var city=new CitySurface(manifest.Bounds,1000);view.Stitch(0,city);
                city.SetTile("0_0",0,CitySurfaceTests.Patch(0,0,240),null);
                Assert.IsTrue(city.TryHeight(500,500,out float fine));Assert.AreEqual(40,fine);
                view.Stitch(0,city,true);
                Assert.IsTrue(city.TryHeight(500,500,out float coarse));Assert.AreEqual(20,coarse);
            }
            finally
            {
                if(view!=null)UnityEngine.Object.DestroyImmediate(view.gameObject);
                UnityEngine.Object.DestroyImmediate(material);if(Directory.Exists(root))Directory.Delete(root,true);
            }
        }
        [Test] public void StyleChangeAppliesToFutureOverviewLoads()
        {
            string root=Path.Combine(Path.GetTempPath(),"city-test-"+Guid.NewGuid());
            var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));CityView view=null;
            try
            {
                var manifest=Bundle(root);File.WriteAllText(Path.Combine(root,"city.json"),Newtonsoft.Json.JsonConvert.SerializeObject(manifest));
                view=CityView.Load(Path.Combine(root,"city.json"),material,material);view.SetMapStyle(false);
                var load=view.Initialize();while(load.MoveNext()) {}
                Assert.IsTrue(view.Ready);
                var tile=view.GetComponentInChildren<CityTileView>();
                var texture=(Texture2D)tile.GetComponent<MeshRenderer>().sharedMaterial.mainTexture;
                Assert.AreEqual(1,texture.GetPixel(0,0).r,.005);
            }
            finally
            {
                if(view!=null)UnityEngine.Object.DestroyImmediate(view.gameObject);
                UnityEngine.Object.DestroyImmediate(material);if(Directory.Exists(root))Directory.Delete(root,true);
            }
        }
        [Test] public void MissingFineTileKeepsOverview()
        {
            string root=Path.Combine(Path.GetTempPath(),"city-test-"+Guid.NewGuid());
            var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));CityView view=null;
            var cameraGo=new GameObject("city-test-camera");var target=new RenderTexture(640,480,16);
            try
            {
                var manifest=Bundle(root);File.WriteAllText(Path.Combine(root,"city.json"),Newtonsoft.Json.JsonConvert.SerializeObject(manifest));
                view=CityView.Load(Path.Combine(root,"city.json"),material,material);
                var load=view.Initialize();while(load.MoveNext()) {}
                File.WriteAllBytes(Path.Combine(root,manifest.Tiles[0].Levels[2].Heights),new byte[1]);
                var camera=cameraGo.AddComponent<Camera>();camera.targetTexture=target;
                camera.transform.position=new Vector3(500,300,500);camera.transform.rotation=Quaternion.Euler(90,0,0);
                LogAssert.Expect(LogType.Warning,new Regex("Kafelek miasta:"));
                view.Tick(camera);
                Assert.IsNotNull(view.LastError);Assert.AreEqual(0,view.DetailCount);
                Assert.IsTrue(view.Surface.TryHeight(500,500,out float y));Assert.AreEqual(20,y);
            }
            finally
            {
                if(view!=null)UnityEngine.Object.DestroyImmediate(view.gameObject);
                var notice=GameObject.Find("NoticeOverlay");if(notice!=null)UnityEngine.Object.DestroyImmediate(notice);
                var failed=GameObject.Find("City 0_0 L2");if(failed!=null)UnityEngine.Object.DestroyImmediate(failed);
                UnityEngine.Object.DestroyImmediate(cameraGo);UnityEngine.Object.DestroyImmediate(target);
                UnityEngine.Object.DestroyImmediate(material);if(Directory.Exists(root))Directory.Delete(root,true);
            }
        }
    }
}
