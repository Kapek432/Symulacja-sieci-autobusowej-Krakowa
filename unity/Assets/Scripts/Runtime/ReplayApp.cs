using System;
using System.Diagnostics;
using System.IO;
using System.Collections.Generic;
using BusReplay.Core;
using UnityEngine;
using Debug = UnityEngine.Debug;

namespace BusReplay
{
    /// <summary>Wczytuje dane, buduje scene i odtwarza pozycje autobusow.</summary>
    public class ReplayApp : MonoBehaviour
    {
        public string networkFile = "network.json";
        public string positionsFile = "obs_peak30.jsonl";
        public string comparisonFile = "";
        [Serializable] public sealed class ScenarioChoice { public string name; public string file; [TextArea] public string description; }
        public ScenarioChoice[] scenarios = Array.Empty<ScenarioChoice>();
        public string scenarioHeading;
        public string ActiveScenario => GetLayer("sim")?.Metadata.ScenarioName ?? "";
        public int ScenarioIndex => Array.FindIndex(scenarios, s=>s.file==(Comparing?comparisonFile:positionsFile));
        public string ScenarioError {get;private set;}

        [TextArea] public string sceneNotice;
        public string reserveDemoFile;
        public bool presentationMode;
        string DestinationDisplay => presentationMode ? "LINIA PRÓBNA" : null;
        public bool focusNetworkOnStart;
        public bool useGenericStopPoles;
        public Material reviewRoute;
        public float speed = 10f;
        public float busDisplayScale = 1f;
        [Tooltip("Opcjonalny model umowny dla obu zrodel. Brak = autobus przegubowy. Ustaw przed Play.")]
        public GameObject busPrefab;
        [Tooltip("Jawne przypisania vehicle_id do modeli umownych. Pozostale pojazdy uzywaja Bus Prefab. Ustaw przed Play.")]
        public BusFleet.ModelAssignment[] busModels = Array.Empty<BusFleet.ModelAssignment>();
        public bool loadTerrain;
        public bool loadCity;
        public string cityFile = "city_krakow/city.json";
        public string terrainFile = "terrain_179/terrain.json";
        public bool loadOsm;
        public string osmFile = "osm_179/osm.json";
        public bool loadBuildings;
        public string buildingsFile = "buildings_179/buildings.json";
        public Material ground, route, stop, bus;

        public NetworkData Network { get; private set; }
        public PositionsData Positions { get; private set; }
        public PositionsMeta ReplayMetadata {get;private set;}
        public sealed class ReplayLayer
        {
            public PositionsData Positions;
            public PositionsMeta Metadata;
            public BusFleet Fleet;
            public bool Shown=true;
            public string Source=>Metadata.Source;
        }
        readonly List<ReplayLayer> layers=new List<ReplayLayer>();
        public IReadOnlyList<ReplayLayer> Layers=>layers;
        public bool Comparing=>!string.IsNullOrEmpty(comparisonFile);
        public bool ShowSourceMarkers=>Comparing||ReplayMetadata?.Source=="sim";
        public BusFleet ComparisonFleet=>layers.Count>1?layers[1].Fleet:null;
        public PlaybackClock Clock { get; private set; }
        public BusFleet Fleet { get; private set; }
        public IReplaySurface Surface { get; private set; }
        public TerrainView Terrain { get; private set; }
        public CityView City {get;private set;}
        public BridgeProfiles Bridges => City?.Bridges ?? initialBridges;
        BridgeProfiles initialBridges;
        public bool HasOsm => City!=null || Osm!=null;
        public bool OsmVisible => City!=null ? City.MapStyle : Osm!=null && Osm.Visible;
        /// <summary>null, gdy warstw OSM nie wczytano (brak paczki nie zatrzymuje replayu).</summary>
        public OsmView Osm { get; private set; }
        /// <summary>null, gdy budynkow LoD1 nie wczytano (brak paczki nie zatrzymuje replayu).</summary>
        public BuildingsView Buildings { get; private set; }
        public bool HasBuildings => Buildings != null;
        public bool BuildingsVisible => Buildings != null && Buildings.Visible;
        public event Action Loaded;
        Material routeMaterial;
        public event Action TimeChanged;

