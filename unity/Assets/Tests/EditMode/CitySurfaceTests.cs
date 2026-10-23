using System;
using System.IO;
using BusReplay.Core;
using Newtonsoft.Json;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class CitySurfaceTests
    {
        public static TerrainSurface Patch(int ix,int iz,float height=220,byte[] mask=null)
        {
            string json=JsonConvert.SerializeObject(new {schema_version=1,origin=new{lat=50.0617,lon=19.9373},
                vertical_datum="PL-EVRF2007-NH",height_origin_m=200,x_min=ix*1000,z_min=iz*1000,
                x_max=(ix+1)*1000,z_max=(iz+1)*1000,grid_size=3,
                heights_file="h",valid_file="m",texture_file="t"});
            byte[] values=new byte[36]; for(int i=0;i<9;i++) Array.Copy(BitConverter.GetBytes(height),0,values,i*4,4);
            return TerrainSurface.Parse(json,values,mask??new byte[]{1,1,1,1,1,1,1,1,1});
        }
        [Test] public void WarmHeightAndSpacingQueriesDoNotAllocateIncludingNegativeTileAndNoDataCorner()
        {
            var city=new CitySurface(new Rect(-1000,-1000,2000,2000),1000);
            city.SetTile("-1_-1",3,Patch(-1,-1,220),null);
            city.SetTile("0_0",3,Patch(0,0,260,new byte[9]),null);
            for(int i=0;i<10;i++) {city.TryHeight(-500,-500,out _);city.TryHeight(0,0,out _);city.SpacingAt(-500,-500);}
            GC.Collect();
            long before=UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong();
            bool valid=true;float last=0,spacing=0;
            for(int i=0;i<1000;i++)
            {valid&=city.TryHeight(-500,-500,out last)&&city.TryHeight(0,0,out last);spacing=city.SpacingAt(-500,-500);}
            long allocated=UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong()-before;
            Assert.IsTrue(valid);Assert.AreEqual(20,last);Assert.AreEqual(500,spacing);
            Assert.IsFalse(city.TryHeight(500,500,out _));
            Assert.AreEqual(0,allocated,"Height lookup must not allocate textual tile identifiers");
        }

        [Test] public void FourTileCornerUsesValidNeighbour()
        {
            var city=new CitySurface(new Rect(0,0,2000,2000),1000);
            for(int z=0;z<2;z++) for(int x=0;x<2;x++)
            {
                var p=Patch(x,z,220,x==1&&z==1?new byte[9]:null);
                city.SetTile($"{x}_{z}",0,p,null);
            }
            Assert.IsTrue(city.TryHeight(1000,1000,out float y));
            Assert.AreEqual(20,y);
            Assert.IsFalse(city.TryHeight(1500,1500,out _));
        }
        [Test] public void LodChangeEmitsAffectedBoundsAndChangesHeightDuringPause()
        {
            var city=new CitySurface(new Rect(0,0,1000,1000),1000);
            int count=0; Rect changed=default; city.Changed+=r=>{count++;changed=r;};
            city.SetTile("0_0",3,Patch(0,0,220),null);
            city.SetTile("0_0",0,Patch(0,0,240),null);
            Assert.IsTrue(city.TryHeight(500,500,out float y)); Assert.AreEqual(40,y);
            Assert.AreEqual(2,count); Assert.AreEqual(new Rect(0,0,1000,1000),changed);
        }
        [Test] public void MissingPatchDoesNotInventZeroHeight()
        {
            var city=new CitySurface(new Rect(0,0,2000,1000),1000);
            city.SetTile("0_0",3,Patch(0,0),null);
            Assert.IsFalse(city.TryHeight(1500,500,out _));
            Assert.IsTrue(city.TryHeight(500,500,out float y)); Assert.AreEqual(20,y);
            Assert.IsFalse(city.TryHeight(float.NaN,0,out _));
        }
        [Test] public void CityDoesNotInventFlatGroundOutsideItsCoverage()
        {
            var city=new CitySurface(new Rect(0,0,1000,1000),1000);
            city.SetTile("0_0",3,Patch(0,0),null);
            Assert.IsFalse(TerrainSurface.TryGround(city,1500,500,out _));
            Assert.IsTrue(TerrainSurface.TryGround(Patch(0,0),1500,500,out float flat));
            Assert.AreEqual(0,flat);
        }
    }
}
