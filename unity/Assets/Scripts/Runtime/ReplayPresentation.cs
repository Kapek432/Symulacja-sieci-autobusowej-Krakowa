using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace BusReplay
{
    /// <summary>Kadry oraz jedna etykieta i ramka klikniętego autobusu.</summary>
    public sealed class ReplayPresentation : MonoBehaviour
    {
        ReplayApp app;
        SelectionPanel selection;
        Camera cameraView;
        CameraRig rig;
        Canvas canvas;
        RectTransform toolbar, badge, frame;
        TMP_Text caption;
        SelectedRouteOverlay routeOverlay;
        HudView hud;
        ReplayControls controls;
        ReplayStopSearch stopSearch;
        readonly List<Rect> blocked = new List<Rect>(8);
        readonly Vector3[] corners = new Vector3[4];
        float nextText;
        string lastText;
        string lastRoute, lastSource;
        float lastDelay;
        bool hasText;
        BusView previous;
        public ReplayCameraPresets.Preset[] Presets { get; private set; }
        public SelectedRouteOverlay RouteOverlay => routeOverlay;
        public bool IsEditingStopSearch => stopSearch != null && stopSearch.IsEditing;

        public static string Label(string route, string source, float delay)
        {
            string origin = source == "obs" ? "GPS" : source == "sim" ? "DES" : "replay";
            return route + " · " + origin + " · " + (float.IsNaN(delay) ? "brak opóźnienia" : SelectionPanel.FormatDelay(delay));
        }

        public void Init(ReplayApp replay, SelectionPanel panel)
        {
            app = replay; selection = panel; cameraView = Camera.main;
            hud = FindFirstObjectByType<HudView>(); controls = FindFirstObjectByType<ReplayControls>();
            rig = cameraView != null ? cameraView.GetComponent<CameraRig>() : null;
            canvas = HudView.CreateCanvas(transform, "PresentationCanvas", 13);
            canvas.gameObject.AddComponent<GraphicRaycaster>();
            toolbar = Rect(canvas.transform, "Kadry", new Color(.035f, .045f, .065f, .96f));
            toolbar.anchorMin = toolbar.anchorMax = toolbar.pivot = new Vector2(0, 1);
            toolbar.anchoredPosition = new Vector2(20, -128);
            Presets = ReplayCameraPresets.Build(app.Network, app.Surface != null ? app.Surface.Bounds : app.Network.Bbox);
            toolbar.sizeDelta = new Vector2(Presets.Length * 140 + 16, 48);
            for (int i = 0; i < Presets.Length; i++)
            {
                int index = i;
                var rect = Rect(toolbar, "Kadr " + Presets[i].Label, new Color(.18f, .22f, .28f));
                rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0, 1);
                rect.anchoredPosition = new Vector2(8 + i * 140, -6); rect.sizeDelta = new Vector2(132, 36);
                var button = rect.gameObject.AddComponent<Button>(); button.targetGraphic = rect.GetComponent<Image>();
                button.navigation = new Navigation { mode = Navigation.Mode.None };
                button.interactable = rig != null; button.onClick.AddListener(() => ApplyPreset(index));
                var label = HudView.MakeText(rect, "Nazwa", 21, TextAlignmentOptions.Center);
                Stretch(label.rectTransform); label.text = Presets[i].Label;
            }
            stopSearch = gameObject.AddComponent<ReplayStopSearch>();
            stopSearch.Init(canvas, app.Network.Stops, cameraView, rig,
                Mathf.Max(430, toolbar.sizeDelta.x + 32));
            badge = Rect(canvas.transform, "Wybrany autobus", new Color(.025f, .035f, .05f, .98f));
            badge.sizeDelta = new Vector2(400, 68);
            badge.GetComponent<Image>().raycastTarget = false;
            caption = HudView.MakeText(badge, "Etykieta", 23, TextAlignmentOptions.Center);
            Stretch(caption.rectTransform); caption.textWrappingMode = TextWrappingModes.NoWrap;
            frame = new GameObject("Ramka zaznaczenia", typeof(RectTransform)).GetComponent<RectTransform>();
            frame.SetParent(canvas.transform, false); frame.sizeDelta = new Vector2(66, 66);
            for (int i = 0; i < 4; i++)
            {
                var edge = Rect(frame, "Obwódka " + i, Color.white);
                edge.GetComponent<Image>().raycastTarget = false;
                edge.anchorMin = edge.anchorMax = new Vector2(.5f, .5f);
                edge.sizeDelta = i < 2 ? new Vector2(66, 3) : new Vector2(3, 66);
                edge.anchoredPosition = i < 2 ? new Vector2(0, i == 0 ? -33 : 33) : new Vector2(i == 2 ? -33 : 33, 0);
            }
            badge.gameObject.SetActive(false); frame.gameObject.SetActive(false);
            routeOverlay = new GameObject("Podświetlenie linii").AddComponent<SelectedRouteOverlay>();
            routeOverlay.transform.SetParent(transform, false); routeOverlay.Init(app);
        }

        public bool ApplyPreset(int index)
        {
            if (rig == null || Presets == null || index < 0 || index >= Presets.Length) return false;
            var preset = Presets[index]; rig.SetView(preset.Focus, preset.Height);
            return true;
        }

        void LateUpdate()
        {
            var bus = selection.Selected;
            bool visible = bus != null && bus.IsAvailableInReplay;
            routeOverlay.SelectRoute(visible && app.reviewRoute == null ? bus.Current.RouteId : null);
            if (!visible || cameraView == null) { Hide(); previous = null; return; }
            // Culling zatrzymuje aktualizację transformacji modelu. Zachowaj linię i panel,
            // ale nie rysuj ramki ani etykiety przy starej pozycji poza kadrem.
            if (!bus.gameObject.activeInHierarchy) { Hide(); return; }
            Vector3 screen = cameraView.WorldToScreenPoint(bus.transform.position);
            if (screen.z <= 0 || screen.x < 0 || screen.y < 0 || screen.x > Screen.width || screen.y > Screen.height)
            { Hide(); return; }
            badge.gameObject.SetActive(true); frame.gameObject.SetActive(true);
            frame.anchorMin = frame.anchorMax = badge.anchorMin = badge.anchorMax = Vector2.zero;
            frame.anchoredPosition = new Vector2(screen.x, screen.y) / canvas.scaleFactor;
            blocked.Clear(); selection.GetScreenRects(blocked); hud?.GetScreenRects(blocked);
            controls?.GetPlaybackScreenRects(blocked); Add(toolbar, blocked);
            stopSearch?.GetScreenRects(blocked);
            Vector2 anchor = new Vector2(screen.x, screen.y);
            bool underUi = false;
            for (int i = 0; i < blocked.Count; i++) underUi |= blocked[i].Contains(anchor);
            if (underUi || !TryBadgeRect(anchor, badge.sizeDelta * canvas.scaleFactor,
                    new Vector2(Screen.width, Screen.height), blocked, out Rect placement))
            { Hide(); return; }
            badge.anchoredPosition = placement.center / canvas.scaleFactor;
            if (bus != previous || Time.unscaledTime >= nextText)
            {
                previous = bus; nextText = Time.unscaledTime + .2f;
                float rounded = float.IsNaN(bus.Current.DelayS) ? float.NaN : Mathf.Round(bus.Current.DelayS);
                if (!hasText || lastRoute != bus.Current.RouteId || lastSource != bus.Source || !lastDelay.Equals(rounded))
                {
                    hasText = true; lastRoute = bus.Current.RouteId; lastSource = bus.Source; lastDelay = rounded;
                    string text = app.presentationMode
                        ? "Autobus · " + (bus.Current.Layover ? "postój na pętli" : "opóźnienie " + SelectionPanel.FormatDelay(rounded))
                        : Label(lastRoute, lastSource, bus.Current.DelayS) + "\nPodświetlona cała linia";
                    if (lastText != text) { caption.text = text; lastText = text; }
                }
            }
        }

        void Hide() { badge.gameObject.SetActive(false); frame.gameObject.SetActive(false); }

        public static bool TryBadgeRect(Vector2 anchor, Vector2 size, Vector2 viewport, IReadOnlyList<Rect> occupied, out Rect placement)
        {
            // Najpierw nad pojazdem; gdy przeszkadza HUD, sprawdź boki i miejsce pod nim.
            for (int i = 0; i < 4 + occupied.Count * 2; i++)
            {
                Vector2 offset = i == 0 ? new Vector2(0, size.y * .5f + 40) : i == 1 ? new Vector2(-size.x * .5f - 40, 0)
                    : i == 2 ? new Vector2(size.x * .5f + 40, 0) : new Vector2(0, -size.y * .5f - 40);
                Vector2 center = anchor + offset;
                if (i >= 4)
                {
                    var rect = occupied[(i - 4) / 2];
                    center = new Vector2(anchor.x, i % 2 == 0 ? rect.yMax + size.y * .5f + 4 : rect.yMin - size.y * .5f - 4);
                }
                center.x = Mathf.Clamp(center.x, size.x * .5f + 4, Mathf.Max(size.x * .5f + 4, viewport.x - size.x * .5f - 4));
                center.y = Mathf.Clamp(center.y, size.y * .5f + 4, Mathf.Max(size.y * .5f + 4, viewport.y - size.y * .5f - 4));
                placement = new Rect(center - size * .5f, size);
                bool free = placement.xMin >= 0 && placement.yMin >= 0 && placement.xMax <= viewport.x && placement.yMax <= viewport.y;
                for (int j = 0; free && j < occupied.Count; j++) free = !placement.Overlaps(occupied[j]);
                if (free) return true;
            }
            placement = default; return false;
        }

        public void GetScreenRects(List<Rect> into)
        {
            if (!isActiveAndEnabled) return;
            if (toolbar != null) Add(toolbar, into);
            stopSearch?.GetScreenRects(into);
            if (badge != null && badge.gameObject.activeSelf) Add(badge, into);
        }

        void Add(RectTransform rect, List<Rect> into)
        {
            rect.GetWorldCorners(corners);
            into.Add(UnityEngine.Rect.MinMaxRect(corners[0].x, corners[0].y, corners[2].x, corners[2].y));
        }

        static RectTransform Rect(Transform parent, string name, Color color)
        {
            var image = new GameObject(name).AddComponent<Image>(); image.transform.SetParent(parent, false);
            image.color = color; return image.rectTransform;
        }

        static void Stretch(RectTransform rect)
        {
            rect.anchorMin = Vector2.zero; rect.anchorMax = Vector2.one; rect.offsetMin = rect.offsetMax = Vector2.zero;
        }
    }
}