        /// <summary>Podłącza przygotowane podłoże przed startem, zachowując wspólny replay i UI.</summary>
        public void SetInitialSurface(IReplaySurface surface, BridgeProfiles bridges = null)
        {
            if (surface == null) throw new ArgumentNullException(nameof(surface));
            if (Clock != null || layers.Count != 0 || loadCity || loadTerrain)
                throw new InvalidOperationException("Podłoże zewnętrzne wymaga niezainicjalizowanego replayu bez importu miasta/terenu");
            Surface = surface;
            initialBridges = bridges;
        }

        void Start()
        {
            try
            {
                var sw = Stopwatch.StartNew();
                string dir = Path.Combine(Application.streamingAssetsPath, "data");
                string netPath = Path.Combine(dir, networkFile);
                RequireFile(netPath, networkFile, NetworkCmd);
                Network = NetworkLoader.Parse(File.ReadAllText(netPath));
                if(Comparing)
                {
                    var primary=TryComparisonLayer(dir,positionsFile,"obs");
                    var secondary=TryComparisonLayer(dir,comparisonFile,"sim");
                    if(primary!=null&&secondary!=null)
                    {
                        try {ReplayLayerData.CheckPair(ReplayLayerData.Create(primary.Positions,primary.Metadata,Network,"obs"),
                            ReplayLayerData.Create(secondary.Positions,secondary.Metadata,Network,"sim"));}
                        catch(Exception ex){Debug.LogWarning("DES pominiete: "+ex.Message);secondary=null;}
                    }
                    if(primary!=null)layers.Add(primary);
                    if(secondary!=null)layers.Add(secondary);
                    if(layers.Count==0)throw new ReplayDataException("Brak poprawnych danych GPS i DES do porownania");
                }
                else layers.Add(ReadLayer(dir,positionsFile));
                Positions=layers[0].Positions;ReplayMetadata=layers[0].Metadata;

                if (Surface != null)
                {
                    var rig = Camera.main != null ? Camera.main.GetComponent<CameraRig>() : null;
                    if (rig != null) rig.Surface = Surface;
                }
                else if(loadCity)
                {
                    CityManifest.Parse(File.ReadAllText(Path.Combine(dir,cityFile))).CheckNetworkOrigin(Network);
                    routeMaterial=new Material(route){name="Route (mapa Krakowa)",color=CityRouteColor(true)};
                    City=CityView.Load(Path.Combine(dir,cityFile),ground,route);
                    Surface=City.Surface;
                    if(loadBuildings)LoadBuildings(Path.Combine(dir,buildingsFile));
                    var rig=Camera.main!=null?Camera.main.GetComponent<CameraRig>():null;
                    if(rig!=null)
                    {
                        rig.Surface=Surface;rig.focus=Surface.Bounds.center;
                        rig.height=Mathf.Clamp(Mathf.Max(Surface.Bounds.width,Surface.Bounds.height)*.8f,650,CameraRig.MaxHeight);
                    }
                }
                else if (loadTerrain)
                {
                    if (Math.Abs(Network.OriginLat-50.0617)>1e-7 || Math.Abs(Network.OriginLon-19.9373)>1e-7)
                        throw new ReplayDataException("Origin sieci niezgodny z ukladem terenu");
                    Terrain = TerrainView.Load(Path.Combine(dir,terrainFile),ground);
                    Surface = Terrain.Surface;
                    if (loadOsm) LoadOsm(Path.Combine(dir,osmFile));
                    if (loadBuildings) LoadBuildings(Path.Combine(dir,buildingsFile));
                    var rig = Camera.main != null ? Camera.main.GetComponent<CameraRig>() : null;
                    if (rig != null) { rig.Surface=Surface; rig.focus=Surface.Bounds.center; rig.height=650; }
                }
                Bridges?.BindNetwork(Network);
                var furniture = new GameObject("StopFurniture").AddComponent<StopFurniture>();
                if(City!=null)
                {
                    City.ReadyChanged+=()=>
                    {
                        InitStopFurniture(furniture);
                        var roads=new GameObject("CityNetwork").AddComponent<CityNetworkView>();
                        roads.Bridges=Bridges;
                        roads.Bind(Network,Surface,City.Manifest.TileSize,ground,routeMaterial,stop,furniture.PlacedStopIds,reviewRoute);
                    };
                }
                else
                {
                    InitStopFurniture(furniture);
                    NetworkRenderer.Build(Network, ground, routeMaterial != null ? routeMaterial : route, stop, Surface, furniture.PlacedStopIds, bridges: Bridges, reviewRoute: reviewRoute);
                }
                foreach(var layer in layers)
                {
                    layer.Fleet=new GameObject("Fleet "+layer.Source).AddComponent<BusFleet>();
                    layer.Fleet.Init(layer.Positions,bus,Surface,Bridges,layer.Metadata,ShowSourceMarkers,busPrefab,busModels,DestinationDisplay);
                }
                SetBusDisplayScale(busDisplayScale);
                Fleet=layers[0].Fleet;
                // GPS window anchors the comparison. If GPS is unavailable, DES defines the window.
                Clock = new PlaybackClock(Positions.TMin, Positions.TMax, speed);
                FocusStandaloneDes(Camera.main!=null?Camera.main.GetComponent<CameraRig>():null);
                TickLayers(true);
                sw.Stop();
                Debug.Log($"BusReplay: wczytano {Positions.Tracks.Count} pojazdow w {sw.ElapsedMilliseconds} ms");
            }
            catch (ReplayDataException ex)
            {
                Fail(ex.Message);
                return;
            }
            catch (Exception ex)
            {
                Fail("Blad wczytywania danych: " + ex.Message);
                return;
            }
            var hud = new GameObject("Hud").AddComponent<HudView>();
            hud.Init(this);
            var panel = new GameObject("SelectionPanel").AddComponent<SelectionPanel>();
            panel.Init(this);
            var controls = new GameObject("PlaybackControls").AddComponent<ReplayControls>();
            controls.Init(this, panel);
            var presentation = new GameObject("Presentation").AddComponent<ReplayPresentation>();
            presentation.Init(this, panel);
            controls.Presentation = presentation;
            new GameObject("StopLabels").AddComponent<StopLabels>().Init(this, hud, panel, controls);
            if (!string.IsNullOrEmpty(reserveDemoFile))
                new GameObject("ReserveDemoHud").AddComponent<ReserveDemoHud>()
                    .Init(this, Path.Combine(Application.streamingAssetsPath, "data", reserveDemoFile));
            Loaded?.Invoke();
        }

