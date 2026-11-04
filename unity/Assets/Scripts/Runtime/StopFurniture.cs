using System;
using System.Collections.Generic;
using System.Linq;
using BusReplay.Core;
using TMPro;
using UnityEngine;

namespace BusReplay
{
    [Serializable] public class StopModelSetting
    {
        public string stop_id;
        public string variant = "pole";
        public float yaw_deg, offset_x, offset_z;
        public string source_stop_code;
        public long source_object_id;
        public StopEquipmentSetting equipment;
    }
    [Serializable] public class StopEquipmentSetting
    {
        public int shelters=-1, benches_outside=-1, bins=-1, timetable_cases=-1;
        public string platform_surface, tactile_paving, platform_kerb, notes;
        public long source_edit_date_ms=-1;
    }
    [Serializable] public class StopInventorySource
    {
        public string provider, source_url, retrieved_at_utc, response_sha256;
    }
    [Serializable] public class StopModelSettings
    {
        public int schema_version=1;
        public StopModelSetting[] stops = Array.Empty<StopModelSetting>();
        public StopInventorySource inventory;
        public string placement_note;
    }
    /// <summary>Wyposażenie z inwentaryzacji lub wariantu legacy; geometria i rozmieszczenie umowne.</summary>
    public class StopFurniture : MonoBehaviour
    {
        public readonly HashSet<string> PlacedStopIds = new HashSet<string>();
        public readonly List<GameObject> Models = new List<GameObject>();
        IReplaySurface currentSurface;
        public void Init(NetworkData net, IReplaySurface surface, StopModelSettings settings)
        {
            Validate(settings);
            var prefabs=new Dictionary<string,GameObject>();
            void Require(string name)
            {
                if(prefabs.ContainsKey(name))return;
                var prefab=Resources.Load<GameObject>("CityModels/"+name);
                if(prefab==null)throw new InvalidOperationException("Brak prefabu wyposażenia: "+name);
                prefabs.Add(name,prefab);
            }
            // Check the whole configuration and assets before replacing working models.
            foreach(var item in settings.stops)
            {
                if(item.equipment==null){Require(item.variant=="shelter"?"StopShelter":"StopPole");continue;}
                Require("StopPole");
                if(item.equipment.shelters>0)Require("StopEquipmentShelter");
                if(item.equipment.benches_outside>0)Require("StopEquipmentBench");
                if(item.equipment.bins>0)Require("StopEquipmentBin");
                if(item.equipment.timetable_cases>0)Require("StopEquipmentTimetable");
            }
            if(currentSurface!=null) currentSurface.Changed-=RefreshHeights;
            currentSurface=surface;
            if(currentSurface!=null) currentSurface.Changed+=RefreshHeights;
            foreach(var model in Models)if(model!=null)
            {
                model.SetActive(false);model.transform.SetParent(null);
                if(Application.isPlaying)Destroy(model);else DestroyImmediate(model);
            }
            Models.Clear();PlacedStopIds.Clear();
            foreach (var item in settings.stops)
            {
                var stop = net.Stops.FirstOrDefault(s => s.StopId == item.stop_id);
                if (stop == null) { Debug.LogWarning("Nieznany stop_id modelu: " + item.stop_id); continue; }
                if(item.equipment==null)
                {
                    Add(stop,item,settings,surface,prefabs[item.variant=="shelter"?"StopShelter":"StopPole"],Vector3.zero,item.variant,false);
                    continue;
                }
                var equipment=item.equipment;
                Add(stop,item,settings,surface,prefabs["StopPole"],new Vector3(1.8f,0,0),"pole",false);
                for(int i=0;i<equipment.shelters;i++)
                    Add(stop,item,settings,surface,prefabs["StopEquipmentShelter"],new Vector3(0,0,ShelterZ(i,equipment.shelters)),"shelter",true);
                for(int i=0;i<equipment.benches_outside;i++)
                    Add(stop,item,settings,surface,prefabs["StopEquipmentBench"],new Vector3(-2.3f,0,i*2),"bench",true);
                for(int i=0;i<equipment.bins;i++)
                    Add(stop,item,settings,surface,prefabs["StopEquipmentBin"],new Vector3(-1.9f,0,(i-(equipment.bins-1)*.5f)*.8f),"bin",true);
                for(int i=0;i<equipment.timetable_cases;i++)
                {
                    int shelter=equipment.shelters>0?i%equipment.shelters:0;
                    int columns=Math.Max(1,equipment.shelters);
                    int count=(equipment.timetable_cases+columns-1-shelter)/columns;
                    float z=ShelterZ(shelter,Math.Max(1,equipment.shelters))+(i/columns-(count-1)*.5f)*.8f;
                    Add(stop,item,settings,surface,prefabs["StopEquipmentTimetable"],new Vector3(-.9f,0,z),"timetable_case",true);
                }
            }
        }

