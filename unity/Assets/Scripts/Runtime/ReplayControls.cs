using System.Collections.Generic;
using BusReplay.Core;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace BusReplay
{
    /// <summary>Gest zaczety nad UI nie moze po opuszczeniu panelu sterowac mapa.</summary>
    public sealed class ReplayPointerGate
    {
        bool captured;
        public bool BlocksWorldInput { get; private set; }

        public void Update(bool overUi, bool pressed, bool held)
        {
            if (overUi && pressed) captured = true;
            BlocksWorldInput = overUi || captured;
            // Blokada obowiazuje jeszcze w klatce puszczenia przycisku.
            if (!held) captured = false;
        }
    }

    /// <summary>Sterowanie wspolnym zegarem replayu, bez zmiany Time.timeScale.</summary>
    [DefaultExecutionOrder(-1000)]
    public class ReplayControls : MonoBehaviour
    {
        static ReplayControls current;
        readonly ReplayPointerGate pointerGate = new ReplayPointerGate();
        readonly List<Rect> screenRects = new List<Rect>();
        readonly Vector3[] corners = new Vector3[4];
        readonly Dictionary<float, Image> speedImages = new Dictionary<float, Image>();
        readonly Color idleColor = new Color(.18f, .22f, .28f, 1);
        readonly Color activeColor = new Color(.04f, .43f, .55f, 1);
        ReplayApp app;
        SelectionPanel selection;
        RectTransform panel;
        Slider timeline;
        TMP_Text pauseLabel;
        Image osmImage;
        Button gpsButton,desButton;
        TMP_Text busSizeLabel,scenarioLabel,scenarioRunLabel,rangeStart,rangeEnd;
        bool lastPaused;
        float lastSpeed = -1;

        public static bool WorldInputBlocked => current != null && current.pointerGate.BlocksWorldInput;

        public void Init(ReplayApp replay, SelectionPanel selectionPanel)
        {
            app = replay;
            selection = selectionPanel;
            current = this;
            var canvas = HudView.CreateCanvas(transform, "PlaybackCanvas", 12);
            canvas.gameObject.AddComponent<GraphicRaycaster>();
            if (EventSystem.current == null)
            {
                var events = new GameObject("ReplayEventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
                events.transform.SetParent(transform, false);
            }

            panel = ImageRect(canvas.transform, "PlaybackPanel", new Color(.035f, .045f, .065f, .94f));
            panel.anchorMin = panel.anchorMax = panel.pivot = new Vector2(.5f, 0);
            panel.anchoredPosition = new Vector2(0, 20);
            panel.sizeDelta = new Vector2(980, 156);
            if(app.ShowSourceMarkers)
            {
                panel.sizeDelta=new Vector2(980,220);
                if(app.Comparing)
                {
                    gpsButton=MakeButton("GpsToggle","GPS — koło",24,310,158);
                    desButton=MakeButton("DesToggle","DES — romb",346,310,158);
                    gpsButton.onClick.AddListener(()=>{var layer=app.GetLayer("obs");if(layer!=null)app.SetSourceVisible("obs",!layer.Shown);});
                }
                else desButton=MakeButton("DesToggle","DES — romb",24,632,158);
                var sizeButton=MakeButton("BusSize","Autobusy ×1",668,288,158);
                busSizeLabel=sizeButton.GetComponentInChildren<TMP_Text>();
                sizeButton.onClick.AddListener(()=>app.SetBusDisplayScale(app.busDisplayScale==4?1:app.busDisplayScale*2));
                desButton.onClick.AddListener(()=>{var layer=app.GetLayer("sim");if(layer!=null)app.SetSourceVisible("sim",!layer.Shown);});
            }

            if(app.scenarios.Length>0)
            {
                panel.sizeDelta=new Vector2(980,320);
                var scenario=MakeButton("ScenarioSwitch","Scenariusz",24,932,260);
                scenarioLabel=scenario.GetComponentInChildren<TMP_Text>();
                scenario.onClick.AddListener(()=>{app.SwitchScenario((app.ScenarioIndex+1)%app.scenarios.Length);Refresh();});
                scenarioRunLabel=HudView.MakeText(panel,"ScenarioRun",18,TextAlignmentOptions.MidlineLeft);
                Place(scenarioRunLabel.rectTransform,24,226,932,30);
            }

            var pause = MakeButton("Pause", "Pauza", 24, 130);
            pause.onClick.AddListener(() => { app.Clock.Paused = !app.Clock.Paused; Refresh(); });
            pauseLabel = pause.GetComponentInChildren<TMP_Text>();
            MakeButton("Restart", "Od początku", 166, 172).onClick.AddListener(app.Restart);
            foreach (float speed in new[] { 1f, 10f, 60f })
            {
                float x = speed == 1 ? 370 : speed == 10 ? 478 : 586;
                var button = MakeButton("Speed" + speed, "×" + speed, x, 96);
                speedImages.Add(speed, button.GetComponent<Image>());
                float value = speed;
                button.onClick.AddListener(() => { app.Clock.Speed = value; Refresh(); });
            }

            var osm = MakeButton("OsmToggle", "Mapa OSM", 700, 150);
            osm.interactable = app.HasOsm;
            osm.onClick.AddListener(() => { app.ToggleOsm(); Refresh(); });
            osmImage = osm.GetComponent<Image>();

            timeline = MakeTimeline();
            timeline.onValueChanged.AddListener(value => app.SeekNormalized(value));
            rangeStart=MakeTimeLabel("RangeStart", app.Clock.TMin, TextAlignmentOptions.MidlineLeft, 24);
            rangeEnd=MakeTimeLabel("RangeEnd", app.Clock.TMax, TextAlignmentOptions.MidlineRight, 656);
            app.TimeChanged += Refresh;
            Refresh();
        }

        Button MakeButton(string name, string label, float x, float width,float y=94)
        {
            var rect = ImageRect(panel, name, idleColor);
            Place(rect, x, y, width, 44);
            var button = rect.gameObject.AddComponent<Button>();
            button.targetGraphic = rect.GetComponent<Image>();
            button.navigation = new Navigation { mode = Navigation.Mode.None };
            var text = HudView.MakeText(rect, "Text", 25, TextAlignmentOptions.Center);
            Stretch(text.rectTransform);
            text.text = label;
            return button;
        }

        Slider MakeTimeline()
        {
            var root = new GameObject("Timeline", typeof(RectTransform));
            root.transform.SetParent(panel, false);
            var rect = (RectTransform)root.transform;
            Place(rect, 24, 38, 932, 36);
            var track = ImageRect(rect, "Track", new Color(.30f, .35f, .42f));
            track.anchorMin = new Vector2(0, .5f);
            track.anchorMax = new Vector2(1, .5f);
            track.sizeDelta = new Vector2(0, 10);
            track.anchoredPosition = Vector2.zero;
            var fill = ImageRect(track, "Fill", new Color(.13f, .66f, .76f));
            Stretch(fill);
            var handle = ImageRect(rect, "Handle", Color.white);
            // Slider steruje pionowymi kotwicami 0..1; bez dodatkowego rozciagania.
            handle.sizeDelta = new Vector2(18, 0);
            var slider = root.AddComponent<Slider>();
            slider.minValue = 0;
            slider.maxValue = 1;
            slider.fillRect = fill;
            slider.handleRect = handle;
            slider.targetGraphic = handle.GetComponent<Image>();
            slider.navigation = new Navigation { mode = Navigation.Mode.None };
            slider.interactable = app.Clock.Duration > 0;
            return slider;
        }

        TMP_Text MakeTimeLabel(string name, double time, TextAlignmentOptions alignment, float x)
        {
            var label = HudView.MakeText(panel, name, 22, alignment);
            Place(label.rectTransform, x, 4, 300, 30);
            label.text = PlaybackClock.LocalHms(time, app.Positions.LocalOffsetS);
            return label;
        }

        static RectTransform ImageRect(Transform parent, string name, Color color)
        {
            var image = new GameObject(name).AddComponent<Image>();
            image.transform.SetParent(parent, false);
            image.color = color;
            return image.rectTransform;
        }

        static void Place(RectTransform rect, float x, float y, float width, float height)
        {
            rect.anchorMin = rect.anchorMax = rect.pivot = Vector2.zero;
            rect.anchoredPosition = new Vector2(x, y);
            rect.sizeDelta = new Vector2(width, height);
        }

        static void Stretch(RectTransform rect)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = rect.offsetMax = Vector2.zero;
        }

        void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard != null && keyboard.mKey.wasPressedThisFrame && app != null && app.HasOsm)
                app.ToggleOsm();
            var mouse = Mouse.current;
            if (mouse == null) { pointerGate.Update(false, false, false); return; }
            screenRects.Clear();
            GetScreenRects(screenRects);
            if (selection != null) selection.GetScreenRects(screenRects);
            Vector2 position = mouse.position.ReadValue();
            bool over = screenRects.Exists(rect => rect.Contains(position));
            bool pressed = mouse.leftButton.wasPressedThisFrame || mouse.rightButton.wasPressedThisFrame || mouse.middleButton.wasPressedThisFrame;
            bool held = mouse.leftButton.isPressed || mouse.rightButton.isPressed || mouse.middleButton.isPressed;
            pointerGate.Update(over, pressed, held);
        }

        void LateUpdate() => Refresh();

        public void Refresh()
        {
            if (app == null || app.Clock == null || timeline == null) return;
            timeline.SetValueWithoutNotify((float)app.Clock.NormalizedTime);
            RefreshSource(gpsButton,"obs","GPS — koło");RefreshSource(desButton,"sim","DES — romb");
            if(rangeStart!=null)rangeStart.text=PlaybackClock.LocalHms(app.Clock.TMin,app.Positions.LocalOffsetS);
            if(rangeEnd!=null)rangeEnd.text=PlaybackClock.LocalHms(app.Clock.TMax,app.Positions.LocalOffsetS);
            if(scenarioLabel!=null)scenarioLabel.text="Scenariusz: "+(string.IsNullOrEmpty(app.ActiveScenario)?"wybierz":app.ActiveScenario)+"  ›";
            if(scenarioRunLabel!=null)scenarioRunLabel.text="DES · "+(app.GetLayer("sim")?.Metadata.RunId??"brak danych");
            if(busSizeLabel!=null)busSizeLabel.text="Autobusy ×"+app.busDisplayScale;
            if (osmImage != null) osmImage.color = app.OsmVisible ? activeColor : idleColor;
            if (lastSpeed != app.Clock.Speed || lastPaused != app.Clock.Paused)
            {
                lastSpeed = app.Clock.Speed;
                lastPaused = app.Clock.Paused;
                pauseLabel.text = lastPaused ? "Wznów" : "Pauza";
                foreach (var pair in speedImages)
                    pair.Value.color = pair.Key == lastSpeed ? activeColor : idleColor;
            }
        }

        void RefreshSource(Button button,string source,string label)
        {
            if(button==null)return;
            var layer=app.GetLayer(source);button.interactable=layer!=null;
            button.GetComponent<Image>().color=layer!=null&&layer.Shown?activeColor:idleColor;
            string text=label+(layer==null?": brak danych":layer.Shown?" ("+layer.Fleet.VisibleCount+")":": ukryte");
            var body=button.GetComponentInChildren<TMP_Text>();if(body.text!=text)body.text=text;
        }

        public void GetScreenRects(List<Rect> into)
        {
            if (panel == null || !gameObject.activeInHierarchy) return;
            panel.GetWorldCorners(corners);
            into.Add(Rect.MinMaxRect(corners[0].x, corners[0].y, corners[2].x, corners[2].y));
        }

        void OnDisable() { if (current == this) current = null; }
        void OnEnable() { if (app != null) current = this; }
        void OnDestroy()
        {
            if (app != null) app.TimeChanged -= Refresh;
            if (current == this) current = null;
        }
    }
}