        const string NetworkCmd = "uv run export-network --positions data/processed/unity_samples/obs_peak30.meta.json";
        const string PositionsCmd = "uv run tools/unity/export_gps_positions.py --from 2026-10-14T07:30 --to 2026-10-14T08:00 --out data/processed/unity_samples/obs_peak30";

        ReplayLayer ReadLayer(string dir,string file,bool verifyHash=false)
        {
            string path=Path.Combine(dir,file);
            string metaPath=Path.Combine(dir,file.EndsWith(".jsonl",StringComparison.OrdinalIgnoreCase)?file.Substring(0,file.Length-6)+".meta.json":file+".meta.json");
            RequireFile(path,file,PositionsCmd);RequireFile(metaPath,file+" meta",PositionsCmd);
            var meta=PositionsLoader.ParseMeta(File.ReadAllText(metaPath));
            if(verifyHash)
            {
                using var sha=System.Security.Cryptography.SHA256.Create();
                using var stream=File.OpenRead(path);
                string hash=BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","");
                if(!string.Equals(hash,meta.Sha256,StringComparison.OrdinalIgnoreCase))
                    throw new ReplayDataException("Niezgodny SHA256 eksportu: "+file);
            }
            var data=PositionsLoader.Parse(File.ReadLines(path));
            if(!string.IsNullOrEmpty(meta.Gtfs)&&meta.Gtfs!=Network.Gtfs)Debug.LogWarning("Rozne GTFS sieci i pozycji: "+file);
            if(data.SkippedLines>0)Debug.LogWarning("Pominieto bledne wiersze: "+data.SkippedLines);
            return new ReplayLayer{Positions=data,Metadata=meta};
        }

        ReplayLayer TryComparisonLayer(string dir,string file,string source)
        {
            try
            {
                var layer=ReadLayer(dir,file);
                ReplayLayerData.Create(layer.Positions,layer.Metadata,Network,source);
                return layer;
            }
            catch(Exception ex){Debug.LogWarning(source+" pominiete: "+ex.Message);return null;}
        }

