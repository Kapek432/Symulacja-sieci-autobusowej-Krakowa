// Adapter lokalnego MSIP do wspólnej aplikacji i kontrolek replayu miasta.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using BusReplay;
using BusReplay.Core;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.InputSystem;

public class MsipCorridorDemo : MonoBehaviour
{
    public MsipStreamView Stream;
    public CameraRig Rig;
    public string dataset = "msip_179";
    public bool wholeCity;
    public Material groundMaterial, routeMaterial, stopMaterial, busMaterial;
    public ReplayApp App { get; private set; }
    public BusFleet Fleet => App != null ? App.Fleet : null;
    public PlaybackClock Clock => App != null ? App.Clock : null;
    public bool Ready { get; private set; }
    public string Error { get; private set; }
    public int InArea { get; private set; }
    public int GroundTiles { get; private set; }
    public int Tracks => App != null && App.Positions != null ? App.Positions.Tracks.Count : 0;
    public double StartupSeconds { get; private set; }
    public float StartupMaxFrameMs { get; private set; }
    public string FollowId { get; private set; }
    double start;
    int startupFinishedFrame = -1;
    Rect replayBounds;
    Vector2 followAnchor;
    readonly Dictionary<string, float> headings = new Dictionary<string, float>();
    readonly Vector2[] places = { new Vector2(550, 750), new Vector2(-950, -155), new Vector2(1630, -6280) };

    IEnumerator Start()
    {
        double startupAt = Time.realtimeSinceStartupAsDouble;
        string root = Application.streamingAssetsPath + "/data/" + dataset;
        JObject metadata = null;
        CityManifest city = null;
        BridgeProfiles bridges = null;
        string cityPath = Application.streamingAssetsPath + "/data/city_krakow/city.json";
        try
        {
            if (Stream == null || Rig == null || routeMaterial == null || groundMaterial == null || stopMaterial == null || busMaterial == null)
                throw new InvalidOperationException("Brak konfiguracji sceny MSIP. Wykonaj update_msip_corridor_controls.csx w Edit Mode.");
            metadata = JObject.Parse(File.ReadAllText(root + "/replay.meta.json"));
            if ((int?)metadata["schema_version"] != 1 || (string)metadata["source"] != "sim")
                throw new InvalidDataException("Wygeneruj standardowe metadane przez prepare_msip_corridor_replay.py");
            using (var sha = System.Security.Cryptography.SHA256.Create())
            using (var input = File.OpenRead(root + "/replay.jsonl"))
                if (BitConverter.ToString(sha.ComputeHash(input)).Replace("-", "").ToLowerInvariant() != (string)metadata["sha256"])
                    throw new InvalidDataException("SHA replayu 179");
            start = (double)metadata["start_t"];
            city = CityManifest.Parse(File.ReadAllText(cityPath));
            var network = NetworkLoader.Parse(File.ReadAllText(root + "/network.json"));
            city.CheckNetworkOrigin(network);
        }
        catch (Exception e) { Error = e.Message; Debug.LogException(e); }
        if (Error != null) yield break;
        while (!Stream.Ready && Stream.LastError == null) yield return null;
        if (!Stream.Ready) { Error = Stream.LastError; yield break; }
        string cityRoot = Path.GetDirectoryName(cityPath);
        if (city.Generation != null) cityRoot = Path.Combine(cityRoot, city.Generation);
        if (wholeCity && city.BridgesFile != null)
        {
            try
            {
                bridges = BridgeProfiles.Parse(System.Text.Encoding.UTF8.GetString(
                    CityManifest.ReadFile(cityRoot, city.BridgesFile, city.ExtraFiles)));
                if (Math.Abs(bridges.HeightOrigin - city.HeightOrigin) > .0001f)
                    throw new ReplayDataException("Profile mostow maja inne odniesienie wysokosci niz teren");
            }
            catch (Exception e) { Error = e.Message; Debug.LogException(e); }
            if (Error != null) yield break;
        }
        var rects = wholeCity ? Stream.Data.nodes.Where(n => Stream.Data.roots.Contains(n.key)).Select(n => n.rect).ToArray()
            : Stream.Data.groups.Select(g => g.rect).ToArray();
        replayBounds = Rect.MinMaxRect(rects.Min(r => r[0]), rects.Min(r => r[1]), rects.Max(r => r[2]), rects.Max(r => r[3]));
        var ground = new CitySurface(replayBounds, city.TileSize);
        foreach (var tile in city.Tiles)
        {
            if (!rects.Any(r => tile.Rect[0] <= r[2] && tile.Rect[2] >= r[0] && tile.Rect[1] <= r[3] && tile.Rect[3] >= r[1])) continue;
            try { ground.SetTile(tile.Id, 0, city.LoadSurface(cityRoot, tile, 0), null); GroundTiles++; }
            catch (Exception e) { Error = e.Message; Debug.LogException(e); }
            if (Error != null) yield break;
            yield return null;
        }
        var replayObject = new GameObject("Replay " + dataset);
        replayObject.transform.SetParent(transform, false);
        replayObject.SetActive(false);
        App = replayObject.AddComponent<ReplayApp>();
        App.networkFile = dataset + "/network.json";
        App.positionsFile = dataset + "/replay.jsonl";
        App.speed = 10;
        App.ground = groundMaterial; App.route = routeMaterial; App.stop = stopMaterial; App.bus = busMaterial;
        App.busPrefab = Resources.Load<GameObject>("CityModels/KrakowStandardBus");
        App.sceneNotice = (wholeCity ? "Kraków" : "Korytarz 179") + " | DES 06.11.2026\nMSIP 2023 / Urząd Miasta Krakowa | pokaz lokalny";
        App.SetInitialSurface(ground, bridges);
        replayObject.SetActive(true);
        double deadline = Time.realtimeSinceStartupAsDouble + 10;
        while (Clock == null && Time.realtimeSinceStartupAsDouble < deadline) yield return null;
        if (Clock == null) { Error = "Nie udało się uruchomić wspólnego replayu"; yield break; }
        // Standardowy panel informacji zajmuje prawą część; lokalna atrybucja mieści się obok.
        var hud = FindFirstObjectByType<HudView>();
        var notice = hud.transform.Find("HudCanvas/SceneNoticeBackground") as RectTransform;
        if (notice != null)
        {
            notice.sizeDelta = new Vector2(360, 88);
            notice.GetComponentInChildren<TMPro.TMP_Text>().fontSize = 18;
        }
        App.SeekNormalized((start - Clock.TMin) / Clock.Duration);
        if (wholeCity) FocusCity(); else FocusPlace(1);
        // MSIP dostarcza grunt; plansza poza NMT nie reprezentuje dostępnego modelu miasta.
        if (wholeCity)
        {
            var networkView = GameObject.Find("Network");
            if (networkView != null && networkView.transform.Find("Ground") != null)
                networkView.transform.Find("Ground").gameObject.SetActive(false);
        }
        Ready = true;
        startupFinishedFrame = Time.frameCount;
        StartupSeconds = Time.realtimeSinceStartupAsDouble - startupAt;
        StartupMaxFrameMs = Mathf.Max(StartupMaxFrameMs, Time.unscaledDeltaTime * 1000);
    }

