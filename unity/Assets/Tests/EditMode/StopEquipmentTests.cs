using System;
using System.Linq;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;
using Object = UnityEngine.Object;

namespace BusReplay.Tests
{
    public class StopEquipmentTests
    {
        const string Source="https://example.org/ztp/0";
        const string Date="2026-11-04T14:00:00+00:00";
        GameObject root;
        StopFurniture furniture;

        [SetUp] public void Setup(){root=new GameObject("Equipment test");furniture=root.AddComponent<StopFurniture>();}
        [TearDown] public void Cleanup(){Object.DestroyImmediate(root);}
        static NetworkData Network()=>new NetworkData{Stops=new[]{new NetworkStop{StopId="s",Name="Stop",Pos=new Vector2(10,20)}}};
        static StopModelSettings Settings(int shelters=2,int benches=1,int bins=2,int cases=3)
        {
            string json="{\"inventory\":{\"provider\":\"ZTP Kraków\",\"source_url\":\""+Source+"\",\"retrieved_at_utc\":\""+Date+"\",\"response_sha256\":\""+new string('a',64)+"\"},\"placement_note\":\"rozmieszczenie umowne\",\"stops\":[{\"stop_id\":\"s\",\"source_stop_code\":\"826-01\",\"variant\":\"pole\",\"offset_x\":3,\"offset_z\":-2,\"yaw_deg\":90,\"equipment\":{\"shelters\":"+shelters+",\"benches_outside\":"+benches+",\"bins\":"+bins+",\"timetable_cases\":"+cases+",\"tactile_paving\":\"nie\"}}]}";
            return JsonUtility.FromJson<StopModelSettings>(json);
        }
        static string Kind(GameObject model)
        {
            var part=model.GetComponent<StopEquipmentPart>();Assert.NotNull(part,"Missing equipment provenance component");
            return part.kind;
        }

        [Test] public void Inventory_creates_separate_counted_parts_and_keeps_source()
        {
            furniture.Init(Network(),null,Settings());
            Assert.AreEqual(9,furniture.Models.Count,"2 shelters + 1 outside bench + 2 bins + 3 cases + illustrative sign");
            Assert.AreEqual(2,furniture.Models.Count(m=>Kind(m)=="shelter"));
            Assert.AreEqual(1,furniture.Models.Count(m=>Kind(m)=="bench"));
            Assert.AreEqual(2,furniture.Models.Count(m=>Kind(m)=="bin"));
            Assert.AreEqual(3,furniture.Models.Count(m=>Kind(m)=="timetable_case"));
            Assert.AreEqual(1,furniture.PlacedStopIds.Count);
            var shelter=furniture.Models.First(m=>Kind(m)=="shelter");
            var info=shelter.GetComponent<StopEquipmentPart>();
            Assert.AreEqual(Source,info.source_url);
            Assert.AreEqual(Date,info.retrieved_at_utc);
            Assert.IsTrue(info.count_from_inventory);
            StringAssert.Contains("umowne",shelter.name);
            var positions=furniture.Models.Where(m=>Kind(m)=="shelter").Select(m=>m.transform.position).OrderBy(p=>p.x).ToArray();
            Assert.That(positions[1].x-positions[0].x,Is.GreaterThan(5.8f),"Rotated shelter footprints must not overlap");
            Assert.That(positions[0].z,Is.EqualTo(18).Within(.001f));
            Assert.IsTrue(furniture.Models.All(m=>m.transform.localScale==Vector3.one));
        }

        [TestCase(0)][TestCase(-1)] public void Zero_or_unknown_optional_counts_do_not_spawn_objects(int count)
        {
            furniture.Init(Network(),null,Settings(0,count,count,count));
            Assert.AreEqual(1,furniture.Models.Count,"Only an illustrative stop sign remains");
            Assert.AreEqual("pole",Kind(furniture.Models.Single()));
        }

        [Test] public void Reinitializing_replaces_previous_parts_instead_of_duplicating_them()
        {
            furniture.Init(Network(),null,Settings());
            furniture.Init(Network(),null,Settings(1,0,0,0));
            Assert.AreEqual(2,furniture.Models.Count);
            Assert.AreEqual(2,root.transform.childCount);
        }