        /// <summary>Wczytaj i zbuduj kandydata przed wymianą floty; mapa i GPS pozostają na miejscu.</summary>
        public bool SwitchScenario(int index)
        {
            ReplayLayer next=null,old=null,primary=null;
            PlaybackClock clock=null;
            ScenarioChoice choice=null;
            try
            {
                if(Clock==null||index<0||index>=scenarios.Length)throw new ReplayDataException("Nieznany scenariusz");
                choice=scenarios[index];
                next=ReadLayer(Path.Combine(Application.streamingAssetsPath,"data"),choice.file,true);
                if(string.IsNullOrWhiteSpace(next.Metadata.ScenarioName))next.Metadata.ScenarioName=choice.name;
                var validated=ReplayLayerData.Create(next.Positions,next.Metadata,Network,"sim");
                old=GetLayer("sim");
                ReplayLayerData.CheckScenario(validated,old==null?null:ReplayLayerData.Create(old.Positions,old.Metadata,Network,"sim"));
                var gps=GetLayer("obs");
                if(gps!=null)ReplayLayerData.CheckPair(ReplayLayerData.Create(gps.Positions,gps.Metadata,Network,"obs"),validated);
                primary=gps??next;
                clock=new PlaybackClock(primary.Positions.TMin,primary.Positions.TMax,Clock.Speed){Paused=Clock.Paused};
                if(Clock.T<clock.TMin||Clock.T>clock.TMax)
                    throw new ReplayDataException("Bieżąca godzina jest poza zakresem scenariusza; przewiń do wspólnego zakresu");
                clock.Seek(Clock.T);
                var go=new GameObject("Fleet sim");go.transform.SetParent(transform,false);go.SetActive(false);
                next.Fleet=go.AddComponent<BusFleet>();
                next.Fleet.Init(next.Positions,bus,Surface,Bridges,next.Metadata,true,busPrefab,busModels,DestinationDisplay);
                foreach(var v in next.Fleet.Views.Values)v.SetDisplayScale(busDisplayScale);
                next.Fleet.Tick(clock.T,true);
                next.Shown=old?.Shown??true;
            }
            catch(Exception ex)
            {
                if(next?.Fleet!=null)DisposeFleet(next.Fleet);
                ScenarioError="Nie zmieniono scenariusza: "+ex.Message.Split('\n')[0];
                Debug.LogWarning(ScenarioError);NoticeOverlay.Show(ScenarioError);
                return false;
            }
            // Commit only after validation and construction have succeeded.
            var selection=UnityEngine.Object.FindAnyObjectByType<SelectionPanel>();
            if(selection?.Selected!=null&&selection.Selected.Source=="sim")selection.Select(null);
            if(old!=null){layers[layers.IndexOf(old)]=next;old.Fleet.gameObject.SetActive(false);DisposeFleet(old.Fleet);}
            else layers.Add(next);
            Positions=primary.Positions;ReplayMetadata=primary.Metadata;Fleet=primary.Fleet;Clock=clock;
            if(Comparing)comparisonFile=choice.file;else positionsFile=choice.file;
            next.Fleet.gameObject.SetActive(next.Shown);
            ScenarioError=null;NoticeOverlay.Clear();
            RefreshReplay();
            return true;
        }

        static void DisposeFleet(BusFleet fleet)
        {
            if(Application.isPlaying)Destroy(fleet.gameObject);else DestroyImmediate(fleet.gameObject);
        }

        public ReplayLayer GetLayer(string source)=>layers.Find(layer=>layer.Source==source);
        void InitStopFurniture(StopFurniture furniture)
        {
            if (!useGenericStopPoles)
            {
                furniture.InitDefault(Network, Surface);
                return;
            }

            var settings = new StopModelSettings
            {
                stops = Array.ConvertAll(Network.Stops, stop => new StopModelSetting { stop_id = stop.StopId })
            };
            furniture.Init(Network, Surface, settings);
        }

        void FocusStandaloneDes(CameraRig rig)
        {
            if(rig==null||Comparing||ReplayMetadata?.Source!="sim")return;
            if (focusNetworkOnStart)
            {
                if (ReplayCameraPresets.LibertowFrame(Network) is { } libertow)
                {
                    rig.SetView(libertow.Focus, libertow.Height);
                    return;
                }
                Rect bounds = Network.Bbox;
                rig.SetView(bounds.center, Mathf.Max(bounds.width, bounds.height) * .8f);
                return;
            }
            foreach(var track in Positions.Tracks.Values)
            {
                var sample=track.Sample(Clock.T);
                if(!sample.Visible)continue;
                rig.focus=sample.Pos;rig.height=900;
                break;
            }
        }

