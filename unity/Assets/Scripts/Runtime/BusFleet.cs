using System.Collections.Generic;
using BusReplay.Core;
using UnityEngine;

namespace BusReplay
{
    /// <summary>Tworzy widoki wszystkich pojazdow i odswieza je co klatke.</summary>
    public class BusFleet : MonoBehaviour
    {
        public const float ScaleRefHeight = 1500f;

        /// <summary>Jawny wariant wizualny pojazdu, bez wnioskowania typu z identyfikatora.</summary>
        [System.Serializable]
        public sealed class ModelAssignment
        {
            public string vehicleId;
            public GameObject prefab;
        }

        readonly Dictionary<string, BusView> views = new Dictionary<string, BusView>();
        readonly List<(VehicleTrack track, BusView view)> items = new List<(VehicleTrack, BusView)>();

        public IReadOnlyDictionary<string, BusView> Views => views;
        public int VisibleCount { get; private set; }
        public int RenderedCount {get;private set;}
        int cursor;bool initialized;
        IReplaySurface currentSurface;
        readonly HashSet<BusView> heightDirty=new HashSet<BusView>();
        Material sourceMaterial,sourceOutlineMaterial;

        public void Init(PositionsData data, Material bus, IReplaySurface surface = null, BridgeProfiles bridges = null,
                         PositionsMeta metadata=null,bool showSource=false,GameObject modelPrefab=null,
                         ModelAssignment[] modelAssignments=null, string destinationDisplay=null)
        {
            var prefab = modelPrefab != null ? modelPrefab : Resources.Load<GameObject>("CityModels/KrakowArticulatedBus");
            if (prefab == null) throw new System.InvalidOperationException("Brak prefabu KrakowArticulatedBus");
            ValidateModel(prefab,nameof(modelPrefab));
            var models=new Dictionary<string,GameObject>(System.StringComparer.Ordinal);
            // Validate even absent vehicles: the same settings serve other sources and scenarios.
            foreach(var assignment in modelAssignments??System.Array.Empty<ModelAssignment>())
            {
                if(assignment==null||string.IsNullOrWhiteSpace(assignment.vehicleId))
                    throw new System.ArgumentException("Przypisanie modelu wymaga identyfikatora pojazdu",nameof(modelAssignments));
                ValidateModel(assignment.prefab,nameof(modelAssignments));
                if(models.ContainsKey(assignment.vehicleId))
                    throw new System.ArgumentException("Powtorzone przypisanie modelu: "+assignment.vehicleId,nameof(modelAssignments));
                models.Add(assignment.vehicleId,assignment.prefab);
            }
            currentSurface=surface;if(surface!=null)surface.Changed+=SurfaceChanged;
            if(showSource)
            {
                var shader=Resources.Load<Shader>("SourceMarker");
                sourceMaterial=new Material(shader){color=Color.white,renderQueue=4001};
                sourceOutlineMaterial=new Material(shader){color=Color.black,renderQueue=4000};
            }
            foreach (var kv in data.Tracks)
            {
                var selectedModel=models.TryGetValue(kv.Key,out var assigned)?assigned:prefab;
                var go = Instantiate(selectedModel, transform, false);
                go.name = "Bus " + kv.Key;
                var view = go.GetComponent<BusView>();
                view.VehicleId = kv.Key;
                view.DestinationDisplay = destinationDisplay;
                view.ModelDescription=go.GetComponent<BusAppearance>().physicalLength.ToString("0",System.Globalization.CultureInfo.InvariantCulture)+" m (wariant umowny)";
                view.Source=metadata?.Source;view.RunId=metadata?.RunId;view.ServiceDate=metadata?.ServiceDate;view.Seed=metadata?.Seed;
                if(showSource)go.AddComponent<SourceMarker>().Init(metadata.Source,sourceMaterial,sourceOutlineMaterial);
                view.Surface = surface;
                view.Bridges = bridges;
                go.SetActive(false);
                views[kv.Key] = view;
                items.Add((kv.Value, view));
            }
        }

        static void ValidateModel(GameObject prefab,string parameter)
        {
            if(prefab==null||prefab.GetComponent<BusView>()==null||prefab.GetComponent<BusAppearance>()==null)
                throw new System.ArgumentException("Prefab autobusu wymaga BusView i BusAppearance",parameter);
        }

        void SurfaceChanged(Rect rect)
        {
            foreach(var pair in items)if(rect.Contains(pair.view.Current.Pos))heightDirty.Add(pair.view);
        }
        void OnDestroy()
        {
            if(currentSurface!=null)currentSurface.Changed-=SurfaceChanged;
            if(sourceMaterial!=null){if(Application.isPlaying)Destroy(sourceMaterial);else DestroyImmediate(sourceMaterial);}
            if(sourceOutlineMaterial!=null){if(Application.isPlaying)Destroy(sourceOutlineMaterial);else DestroyImmediate(sourceOutlineMaterial);}
        }
        public void Tick(double T,bool force=false)
        {
            int n=0,rendered=0;
            var cam=Camera.main;
            float zs=cam!=null?Mathf.Max(1,cam.transform.position.y/ScaleRefHeight):1;
            bool full=force||!initialized||cam==null||cam.transform.position.y<ScaleRefHeight;
            var planes=cam!=null?GeometryUtility.CalculateFrustumPlanes(cam):null;
            int count=items.Count;
            int budget=Mathf.Max(1,Mathf.CeilToInt(count*Mathf.Min(Time.unscaledDeltaTime,.02f)/.1f));
            for(int i=0;i<count;i++)
            {
                var (track,view)=items[i];
                bool update=full||view.IsHighlighted||heightDirty.Remove(view)||((i-cursor+count)%count)<budget;
                if(update)view.SetZoomScale(zs);view.Apply(track.Sample(T),planes,update);
                if(view.Current.Visible)n++;if(view.gameObject.activeInHierarchy)rendered++;
            }
            initialized=true;if(count>0)cursor=(cursor+budget)%count;
            VisibleCount=n;RenderedCount=rendered;
        }
    }
}
