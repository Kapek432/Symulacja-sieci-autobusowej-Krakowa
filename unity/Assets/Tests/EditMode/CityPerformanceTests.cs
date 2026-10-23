using System;
using BusReplay.Core;
using Newtonsoft.Json;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class CityPerformanceTests
    {
        [Test] public void InitialCameraSampleStaysSettledWithinTheSameFrame()
        {
            var gate=new CityCameraMotion(.2f);
            Assert.IsTrue(gate.Ready(Vector3.zero,Quaternion.identity,60,480,1f));
            Assert.IsTrue(gate.Ready(Vector3.zero,Quaternion.identity,60,480,1f));
        }
        [Test] public void MotionWaitsForSettlingButNotTinyJitter()
        {
            var gate=new CityCameraMotion(.2f);
            Assert.IsTrue(gate.Ready(Vector3.zero,Quaternion.identity,60,480,0));
            Assert.IsFalse(gate.Ready(Vector3.right*10,Quaternion.identity,60,480,.1f));
            Assert.IsFalse(gate.Ready(Vector3.right*10,Quaternion.identity,60,480,.25f));
            Assert.IsTrue(gate.Ready(Vector3.right*10.01f,Quaternion.identity,60,480,.31f));
            Assert.IsFalse(gate.Ready(Vector3.right*10,Quaternion.Euler(0,10,0),60,480,.4f));
            Assert.IsFalse(gate.Ready(Vector3.right*10,Quaternion.Euler(0,10,0),50,480,.7f));
            Assert.IsTrue(gate.Ready(Vector3.right*10,Quaternion.Euler(0,10,0),50,480,.91f));
        }
        [Test] public void UnchangedAppearanceDoesNotResubmitEveryFrame()
        {
            var go=new GameObject("Appearance test");
            try
            {
                var view=go.AddComponent<BusAppearance>();
                for(int i=0;i<100;i++)view.Refresh(Color.green,false,1,"179");
                Assert.AreEqual(1,view.AppearanceUpdates);
                view.Refresh(Color.red,false,1,"179");view.Refresh(Color.red,true,1,"179");
                view.Refresh(Color.red,true,2,"179");view.Refresh(Color.red,true,2,"194");
                Assert.AreEqual(5,view.AppearanceUpdates);
            }
            finally {UnityEngine.Object.DestroyImmediate(go);}
        }
        [Test] public void FarFleetSpreadsVisualWorkButSeekKeepsExactData()
        {
            var rows=new System.Collections.Generic.List<string>();
            for(int v=0;v<3;v++)foreach(int t in new[]{100,110})
                rows.Add(JsonConvert.SerializeObject(new{t,sim_time_s=t,vehicle_id="v"+v,trip_id="a",route_id="179",x=t-100,z=0,bearing=90,delay_s=0,layover=false}));
            var root=new GameObject("Fleet test");var cameraGo=new GameObject("Fleet camera");
            var oldCamera=Camera.main;
            if(oldCamera!=null)oldCamera.tag="Untagged";
            try
            {
                var camera=cameraGo.AddComponent<Camera>();camera.farClipPlane=60000;cameraGo.tag="MainCamera";
                camera.transform.position=new Vector3(0,20000,0);camera.transform.rotation=Quaternion.Euler(90,0,0);
                var fleet=root.AddComponent<BusFleet>();fleet.Init(PositionsLoader.Parse(rows),null);
                fleet.Tick(100,true);fleet.Tick(101);
                int moved=0;foreach(var view in fleet.Views.Values)
                {Assert.AreEqual(1,view.Current.Pos.x,.001);if(view.transform.position.x>.5)moved++;}
                Assert.Less(moved,3);Assert.Greater(moved,0);
                fleet.Tick(102,true);
                foreach(var view in fleet.Views.Values)Assert.AreEqual(2,view.transform.position.x,.001);
                fleet.Views["v2"].SetHighlighted(true);fleet.Tick(102.5);
                Assert.AreEqual(2.5,fleet.Views["v2"].transform.position.x,.001);
                camera.transform.position=new Vector3(10000,20000,0);camera.transform.rotation=Quaternion.Euler(90,0,0);
                camera.fieldOfView=1;fleet.Tick(103,true);
                foreach(var view in fleet.Views.Values){Assert.IsTrue(view.Current.Visible);Assert.IsFalse(view.gameObject.activeSelf);}
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);UnityEngine.Object.DestroyImmediate(cameraGo);
                if(oldCamera!=null)oldCamera.tag="MainCamera";
            }
        }
        [Test] public void EdgeLookupChecksLocalTrianglesAndPreservesHeight()
        {
            const int n=65;
            string json=JsonConvert.SerializeObject(new {schema_version=1,origin=new{lat=50.0617,lon=19.9373},
                vertical_datum="PL-EVRF2007-NH",height_origin_m=200,x_min=0,z_min=0,x_max=1000,z_max=1000,
                grid_size=n,heights_file="h",valid_file="m",texture_file="t"});
            var bytes=new byte[n*n*4];var mask=new byte[n*n];
            for(int i=0;i<n*n;i++){Array.Copy(BitConverter.GetBytes(200f+i/n*.25f+i%n*.5f),0,bytes,i*4,4);mask[i]=1;}
            var patch=TerrainSurface.Parse(json,bytes,mask);var indices=CityTileView.BuildIndices(patch,15);
            var city=new CitySurface(new Rect(0,0,1000,1000),1000);city.SetTile("0_0",0,patch,indices);
            foreach(var point in new[]{new Vector2(0,970),new Vector2(990,10),new Vector2(10,990),new Vector2(1000,1000)})
            {
                bool found=false;float expected=0;
                for(int i=0;i<indices.Length;i+=3)
                {
                    var a=patch.Vertex(indices[i]/n,indices[i]%n);var b=patch.Vertex(indices[i+1]/n,indices[i+1]%n);var c=patch.Vertex(indices[i+2]/n,indices[i+2]%n);
                    if(CitySurface.TriangleHeight(point.x,point.y,a,b,c,out expected)){found=true;break;}
                }
                Assert.AreEqual(found,city.TryHeight(point.x,point.y,out float actual));
                Assert.AreEqual(expected,actual,.001);Assert.LessOrEqual(city.LastTriangleTests,32);
            }
        }
    }
}
