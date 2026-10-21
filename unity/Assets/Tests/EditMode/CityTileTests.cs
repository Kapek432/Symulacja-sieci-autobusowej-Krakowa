using System.Collections.Generic;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class CityTileTests
    {
        [Test] public void StitchedEdgeDoesNotKeepOddBoundaryVertices()
        {
            var s=CitySurfaceTests.Patch(0,0);
            int[] indices=CityTileView.BuildIndices(s,1); // north neighbour is coarser
            CollectionAssert.DoesNotContain(indices,7);
            Assert.IsTrue(System.Array.Exists(indices,i=>i==6));
            Assert.IsTrue(System.Array.Exists(indices,i=>i==8));
        }
        [Test] public void StitchedEdgeDoesNotUseInvalidCollapsedNode()
        {
            var mask=new byte[]{1,1,1,1,1,1,0,1,1};
            var s=CitySurfaceTests.Patch(0,0,220,mask);
            CollectionAssert.DoesNotContain(CityTileView.BuildIndices(s,1),6);
        }
        [Test] public void CacheAccountsPendingReleasesAndRejectsStaleToken()
        {
            var cache=new CityTileCache(100,100,2);
            long a=cache.Request("a");
            Assert.IsTrue(cache.TryReserve("a",a,60,10));
            cache.Release("a",a);
            long b=cache.Request("b");
            Assert.IsFalse(cache.TryReserve("b",b,60,10));
            cache.CollectReleased();
            Assert.IsTrue(cache.TryReserve("b",b,60,10));
            long newer=cache.Request("b");
            Assert.IsFalse(cache.IsCurrent("b",b));
            Assert.IsTrue(cache.IsCurrent("b",newer));
        }
        [Test] public void FullCacheAllowsReplacementButStillCountsBothAllocations()
        {
            var cache=new CityTileCache(100,100,1);long old=cache.Request("a:1");
            Assert.IsTrue(cache.TryReserve("a:1",old,40,40));long next=cache.Request("a:0");
            Assert.IsFalse(cache.TryReserve("a:0",next,70,40,"a:1"));
            Assert.IsTrue(cache.TryReserve("a:0",next,50,50,"a:1"));
            Assert.AreEqual(90,cache.TextureBytes);cache.Release("a:1",old);cache.CollectReleased();
            Assert.AreEqual(1,cache.Count);Assert.AreEqual(50,cache.TextureBytes);
        }
        [Test] public void SelectionReservesSpaceForAnInFlightReplacement()
        {
            var m=CityManifest.Parse(CityManifestTests.Fixture().ToString());m.Runtime.TextureBudgetMiB=10;
            var wanted=new Dictionary<string,int>{{"0_0",0}};
            Assert.Greater(CityTileSelection.Limit(m,wanted,Vector3.zero)["0_0"],0);
            m.Runtime.TextureBudgetMiB=32;m.Runtime.GeometryBudgetMiB=3;
            Assert.Greater(CityTileSelection.Limit(m,wanted,Vector3.zero)["0_0"],0);
        }
        [Test] public void CityRejectsIncompatibleNetworkOrigin()
        {
            var manifest=CityManifest.Parse(CityManifestTests.Fixture().ToString());
            manifest.CheckNetworkOrigin(new NetworkData());
            Assert.Throws<ReplayDataException>(()=>manifest.CheckNetworkOrigin(new NetworkData{OriginLat=51}));
        }
        [Test] public void NeighbourLodsAreBalanced()
        {
            var m=CityManifest.Parse(CityManifestTests.Fixture().ToString());
            var choices=new Dictionary<string,int>{{"0_0",0},{"1_0",3},{"2_0",3}};
            CityTileSelection.Balance(choices,3);
            Assert.AreEqual(1,choices["1_0"]);Assert.AreEqual(2,choices["2_0"]);
        }
        [Test] public void DetailSelectionStaysBalancedUnderBudget()
        {
            var fixture=CityManifestTests.Fixture();var tiles=new Newtonsoft.Json.Linq.JArray();
            var template=fixture["tiles"][0];var desired=new Dictionary<string,int>();
            for(int x=0;x<5;x++) for(int z=0;z<5;z++)
            {
                var tile=template.DeepClone();string id=$"{x}_{z}";
                tile["id"]=id;tile["ix"]=x;tile["iz"]=z;
                tile["rect"]=new Newtonsoft.Json.Linq.JArray(x*1000,z*1000,(x+1)*1000,(z+1)*1000);
                tiles.Add(tile);desired[id]=0;
            }
            fixture["tiles"]=tiles;fixture["local_rect"]=new Newtonsoft.Json.Linq.JArray(0,0,5000,5000);
            var manifest=CityManifest.Parse(fixture.ToString());
            manifest.Runtime.DetailTileLimit=9;manifest.Runtime.TextureBudgetMiB=32;
            var result=CityTileSelection.Limit(manifest,desired,new Vector3(2500,500,2500));
            int detail=0;long bytes=25L*128*128*8;
            foreach(var pair in result)
            {
                if(pair.Value<3) {detail++;long size=manifest.Levels[pair.Value].TextureSize;bytes+=size*size*8;}
                var parts=pair.Key.Split('_');int x=int.Parse(parts[0]),z=int.Parse(parts[1]);
                foreach(var delta in new[]{Vector2Int.up,Vector2Int.right})
                    if(result.TryGetValue($"{x+delta.x}_{z+delta.y}",out int lod)) Assert.LessOrEqual(System.Math.Abs(pair.Value-lod),1);
            }
            Assert.Greater(detail,0);Assert.LessOrEqual(detail,9);Assert.LessOrEqual(bytes+8*1048576L,32*1048576L*.85);
        }
        [Test] public void OsmTrianglesFollowStitchedGroundInsideTheirFaces()
        {
            var p=CitySurfaceTests.Patch(0,0,200);
            string json=Newtonsoft.Json.JsonConvert.SerializeObject(p.Manifest);
            byte[] heights=new byte[36];for(int i=0;i<9;i++)System.Array.Copy(System.BitConverter.GetBytes(i==4?240f:200f),0,heights,i*4,4);
            p=TerrainSurface.Parse(json,heights,new byte[]{1,1,1,1,1,1,1,1,1});
            var indices=CityTileView.BuildIndices(p,1);
            var city=new CitySurface(new Rect(0,0,1000,1000),1000);city.SetTile("0_0",0,p,indices);
            var data=new OsmMesh(new[]{new Vector2(0,500),new Vector2(0,1000),new Vector2(500,1000)},new[]{0,1,2});
            var mesh=CityTileView.ProjectOsm(data,p,indices,.14f);
            try
            {
                Assert.Greater(mesh.triangles.Length,3);
                var v=mesh.vertices;var triangles=mesh.triangles;
                for(int i=0;i<triangles.Length;i+=3)
                {
                    Vector3 c=(v[triangles[i]]+v[triangles[i+1]]+v[triangles[i+2]])/3;
                    Assert.IsTrue(city.TryHeight(c.x,c.z,out float ground));Assert.AreEqual(ground+.14f,c.y,.002);
                }
            }
            finally {Object.DestroyImmediate(mesh);}
        }
    }
}
