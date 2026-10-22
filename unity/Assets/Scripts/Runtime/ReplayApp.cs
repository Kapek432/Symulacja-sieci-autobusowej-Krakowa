using System;
using System.Diagnostics;
using System.IO;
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
        public float speed = 10f;
        public bool loadTerrain;
        public bool loadCity;
        public string cityFile = "city_krakow/city.json";
        public string terrainFile = "terrain_179/terrain.json";
        public bool loadOsm;
        public string osmFile = "osm_179/osm.json";
        public Material ground, route, stop, bus;

        public NetworkData Network { get; private set; }
        public PositionsData Positions { get; private set; }
        public PositionsMeta ReplayMetadata {get;private set;}
        public PlaybackClock Clock { get; private set; }
        public BusFleet Fleet { get; private set; }
        public IReplaySurface Surface { get; private set; }
        public TerrainView Terrain { get; private set; }
        public CityView City {get;private set;}
        public bool HasOsm => City!=null || Osm!=null;
        public bool OsmVisible => City!=null ? City.MapStyle : Osm!=null && Osm.Visible;
        /// <summary>null, gdy warstw OSM nie wczytano (brak paczki nie zatrzymuje replayu).</summary>
        public OsmView Osm { get; private set; }
        public event Action Loaded;
        Material routeMaterial;
        public event Action TimeChanged;

        void Start()
        {
            try
            {
                var sw = Stopwatch.StartNew();
                string dir = Path.Combine(Application.streamingAssetsPath, "data");
                string netPath = Path.Combine(dir, networkFile);
                string posPath = Path.Combine(dir, positionsFile);
                string metaName = positionsFile.EndsWith(".jsonl", StringComparison.OrdinalIgnoreCase)
                    ? positionsFile.Substring(0, positionsFile.Length - 6) + ".meta.json"
                    : positionsFile + ".meta.json";
                string metaPath = Path.Combine(dir, metaName);

                RequireFile(netPath, networkFile, NetworkCmd);
                RequireFile(posPath, positionsFile, PositionsCmd);
                RequireFile(metaPath, metaName, PositionsCmd);

                Network = NetworkLoader.Parse(File.ReadAllText(netPath));
                var meta = PositionsLoader.ParseMeta(File.ReadAllText(metaPath));
                ReplayMetadata=meta;
                Positions = PositionsLoader.Parse(File.ReadLines(posPath));

                if (!string.IsNullOrEmpty(meta.Gtfs) && !string.IsNullOrEmpty(Network.Gtfs) && meta.Gtfs != Network.Gtfs)
                    Debug.LogWarning($"Rozne GTFS: siec '{Network.Gtfs}', pozycje '{meta.Gtfs}'");
                if (Positions.SkippedLines > 0)
                    Debug.LogWarning($"Pominieto {Positions.SkippedLines} blednych linii pozycji");

                if(loadCity)
                {
                    CityManifest.Parse(File.ReadAllText(Path.Combine(dir,cityFile))).CheckNetworkOrigin(Network);
                    routeMaterial=new Material(route){name="Route (mapa Krakowa)",color=OsmStyle.RouteColor};
                    City=CityView.Load(Path.Combine(dir,cityFile),ground,route);
                    Surface=City.Surface;
                    City.Bridges?.BindNetwork(Network);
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
                    var rig = Camera.main != null ? Camera.main.GetComponent<CameraRig>() : null;
                    if (rig != null) { rig.Surface=Surface; rig.focus=Surface.Bounds.center; rig.height=650; }
                }
                var furniture = new GameObject("StopFurniture").AddComponent<StopFurniture>();
                if(City!=null)
                {
                    City.ReadyChanged+=()=>
                    {
                        furniture.InitDefault(Network,Surface);
                        var roads=new GameObject("CityNetwork").AddComponent<CityNetworkView>();
                        roads.Bridges=City.Bridges;
                        roads.Bind(Network,Surface,City.Manifest.TileSize,ground,routeMaterial,stop,furniture.PlacedStopIds);
                    };
                }
                else
                {
                    furniture.InitDefault(Network, Surface);
                    NetworkRenderer.Build(Network, ground, routeMaterial != null ? routeMaterial : route, stop, Surface, furniture.PlacedStopIds);
                }
                Fleet = new GameObject("Fleet").AddComponent<BusFleet>();
                Fleet.Init(Positions, bus, Surface,City!=null?City.Bridges:null);
                Clock = new PlaybackClock(Positions.TMin, Positions.TMax, speed);
                Fleet.Tick(Clock.T);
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
            new GameObject("StopLabels").AddComponent<StopLabels>().Init(this, hud, panel, controls);
            Loaded?.Invoke();
        }

        const string NetworkCmd = "uv run export-network --positions data/processed/unity_samples/obs_peak30.meta.json";
        const string PositionsCmd = "uv run src/viz/export_unity.py --from 2026-10-14T07:30 --to 2026-10-14T08:00 --out data/processed/unity_samples/obs_peak30";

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

        public void ToggleOsm()
        {
            if(City!=null)
            {
                City.SetMapStyle(!City.MapStyle);
                routeMaterial.color=City.MapStyle?(Color)OsmStyle.RouteColor:route.color;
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
            Fleet.Tick(Clock.T,true);
            TimeChanged?.Invoke();
        }

        void Update()
        {
            if (Clock == null) return;
            Clock.Advance(Time.unscaledDeltaTime);
            Fleet.Tick(Clock.T);
        }
    }
}