        [Test] public void Invalid_counts_do_not_destroy_previously_loaded_models()
        {
            furniture.Init(Network(),null,Settings(1,0,0,0));var old=furniture.Models.ToArray();
            Assert.Throws<ArgumentException>(()=>furniture.Init(Network(),null,Settings(-1,0,0,0)));
            CollectionAssert.AreEqual(old,furniture.Models);
            Assert.IsTrue(old.All(m=>m!=null));
        }

        [Test] public void Default_configuration_contains_all_eight_shelters()
        {
            var ids=new[]{"12306","12307","12940","12941","11248","12967"};
            var net=new NetworkData{Stops=ids.Select((id,i)=>new NetworkStop{StopId=id,Name=id,Pos=new Vector2(i*100,0)}).ToArray()};
            furniture.InitDefault(net,null);
            Assert.AreEqual(8,furniture.Models.Count(m=>Kind(m)=="shelter"));
            Assert.AreEqual(10,furniture.Models.Count(m=>Kind(m)=="bin"));
            Assert.AreEqual(18,furniture.Models.Count(m=>Kind(m)=="timetable_case"));
            Assert.AreEqual(6,furniture.PlacedStopIds.Count);
        }

        sealed class ChangingSurface : IReplaySurface
        {
            public Rect Bounds=>new Rect(0,0,100,100);
            public float shift, missingFromX=float.PositiveInfinity;
            public bool Contains(float x,float z)=>Bounds.Contains(new Vector2(x,z));
            public bool TryHeight(float x,float z,out float y){y=x*.1f+z*.2f+shift;return Contains(x,z)&&x<missingFromX;}
            public float SpacingAt(float x,float z)=>1;
            public event Action<Rect> Changed;
            public void Refresh()=>Changed?.Invoke(Bounds);
        }

        [Test] public void Each_rotated_part_samples_its_own_ground_and_recovers_after_missing_terrain()
        {
            var surface=new ChangingSurface();
            furniture.Init(Network(),surface,Settings(2,0,0,0));
            Assert.AreEqual(3,furniture.Models.Count);
            foreach(var model in furniture.Models)
            {
                var p=model.transform.position;
                Assert.That(p.y,Is.EqualTo(p.x*.1f+p.z*.2f).Within(.001f));
            }
            surface.shift=10;surface.missingFromX=16;surface.Refresh();
            Assert.AreEqual(1,furniture.Models.Count(m=>!m.activeSelf));
            surface.missingFromX=float.PositiveInfinity;surface.Refresh();
            Assert.IsTrue(furniture.Models.All(m=>m.activeSelf));
            foreach(var model in furniture.Models)
            {
                var p=model.transform.position;
                Assert.That(p.y,Is.EqualTo(p.x*.1f+p.z*.2f+10).Within(.001f));
            }
        }

        [TestCase("tak",true)][TestCase("nie",false)][TestCase(null,false)]
        public void Tactile_strip_is_rendered_only_when_inventory_confirms_it(string value,bool expected)
        {
            var settings=Settings(1,0,0,0);settings.stops[0].equipment.tactile_paving=value;
            furniture.Init(Network(),null,settings);
            var shelter=furniture.Models.Single(m=>Kind(m)=="shelter");
            Assert.AreEqual(expected,shelter.transform.Find("TactileStrip").gameObject.activeSelf);
            Assert.AreEqual(value,shelter.GetComponent<StopEquipmentPart>().equipment.tactile_paving);
        }

        [Test] public void Invalid_placement_does_not_remove_working_models()
        {
            furniture.Init(Network(),null,Settings(1,0,0,0));var old=furniture.Models.ToArray();
            var invalid=Settings();invalid.stops[0].yaw_deg=float.NaN;
            Assert.Throws<ArgumentException>(()=>furniture.Init(Network(),null,invalid));
            CollectionAssert.AreEqual(old,furniture.Models);
        }
    }
}