        public void SetBusDisplayScale(float scale)
        {
            if(scale!=1f&&scale!=2f&&scale!=4f)throw new ArgumentOutOfRangeException(nameof(scale));
            busDisplayScale=scale;
            foreach(var layer in layers)
                foreach(var view in layer.Fleet.Views.Values)view.SetDisplayScale(scale);
            TimeChanged?.Invoke();
        }

        public void SetSourceVisible(string source,bool shown)
        {
            var layer=GetLayer(source);if(layer==null)return;
            layer.Shown=shown;layer.Fleet.gameObject.SetActive(shown);RefreshReplay();
        }

        void TickLayers(bool force=false)
        {
            foreach(var layer in layers)layer.Fleet.Tick(Clock.T,force);
        }

        static void RequireFile(string path, string name, string cmd)
        {
            if (File.Exists(path)) return;
            throw new ReplayDataException(
                $"Brak pliku danych: {name}\n(oczekiwano w {path})\n" +
                "Wygeneruj: " + cmd + "\n" +
                "i skopiuj do unity/Assets/StreamingAssets/data/");
        }

        // Warstwy OSM sa dekoracja: kazdy ich problem konczy sie komunikatem, nie zatrzymaniem replayu.
        void LoadOsm(string path)
        {
            try
            {
                Osm = OsmView.Load(path, Terrain.Surface, Terrain.ManifestSha256, route);
                // Kopia: zmiana koloru nie moze trafic do assetu Route.mat w edytorze.
                routeMaterial = new Material(route) { name = "Route (styl mapy)" };
                SetMapStyle(true);
            }
            catch (Exception ex)
            {
                Osm = null;
                Debug.LogWarning("Warstwy OSM pominiete: " + ex.Message);
                NoticeOverlay.Show("Warstwy OSM pominiete: " + ex.Message);
            }
        }

        // Jak OSM: budynki sa dekoracja, problem z paczka daje komunikat zamiast bledu replayu.
        void LoadBuildings(string path)
        {
            try
            {
                // Bus.mat to oswietlony URP/Lit; kopie materialow robi BuildingsView.
                Buildings = City!=null ? BuildingsView.Load(path,City.ManifestSha256,bus,"city",City.Manifest.HeightOrigin) :
                    BuildingsView.Load(path, Terrain.ManifestSha256, bus);
                Debug.Log($"BusReplay: wczytano {Buildings.BuildingCount} budynkow LoD1");
            }
            catch (Exception ex)
            {
                Buildings = null;
                Debug.LogWarning("Budynki LoD1 pominiete: " + ex.Message);
                NoticeOverlay.Show("Budynki LoD1 pominiete: " + ex.Message);
            }
        }

        public void ToggleBuildings()
        {
            if (Buildings != null) Buildings.Visible = !Buildings.Visible;
        }

        Color CityRouteColor(bool mapStyle)
        {
            if (reviewRoute != null) return new Color(1f, .46f, .06f);
            return mapStyle ? (Color)OsmStyle.RouteColor : route.color;
        }

        public void ToggleOsm()
        {
            if(City!=null)
            {
                City.SetMapStyle(!City.MapStyle);
                routeMaterial.color = CityRouteColor(City.MapStyle);
                return;
            }
            if (Osm == null) return;
            Osm.Visible = !Osm.Visible;
            SetMapStyle(Osm.Visible);
        }

        void SetMapStyle(bool on)
        {
            Terrain.SetMapStyle(on);
            routeMaterial.color = on ? (Color)OsmStyle.RouteColor : route.color;
        }

        void OnDestroy()
        {
            if (routeMaterial != null) Destroy(routeMaterial);
        }

        static void Fail(string msg)
        {
            Debug.LogError(msg);
            ErrorOverlay.Show(msg);
        }

        public void SeekNormalized(double fraction)
        {
            Clock.SeekNormalized(fraction);
            RefreshReplay();
        }

        public void Restart()
        {
            Clock.Restart();
            RefreshReplay();
        }

        void RefreshReplay()
        {
            TickLayers(true);
            TimeChanged?.Invoke();
        }

        void Update()
        {
            if (Clock == null) return;
            Clock.Advance(Time.unscaledDeltaTime);
            TickLayers();
        }
    }
}
