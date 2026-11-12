// Lokalna scena demonstracyjna: pośredni MSIP i istniejący replay DES po GTFS.
using System;
using System.IO;
using BusReplay;
using BusReplay.Core;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.InputSystem;

[DefaultExecutionOrder(-100)]
public class MsipBusDemo : MonoBehaviour
{
    public GameObject MeshRoot;
    public CameraRig CameraRig;
    public string DataFolder = "msip_bus_demo_des";
    public BusFleet Fleet { get; private set; }
    public PlaybackClock Clock { get; private set; }
    public int BusesInView { get; private set; }
    public int TrackCount { get; private set; }
    public string Error { get; private set; }
    public double StartT { get; private set; }
    public int CountAtStart { get; private set; }
    Rect busBounds;
    double localOffset;
    string sourceLabel;
    PositionsData replay;
    readonly System.Collections.Generic.Dictionary<string, float> headings = new System.Collections.Generic.Dictionary<string, float>();
    readonly float[] speeds = { 1, 5, 10 };

    sealed class MeshSurface : IReplaySurface
    {
        readonly MeshCollider[] colliders;
        public Rect Bounds { get; private set; }
        public event Action<Rect> Changed { add { } remove { } }
        public MeshSurface(MeshCollider[] source, Rect bounds) { colliders = source; Bounds = bounds; }
        public bool Contains(float x, float z) { return Bounds.Contains(new Vector2(x, z)); }
        public float SpacingAt(float x, float z) { return 1; }
        public bool TryHeight(float x, float z, out float y)
        {
            y = float.NegativeInfinity;
            if (!Contains(x, z)) return false;
            var ray = new Ray(new Vector3(x, 500, z), Vector3.down);
            foreach (var collider in colliders)
            {
                var b = collider.bounds;
                if (x < b.min.x || x > b.max.x || z < b.min.z || z > b.max.z) continue;
                RaycastHit hit;
                // Zapytanie wyłącznie do siatki MSIP nie trafia w collider dachu autobusu.
                if (collider.Raycast(ray, out hit, 1000)) y = Mathf.Max(y, hit.point.y);
            }
            return float.IsFinite(y);
        }
    }

    void Start()
    {
        try
        {
            string root = Path.Combine(Application.streamingAssetsPath, "data/" + DataFolder);
            var metadata = JObject.Parse(File.ReadAllText(Path.Combine(root, "demo.json")));
            byte[] bytes = File.ReadAllBytes(Path.Combine(root, "obs_local.jsonl"));
            string hash;
            using (var sha = System.Security.Cryptography.SHA256.Create())
                hash = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
            if (hash != (string)metadata["export_sha256"]) throw new InvalidDataException("Niezgodny hash replayu");
            sourceLabel = ((string)metadata["source_kind"] == "sim" ? "DES " : "GPS ") + (string)metadata["service_date"];
            var data = PositionsLoader.Parse(File.ReadLines(Path.Combine(root, "obs_local.jsonl")));
            replay = data;
            TrackCount = data.Tracks.Count;
            var r = metadata["bus_center_rect"];
            busBounds = Rect.MinMaxRect((float)r[0], (float)r[1], (float)r[2], (float)r[3]);
            Physics.SyncTransforms();
            var surface = new MeshSurface(MeshRoot.GetComponentsInChildren<MeshCollider>(), Rect.MinMaxRect(-1050, -250, -850, -60));
            Fleet = new GameObject("Fleet " + sourceLabel).AddComponent<BusFleet>();
            Fleet.Init(data, null, surface, modelPrefab: Resources.Load<GameObject>("CityModels/KrakowStandardBus"));
            foreach (var view in Fleet.Views.Values) view.SetDisplayScale(1);
            StartT = (double)metadata["start_t"];
            localOffset = (double)metadata["local_offset_s"];
            Clock = new PlaybackClock((double)metadata["t_min"], (double)metadata["t_max"], 1);
            Clock.Seek(StartT);
            Home(); Apply(); CountAtStart = BusesInView;
            Debug.Log("MSIP bus demo: " + sourceLabel + ", " + TrackCount + " trajektorii, " + BusesInView + " autobusow na starcie");
        }
        catch (Exception ex) { Error = ex.Message; Debug.LogException(ex); }
    }

    public void Home()
    {
        CameraRig.focus = new Vector2(-950, -155);
        CameraRig.height = 210; CameraRig.pitch = 65; CameraRig.yaw = 0;
    }