    public void FocusCity()
    {
        FollowId = null;
        Rig.SetView(replayBounds.center, Mathf.Max(replayBounds.width, replayBounds.height) * .85f);
    }

    public void FocusPlace(int index)
    {
        FollowId = null;
        Rig.SetView(places[Mathf.Clamp(index, 0, 2)], 350);
        Rig.pitch = 65;
    }
    public void Seek(double t)
    {
        if (Clock != null) App.SeekNormalized((t - Clock.TMin) / Clock.Duration);
    }
    public void FollowNext()
    {
        if (Fleet == null) return;
        var ids = Fleet.Views.Values.Where(v => v.gameObject.activeInHierarchy && v.Current.Visible).Select(v => v.VehicleId).OrderBy(v => v).ToArray();
        if (ids.Length == 0) return;
        FollowId = ids[(Array.IndexOf(ids, FollowId) + 1) % ids.Length];
        FindFirstObjectByType<SelectionPanel>().Select(Fleet.Views[FollowId]);
        Rig.height = 300;
        Rig.focus = followAnchor = Fleet.Views[FollowId].Current.Pos;
    }
    void Update()
    {
        if (!Ready || Time.frameCount <= startupFinishedFrame + 1)
            StartupMaxFrameMs = Mathf.Max(StartupMaxFrameMs, Time.unscaledDeltaTime * 1000);
        if (!Ready) return;
        if (ReplayControls.TextInputFocused) return;
        var kb = Keyboard.current;
        if (kb == null) return;
        if (kb.spaceKey.wasPressedThisFrame) Clock.Paused = !Clock.Paused;
        if (kb.fKey.wasPressedThisFrame) FocusPlace(1);
        if (kb.rKey.wasPressedThisFrame) Seek(start);
        if (kb.tabKey.wasPressedThisFrame) FollowNext();
        if (kb.digit1Key.wasPressedThisFrame) Clock.Speed = 1;
        if (kb.digit2Key.wasPressedThisFrame) Clock.Speed = 10;
        if (kb.digit3Key.wasPressedThisFrame) Clock.Speed = 60;
    }
    void LateUpdate()
    {
        if (!Ready || Fleet == null) return;
        InArea = 0;
        foreach (var view in Fleet.Views.Values)
        {
            if (Stream == null || !view.Current.Visible || !Stream.CoversLoaded(view.Current.Pos.x, view.Current.Pos.y))
            { view.gameObject.SetActive(false); continue; }
            if (!view.gameObject.activeInHierarchy) continue;
            InArea++;
            var track = App.Positions.Tracks[view.VehicleId];
            var a = track.Sample(Math.Max(App.Positions.TMin, Clock.T - .5));
            var b = track.Sample(Math.Min(App.Positions.TMax, Clock.T + .5));
            var delta = b.Pos - a.Pos;
            float heading;
            if (a.Visible && b.Visible && delta.sqrMagnitude > .0001f)
                headings[view.VehicleId] = heading = Mathf.Atan2(delta.x, delta.y) * Mathf.Rad2Deg;
            else if (!headings.TryGetValue(view.VehicleId, out heading)) heading = view.Current.HeadingDeg;
            view.transform.rotation = Quaternion.Euler(0, heading, 0);
        }
        BusView follow;
        if (FollowId != null && Fleet.Views.TryGetValue(FollowId, out follow))
        {
            // Jawny ruch kamery (kadr, przystanek, gest) lub nowy wybór kończy śledzenie.
            var selection = FindFirstObjectByType<SelectionPanel>();
            if (!follow.IsAvailableInReplay || selection == null || selection.Selected != follow ||
                (Rig.focus - followAnchor).sqrMagnitude > .0001f)
                FollowId = null;
            else Rig.focus = followAnchor = follow.Current.Pos;
        }
    }
    void OnGUI()
    {
        if (Error != null) GUI.Box(new Rect(10, 10, 1100, 60), "MSIP: " + Error);
        else if (!Ready) GUI.Box(new Rect(10, 10, 600, 50), "Wczytywanie mapy i autobusów...");
        else if (Stream != null && Stream.LastError != null) GUI.Box(new Rect(10, Screen.height - 40, 1100, 30), "MSIP: " + Stream.LastError);
    }
}
