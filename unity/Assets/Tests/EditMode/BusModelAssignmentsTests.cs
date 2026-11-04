using System;
using BusReplay.Core;
using NUnit.Framework;
using UnityEngine;
using Object = UnityEngine.Object;

namespace BusReplay.Tests
{
    public class BusModelAssignmentsTests
    {
        public static BusFleet.ModelAssignment[] Assignments(params (string id, GameObject prefab)[] entries)
        {
            var result=new BusFleet.ModelAssignment[entries.Length];
            for(int i=0;i<entries.Length;i++)
                result[i]=new BusFleet.ModelAssignment{vehicleId=entries[i].id,prefab=entries[i].prefab};
            return result;
        }

        static PositionsData Data()
        {
            var data=new PositionsData();
            foreach(string id in new[]{"120","1200","other"})
                data.Tracks[id]=new VehicleTrack(id,new[]{100d,110d},new[]{0f,10f},new float[2],new float[2],
                    new float[2],new bool[2],new[]{"124","144"},new[]{"a","b"});
            return data;
        }

        static void Init(BusFleet fleet,GameObject fallback,BusFleet.ModelAssignment[] assignments)
        {
            fleet.Init(Data(),null,modelPrefab:fallback,modelAssignments:assignments);
        }

        [Test] public void Selected_panel_identifies_the_model_as_illustrative()
        {
            var root=new GameObject("Model panel test");
            try
            {
                var app=root.AddComponent<ReplayApp>();app.enabled=false;
                var fleet=root.AddComponent<BusFleet>();fleet.Init(Data(),null);fleet.Tick(105,true);
                var panelRoot=new GameObject("Selection");panelRoot.transform.SetParent(root.transform);
                var selection=panelRoot.AddComponent<SelectionPanel>();selection.Init(app);selection.Select(fleet.Views["120"]);
                StringAssert.Contains("Model: 18 m (wariant umowny)",selection.GetComponentInChildren<TMPro.TMP_Text>(true).text);
            }
            finally{Object.DestroyImmediate(root);}
        }

        [TestCase(false)][TestCase(true)]
        public void Exact_assignment_overrides_fallback_without_affecting_other_vehicles(bool standardFallback)
        {
            var root=new GameObject("Mixed fleet test");
            try
            {
                var standard=Resources.Load<GameObject>("CityModels/KrakowStandardBus");
                var articulated=Resources.Load<GameObject>("CityModels/KrakowArticulatedBus");
                var overrideModel=standardFallback?articulated:standard;
                var fallback=standardFallback?standard:null;
                var fleet=root.AddComponent<BusFleet>();
                Init(fleet,fallback,Assignments(("120",overrideModel),("absent",standard)));
                Assert.AreEqual(standardFallback?18:12,fleet.Views["120"].GetComponent<BusAppearance>().physicalLength);
                Assert.AreEqual(standardFallback?12:18,fleet.Views["1200"].GetComponent<BusAppearance>().physicalLength);
                Assert.AreEqual(standardFallback?12:18,fleet.Views["other"].GetComponent<BusAppearance>().physicalLength);
                fleet.Tick(105,true);
                Assert.That(fleet.Views["120"].Current.Pos.x,Is.EqualTo(5).Within(.001f));
                Assert.AreEqual(3,fleet.Views.Count);
            }
            finally{Object.DestroyImmediate(root);}
        }

        [TestCase("duplicate")][TestCase("empty-id")][TestCase("null-prefab")]
        [TestCase("invalid-prefab")][TestCase("null-entry")]
        public void Invalid_assignment_is_rejected_before_creating_any_vehicle(string fault)
        {
            var root=new GameObject("Invalid mixed fleet");var invalid=new GameObject("Not a bus");
            try
            {
                var standard=Resources.Load<GameObject>("CityModels/KrakowStandardBus");
                BusFleet.ModelAssignment[] assignments;
                if(fault=="duplicate")assignments=Assignments(("120",standard),("120",standard));
                else if(fault=="empty-id")assignments=Assignments((" ",standard));
                else if(fault=="null-prefab")assignments=Assignments(("absent",null));
                else if(fault=="invalid-prefab")assignments=Assignments(("absent",invalid));
                else {assignments=Assignments(("120",standard));assignments[0]=null;}
                var fleet=root.AddComponent<BusFleet>();
                Assert.Throws<ArgumentException>(()=>Init(fleet,null,assignments));
                Assert.AreEqual(0,root.transform.childCount);
                Assert.AreEqual(0,fleet.Views.Count);
            }
            finally{Object.DestroyImmediate(root);Object.DestroyImmediate(invalid);}
        }
    }
}