    public void Seek(double t)
    {
        if (Clock == null) return;
        Clock.Seek(t); Apply();
    }

    void Apply()
    {
        Fleet.Tick(Clock.T, true);
        BusesInView = 0;
        foreach (var view in Fleet.Views.Values)
        {
            // Poza próbką zachowujemy oryginalną trajektorię, ale ukrywamy model.
            if (!view.Current.Visible || !busBounds.Contains(view.Current.Pos)) view.gameObject.SetActive(false);
            else if (view.gameObject.activeSelf)
            {
                BusesInView++;
                var track = replay.Tracks[view.VehicleId];
                var a = track.Sample(Math.Max(replay.TMin, Clock.T - .5));
                var b = track.Sample(Math.Min(replay.TMax, Clock.T + .5));
                var motion = b.Pos - a.Pos;
                float heading;
                // Przy rzadkich próbkach interpolacja zapisanych kątów może obracać
                // model bokiem do toru. Orientację widoku wyznaczamy ze stycznej ruchu.
                if (a.Visible && b.Visible && motion.sqrMagnitude > .0001f)
                    headings[view.VehicleId] = heading = Mathf.Atan2(motion.x, motion.y) * Mathf.Rad2Deg;
                else if (!headings.TryGetValue(view.VehicleId, out heading)) heading = view.Current.HeadingDeg;
                view.transform.rotation = Quaternion.Euler(0, heading, 0);
            }
        }
    }

    void Update()
    {
        if (Clock == null) return;
        var kb = Keyboard.current;
        var mouse = Mouse.current;
        bool onHud = mouse != null && mouse.position.ReadValue().x < 1060 && mouse.position.ReadValue().y > Screen.height - 115;
        CameraRig.enabled = !onHud;
        if (kb != null)
        {
            if (kb.spaceKey.wasPressedThisFrame) Clock.Paused = !Clock.Paused;
            if (kb.rKey.wasPressedThisFrame) Seek(StartT);
            if (kb.fKey.wasPressedThisFrame) Home();
            if (kb.digit1Key.wasPressedThisFrame) Clock.Speed = 1;
            if (kb.digit2Key.wasPressedThisFrame) Clock.Speed = 5;
            if (kb.digit3Key.wasPressedThisFrame) Clock.Speed = 10;
        }
        CameraRig.height = Mathf.Clamp(CameraRig.height, 80, 350);
        CameraRig.pitch = 65;
        Clock.Advance(Time.unscaledDeltaTime); Apply();
    }

    void OnGUI()
    {
        if (Clock == null) { GUI.Box(new Rect(10, 10, 900, 60), Error ?? "Wczytywanie replayu..."); return; }
        GUI.Box(new Rect(10, 10, 1040, 100), "MSIP Krakow 2023 + " + sourceLabel + " | " + PlaybackClock.LocalHms(Clock.T, localOffset) + " | autobusy w wycinku: " + BusesInView);
        if (GUI.Button(new Rect(20, 40, 120, 28), Clock.Paused ? "Wznow / Spacja" : "Pauza / Spacja")) Clock.Paused = !Clock.Paused;
        for (int i = 0; i < speeds.Length; i++)
            if (GUI.Button(new Rect(150 + 80 * i, 40, 75, 28), "x" + speeds[i])) Clock.Speed = speeds[i];
        if (GUI.Button(new Rect(400, 40, 140, 28), "R - moment startu")) Seek(StartT);
        if (GUI.Button(new Rect(550, 40, 130, 28), "F - kadr z gory")) Home();
        double fraction = GUI.HorizontalSlider(new Rect(25, 80, 650, 20), (float)Clock.NormalizedTime, 0, 1);
        if (Math.Abs(fraction - Clock.NormalizedTime) > .001) Seek(Clock.TMin + fraction * Clock.Duration);
        GUI.Label(new Rect(700, 40, 340, 50), "1/2/3: x1/x5/x10 | WASD, kolko, PPM\nMSIP medium: 13210 trojkatow | modele umowne 12 m");
        GUI.Box(new Rect(10, Screen.height - 38, 1050, 28), "Model: Urzad Miasta Krakowa / MSIP 2023 | " + sourceLabel + " - oryginalny replay, bez zageszczania ruchu | Proba lokalna");
    }
}
