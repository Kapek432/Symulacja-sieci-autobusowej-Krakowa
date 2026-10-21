using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class CityNetworkViewTests
    {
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
