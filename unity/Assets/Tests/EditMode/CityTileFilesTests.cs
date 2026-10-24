using System;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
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
        static void Pump(CityView view,Camera camera,Func<bool> done)
        {
            var timer=System.Diagnostics.Stopwatch.StartNew();
            while(!done()&&timer.Elapsed.TotalSeconds<10) {view.Tick(camera);Thread.Sleep(1);}
            Assert.IsTrue(done(),"Tile preparation did not finish");
        }

        [Test] public void WorkerPreparationCreatesOnlyManagedBuffers()
        {
            string root=Path.Combine(Path.GetTempPath(),"city-test-"+Guid.NewGuid());
            try
            {
                var manifest=Bundle(root);
                var data=Task.Run(()=>CityTilePreparation.Load(root,manifest,manifest.Tiles[0],2,1)).GetAwaiter().GetResult();
                Assert.AreEqual(2,data.Lod);Assert.Greater(data.Terrain.Vertices.Length,0);
                Assert.AreEqual(1,data.Mask);Assert.IsNotNull(data.Patch);
                Assert.IsTrue(data.Surface.TryHeight(500,500,out float y));Assert.AreEqual(20,y);
            }
            finally {if(Directory.Exists(root))Directory.Delete(root,true);}
        }

        [Test] public void DisposingFullyUploadedInactiveCandidateReleasesBothTexturesAndGeometry()
        {
            string root=Path.Combine(Path.GetTempPath(),"city-test-"+Guid.NewGuid());
            var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            var parent=new GameObject("city-test-parent");CityTileTransition job=null;
            try
            {
                var manifest=Bundle(root);
                job=new CityTileTransition(root,manifest,manifest.Tiles[0],2,0,1,"0_0:2",1,true,
                    new CityTileView[0],new CityTilePreparation.StitchInput[0]);
                var timer=System.Diagnostics.Stopwatch.StartNew();bool ready=false;
                while(!ready&&timer.Elapsed.TotalSeconds<10)
                {ready=job.Advance(parent.transform,material,material);Thread.Sleep(1);}
                Assert.IsTrue(ready);Assert.IsFalse(job.Loaded.gameObject.activeInHierarchy);
                var renderer=job.Loaded.GetComponent<MeshRenderer>();var ownedMaterial=renderer.sharedMaterial;
                var photo=ownedMaterial.mainTexture;var mesh=job.Loaded.GetComponent<MeshFilter>().sharedMesh;
                job.Loaded.SetMapStyle(true);var map=ownedMaterial.mainTexture;
                Assert.AreNotSame(photo,map);
                job.Dispose();job.Dispose();
                Assert.IsTrue(photo==null,"Inactive candidate must release its photo texture");
                Assert.IsTrue(map==null,"Inactive candidate must release its map texture");
                Assert.IsTrue(mesh==null,"Inactive candidate must release its mesh");
                Assert.IsTrue(ownedMaterial==null,"Inactive candidate must release its material");
                Assert.IsTrue(material!=null,"Shared template remains owned by the caller");
            }
            finally
            {
                job?.Dispose();UnityEngine.Object.DestroyImmediate(parent);
                UnityEngine.Object.DestroyImmediate(material);if(Directory.Exists(root))Directory.Delete(root,true);
            }
        }

        [TestCase(0f)]
        [TestCase(.2f)]
        public void CameraMovementDiscardsHiddenUploadAndKeepsDisplayedOverview(float settleSeconds)
        {
            string root=Path.Combine(Path.GetTempPath(),"city-test-"+Guid.NewGuid());
            var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));CityView view=null;
            var cameraGo=new GameObject("city-test-camera");var target=new RenderTexture(640,480,16);
            try
            {
                var manifest=Bundle(root);manifest.Runtime.CameraSettleSeconds=settleSeconds;File.WriteAllText(Path.Combine(root,"city.json"),Newtonsoft.Json.JsonConvert.SerializeObject(manifest));
                view=CityView.Load(Path.Combine(root,"city.json"),material,material);
                var load=view.Initialize();while(load.MoveNext()) {}
                var camera=cameraGo.AddComponent<Camera>();camera.targetTexture=target;
                camera.transform.position=new Vector3(500,300,500);camera.transform.rotation=Quaternion.Euler(90,0,0);
                view.Tick(camera);
                Pump(view,camera,()=>view.GetComponentsInChildren<CityTileView>(true).Any(v=>v.Lod==2&&v.GetComponent<MeshFilter>()!=null));
                var hidden=view.GetComponentsInChildren<CityTileView>(true).Single(v=>v.Lod==2);
                Assert.IsFalse(hidden.gameObject.activeInHierarchy);
                var hiddenMesh=hidden.GetComponent<MeshFilter>().sharedMesh;
                var hiddenMaterial=hidden.GetComponent<MeshRenderer>().sharedMaterial;
                var hiddenTexture=hiddenMaterial.mainTexture;
                Assert.AreEqual(0,view.DetailCount);
                camera.transform.position=new Vector3(10000,20000,10000);view.Tick(camera);
                Pump(view,camera,()=>!view.HasPendingBuild);
                view.Tick(camera);
                Assert.IsFalse(view.HasPendingBuild,"Do not schedule from the previous camera's throttled selection");
                Assert.AreEqual(0,view.DetailCount);
                Assert.AreEqual(1,view.GetComponentsInChildren<CityTileView>(true).Length);
                Assert.IsTrue(hiddenMesh==null,"Cancelled inactive tile must release its mesh");
                Assert.IsTrue(hiddenMaterial==null,"Cancelled inactive tile must release its material");
                Assert.IsTrue(hiddenTexture==null,"Cancelled inactive tile must release its texture");
                Assert.IsTrue(view.Surface.TryHeight(500,500,out float y));Assert.AreEqual(20,y);
            }
            finally
            {
                if(view!=null)UnityEngine.Object.DestroyImmediate(view.gameObject);
                UnityEngine.Object.DestroyImmediate(cameraGo);UnityEngine.Object.DestroyImmediate(target);
                UnityEngine.Object.DestroyImmediate(material);if(Directory.Exists(root))Directory.Delete(root,true);
            }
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
        [Test] public void SchedulingFineTileDoesNotPublishItInTheSameTick()
        {
            string root=Path.Combine(Path.GetTempPath(),"city-test-"+Guid.NewGuid());
            var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));CityView view=null;
            var cameraGo=new GameObject("city-test-camera");var target=new RenderTexture(640,480,16);
            try
            {
                var manifest=Bundle(root);File.WriteAllText(Path.Combine(root,"city.json"),Newtonsoft.Json.JsonConvert.SerializeObject(manifest));
                view=CityView.Load(Path.Combine(root,"city.json"),material,material);
                var load=view.Initialize();while(load.MoveNext()) {}
                var camera=cameraGo.AddComponent<Camera>();camera.targetTexture=target;
                camera.transform.position=new Vector3(500,300,500);camera.transform.rotation=Quaternion.Euler(90,0,0);
                view.Tick(camera);
                Assert.AreEqual(0,view.DetailCount,"Scheduling must leave the displayed overview untouched");
                Assert.IsTrue(view.Surface.TryHeight(500,500,out float y));Assert.AreEqual(20,y);
                Assert.IsTrue(view.HasPendingBuild);
                Pump(view,camera,()=>!view.HasPendingBuild);
                Assert.IsNull(view.LastError);Assert.AreEqual(1,view.DetailCount);
                Assert.IsTrue(view.GetComponentsInChildren<CityTileView>().Any(v=>v.Lod==2));
            }
            finally
            {
                if(view!=null)UnityEngine.Object.DestroyImmediate(view.gameObject);
                UnityEngine.Object.DestroyImmediate(cameraGo);UnityEngine.Object.DestroyImmediate(target);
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
                Assert.IsNull(view.LastError,"Scheduling must not synchronously read the corrupt file");
                Pump(view,camera,()=>view.LastError!=null);
                Assert.AreEqual(0,view.DetailCount);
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
