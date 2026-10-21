using System;
using BusReplay.Core;
using Newtonsoft.Json.Linq;
using NUnit.Framework;

namespace BusReplay.Tests
{
    public class CityManifestTests
    {
        public static JObject Fixture()
        {
            var files=new JObject();
            foreach(var name in new[]{"0_0/h.f32","0_0/h.mask","0_0/t.png","0_0/osm.json"})
                files[name]=new JObject { ["sha256"]=new string('a',64),["bytes"]=4 };
            var levels=new JArray();
            for(int i=0;i<4;i++) levels.Add(new JObject { ["heights"]="0_0/h.f32",["mask"]="0_0/h.mask",
                ["texture"]="0_0/t.png",["osm"]="0_0/osm.json",["files"]=files.DeepClone() });
            return new JObject {
                ["schema_version"]=1,["origin"]=new JObject{["lat"]=50.0617,["lon"]=19.9373},
                ["vertical_datum"]="PL-EVRF2007-NH",["height_origin_m"]=200,["tile_size_m"]=1000,
                ["local_rect"]=new JArray(0,0,1000,1000),
                ["levels"]=new JArray(new JObject{["grid_size"]=257,["texture_size"]=1024},
                    new JObject{["grid_size"]=129,["texture_size"]=512},new JObject{["grid_size"]=65,["texture_size"]=256},
                    new JObject{["grid_size"]=33,["texture_size"]=128}),
                ["tiles"]=new JArray(new JObject{["id"]="0_0",["ix"]=0,["iz"]=0,
                    ["rect"]=new JArray(0,0,1000,1000),["levels"]=levels}) };
        }

        [Test] public void Valid_city_has_four_nested_levels()
        {
            var m=CityManifest.Parse(Fixture().ToString());
            Assert.AreEqual(4,m.Levels.Length);
            Assert.AreEqual("0_0",m.Tiles[0].Id);
        }
        [TestCase("../x")] [TestCase("/x")] [TestCase("C:/x")] [TestCase("a\\x")]
        public void Unsafe_file_paths_are_rejected(string path)
        {
            var m=Fixture(); m["tiles"][0]["levels"][0]["texture"]=path;
            Assert.Throws<ReplayDataException>(()=>CityManifest.Parse(m.ToString()));
        }
        [Test] public void Duplicate_tiles_and_bad_hashes_are_rejected()
        {
            var m=Fixture(); ((JArray)m["tiles"]).Add(m["tiles"][0].DeepClone());
            Assert.Throws<ReplayDataException>(()=>CityManifest.Parse(m.ToString()));
            m=Fixture(); m["tiles"][0]["levels"][0]["files"]["0_0/t.png"]["sha256"]="";
            Assert.Throws<ReplayDataException>(()=>CityManifest.Parse(m.ToString()));
        }
    }
}