        // Templates are 5.8 m long; 6.5 m spacing leaves a gap and is not a surveyed distance.
        static float ShelterZ(int index,int count)=>(index-(count-1)*.5f)*6.5f;

        static void Validate(StopModelSettings settings)
        {
            if(settings?.stops==null)throw new ArgumentException("Brak konfiguracji przystanków");
            var seen=new HashSet<string>();
            foreach(var item in settings.stops)
            {
                if(item==null||string.IsNullOrWhiteSpace(item.stop_id)||!seen.Add(item.stop_id))
                    throw new ArgumentException("Niepoprawny lub powtórzony stop_id wyposażenia");
                if(float.IsNaN(item.yaw_deg)||float.IsInfinity(item.yaw_deg)||float.IsNaN(item.offset_x)||float.IsInfinity(item.offset_x)||float.IsNaN(item.offset_z)||float.IsInfinity(item.offset_z))
                    throw new ArgumentException("Niepoprawne rozmieszczenie wyposażenia: "+item.stop_id);
                if(item.variant!="pole"&&item.variant!="shelter")throw new ArgumentException("Nieznany wariant przystanku: "+item.variant);
                if(item.equipment==null)continue;
                var e=item.equipment;
                if(e.shelters<0||e.benches_outside< -1||e.bins< -1||e.timetable_cases< -1)
                    throw new ArgumentException("Niepoprawna liczba wyposażenia: "+item.stop_id);
                if(string.IsNullOrWhiteSpace(item.source_stop_code)||string.IsNullOrWhiteSpace(settings.inventory?.source_url)||string.IsNullOrWhiteSpace(settings.inventory?.retrieved_at_utc))
                    throw new ArgumentException("Brak pochodzenia inwentaryzacji: "+item.stop_id);
            }
        }

        void Add(NetworkStop stop,StopModelSetting item,StopModelSettings settings,IReplaySurface surface,GameObject prefab,Vector3 offset,string kind,bool counted)
        {
            var rotation=Quaternion.Euler(0,item.yaw_deg,0);
            var position=new Vector3(stop.Pos.x+item.offset_x,0,stop.Pos.y+item.offset_z)+rotation*offset;
            if(surface!=null&&!surface.Contains(position.x,position.z))return;
            if(!TerrainSurface.TryGround(surface,position.x,position.z,out float y))return;
            position.y=y;
            var model=Instantiate(prefab,position,rotation,transform);
            model.name="Przystanek "+stop.StopId+" - "+stop.Name+" - "+kind+(item.equipment==null?" (wariant umowny)":" (ZTP; rozmieszczenie umowne)");
            foreach(var text in model.GetComponentsInChildren<TMP_Text>(true))
                if(text.name=="StopName"){text.richText=false;text.text=stop.Name;}
            if(item.equipment!=null)
            {
                var info=model.AddComponent<StopEquipmentPart>();
                info.stop_id=stop.StopId;info.source_stop_code=item.source_stop_code;info.kind=kind;info.count_from_inventory=counted;
                info.source_url=settings.inventory.source_url;info.retrieved_at_utc=settings.inventory.retrieved_at_utc;
                info.response_sha256=settings.inventory.response_sha256;info.placement_note=settings.placement_note;info.equipment=item.equipment;
                var tactile=model.transform.Find("TactileStrip");
                if(tactile!=null)tactile.gameObject.SetActive(item.equipment.tactile_paving=="tak");
            }
            Models.Add(model);PlacedStopIds.Add(stop.StopId);
        }
        void RefreshHeights(Rect changed)
        {
            foreach(var model in Models)
            {
                var p=model.transform.position;
                if(!changed.Contains(new Vector2(p.x,p.z))) continue;
                bool valid=TerrainSurface.TryGround(currentSurface,p.x,p.z,out float y);
                model.SetActive(valid);if(valid) model.transform.position=new Vector3(p.x,y,p.z);
            }
        }
        void OnDestroy() {if(currentSurface!=null) currentSurface.Changed-=RefreshHeights;}
        public void InitDefault(NetworkData net, IReplaySurface surface)
        {
            var json=Resources.Load<TextAsset>("CityModels/stop_models");
            if(json==null) throw new InvalidOperationException("Brak konfiguracji stop_models");
            Init(net,surface,JsonUtility.FromJson<StopModelSettings>(json.text));
        }
    }
}
