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
    }
    [Serializable] public class StopModelSettings
    {
        public StopModelSetting[] stops = Array.Empty<StopModelSetting>();
    }
    /// <summary>Explicit illustrative equipment; GTFS provides identity and position, not shelter presence.</summary>
    public class StopFurniture : MonoBehaviour
    {
        public readonly HashSet<string> PlacedStopIds = new HashSet<string>();
        public readonly List<GameObject> Models = new List<GameObject>();
        IReplaySurface currentSurface;
        public void Init(NetworkData net, IReplaySurface surface, StopModelSettings settings)
        {
            if(currentSurface!=null) currentSurface.Changed-=RefreshHeights;
            currentSurface=surface;
            if(currentSurface!=null) currentSurface.Changed+=RefreshHeights;
            foreach (var item in settings.stops)
            {
                var stop = net.Stops.FirstOrDefault(s => s.StopId == item.stop_id);
                if (stop == null) { Debug.LogWarning("Nieznany stop_id modelu: " + item.stop_id); continue; }
                if (item.variant != "pole" && item.variant != "shelter")
                    throw new ArgumentException("Nieznany wariant przystanku: " + item.variant);
                float x=stop.Pos.x+item.offset_x, z=stop.Pos.y+item.offset_z;
                if (surface != null && !surface.Contains(x,z)) continue;
                if (!TerrainSurface.TryGround(surface,x,z,out float y)) continue;
                var prefab=Resources.Load<GameObject>("CityModels/"+(item.variant=="shelter"?"StopShelter":"StopPole"));
                if (prefab==null) throw new InvalidOperationException("Brak prefabu przystanku");
                var model=Instantiate(prefab,new Vector3(x,y,z),Quaternion.Euler(0,item.yaw_deg,0),transform);
                model.name="Przystanek "+stop.StopId+" — "+stop.Name+" (wariant umowny)";
                foreach(var text in model.GetComponentsInChildren<TMP_Text>(true))
                    if(text.name=="StopName") { text.richText=false; text.text=stop.Name; }
                Models.Add(model);
                PlacedStopIds.Add(stop.StopId);
            }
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
