using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class CityNetworkViewTests
    {
        [Test] public void RuntimeRefreshSchedulesBeforePublishingGeometry()
        {
            var city=new CitySurface(new Rect(0,0,1000,1000),1000);
            city.SetTile("0_0",3,CitySurfaceTests.Patch(0,0,220),null);
            var net=new NetworkData{Bbox=city.Bounds,Stops=new NetworkStop[0],
                Segments=new[]{new NetworkSegment{FromStop="a",ToStop="b",Routes=new[]{"179"},
                    Points=new[]{new Vector2(100,100),new Vector2(900,900)}}}};
            var go=new GameObject("network-test");
            var mat=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            try
            {
                var view=go.AddComponent<CityNetworkView>();view.Bind(net,city,1000,mat,mat,mat,null);
                view.RefreshIncremental();
                Assert.AreEqual(0,go.transform.childCount,"Runtime refresh must schedule CPU work before creating objects");
                Pump(view);
                Assert.AreEqual(4,go.GetComponentsInChildren<MeshFilter>().Length);
                Assert.AreEqual(MeshTopology.Lines,go.transform.GetChild(0).Find("RouteLines").GetComponent<MeshFilter>().sharedMesh.GetTopology(0));
                Assert.AreEqual(20.30f,go.transform.GetChild(0).Find("Routes").GetComponent<MeshFilter>().sharedMesh.vertices[0].y,.001f);
                city.SetTile("0_0",0,CitySurfaceTests.Patch(0,0,240),null);
                view.RefreshIncremental(0);
                var timer=System.Diagnostics.Stopwatch.StartNew();
                while(go.transform.childCount<2&&timer.ElapsedMilliseconds<10000)
                {view.RefreshIncremental(0);System.Threading.Thread.Sleep(1);}
                Assert.AreEqual(2,go.transform.childCount,"Replacement must be staged while the old root stays visible");
                Assert.IsTrue(go.transform.GetChild(0).gameObject.activeSelf);
                Assert.IsFalse(go.transform.GetChild(1).gameObject.activeSelf);
                var discardedMesh=go.transform.GetChild(1).GetComponentInChildren<MeshFilter>(true).sharedMesh;
                city.SetTile("0_0",0,CitySurfaceTests.Patch(0,0,260),null);
                view.RefreshIncremental(0);
                Assert.AreEqual(1,go.transform.childCount,"Stale hidden buffers must be destroyed");
                Assert.IsTrue(discardedMesh==null,"Discarding an inactive candidate must release its uploaded meshes");
                Pump(view);
                Assert.AreEqual(60.30f,go.transform.GetChild(0).Find("Routes").GetComponent<MeshFilter>().sharedMesh.vertices[0].y,.001f);
            }
            finally {Object.DestroyImmediate(go);Object.DestroyImmediate(mat);}
        }

        static void Pump(CityNetworkView view)
        {
            var timer=System.Diagnostics.Stopwatch.StartNew();
            while(view.HasPendingBuild&&timer.ElapsedMilliseconds<10000)
            {view.RefreshIncremental();System.Threading.Thread.Sleep(1);}
            Assert.IsFalse(view.HasPendingBuild,"Network worker did not finish");
        }

        sealed class GatedSurface : IReplaySurface
        {
            readonly int mainThread=System.Threading.Thread.CurrentThread.ManagedThreadId;
            public readonly System.Threading.ManualResetEventSlim Entered=new System.Threading.ManualResetEventSlim();
            public readonly System.Threading.ManualResetEventSlim Release=new System.Threading.ManualResetEventSlim();
            public int WorkerSamples;
            public Rect Bounds=>new Rect(0,0,2000,1000);
            public event System.Action<Rect> Changed {add {} remove {}}
            public bool Contains(float x,float z)=>Bounds.Contains(new Vector2(x,z));
            public bool TryHeight(float x,float z,out float y) {y=20;return true;}
            public float SpacingAt(float x,float z)
            {
                if(System.Threading.Thread.CurrentThread.ManagedThreadId!=mainThread)
                {System.Threading.Interlocked.Increment(ref WorkerSamples);Entered.Set();Release.Wait(10000);}
                return 100;
            }
        }

        [Test] public void SyncRefreshDoesNotStartAnotherWorkerWhileDiscardedPreparationRuns()
        {
            var surface=new GatedSurface();var go=new GameObject("network-test");
            var mat=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            var net=new NetworkData{Bbox=surface.Bounds,Stops=new NetworkStop[0],
                Segments=new[]{new NetworkSegment{FromStop="a",ToStop="b",Routes=new[]{"179"},
                    Points=new[]{new Vector2(100,100),new Vector2(1900,900)}}}};
            try
            {
                var view=go.AddComponent<CityNetworkView>();view.Bind(net,surface,1000,mat,mat,mat,null);
                view.RefreshIncremental();Assert.IsTrue(surface.Entered.Wait(10000));
                view.Refresh(0);view.RefreshIncremental();
                System.Threading.Thread.Sleep(50);
                Assert.AreEqual(1,surface.WorkerSamples,"Discarded work still occupies the single worker slot");
                surface.Release.Set();Pump(view);
            }
            finally {surface.Release.Set();Object.DestroyImmediate(go);Object.DestroyImmediate(mat);}
        }

        [Test] public void SurfaceSnapshotKeepsCapturedPatchAfterReplacement()
        {
            var city=new CitySurface(new Rect(0,0,1000,1000),1000);
            city.SetTile("0_0",3,CitySurfaceTests.Patch(0,0,220),null);
            var captured=city.Snapshot();
            city.SetTile("0_0",0,CitySurfaceTests.Patch(0,0,260),null);
            Assert.IsTrue(captured.TryHeight(500,500,out float oldHeight));
            Assert.IsTrue(city.TryHeight(500,500,out float newHeight));
            Assert.AreEqual(40,newHeight-oldHeight,.001f);
        }

        [Test] public void PausedLodChangeRefreshesRouteHeight()
        {
            var city=new CitySurface(new Rect(0,0,1000,1000),1000);
            city.SetTile("0_0",3,CitySurfaceTests.Patch(0,0,220),null);
            var net=new NetworkData{Bbox=new Rect(0,0,1000,1000),Stops=new NetworkStop[0],
                Segments=new[]{new NetworkSegment{FromStop="a",ToStop="b",Routes=new[]{"179"},
                    Points=new[]{new Vector2(100,100),new Vector2(900,900)}}}};
            var go=new GameObject("network-test");
            var mat=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            try
            {
                var view=go.AddComponent<CityNetworkView>();view.Bind(net,city,1000,mat,mat,mat,null);
                view.Refresh(1000);
                float before=go.GetComponentsInChildren<MeshFilter>()[1].sharedMesh.vertices[0].y;
                city.SetTile("0_0",0,CitySurfaceTests.Patch(0,0,240),null);
                view.Refresh(1000);
                float after=go.GetComponentsInChildren<MeshFilter>()[1].sharedMesh.vertices[0].y;
                Assert.AreEqual(20,after-before,.001);
            }
            finally {Object.DestroyImmediate(go);Object.DestroyImmediate(mat);}
        }
    }
}
