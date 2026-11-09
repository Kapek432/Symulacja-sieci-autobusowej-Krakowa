using System;
using System.IO;
using System.Text;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace BusReplay
{
    /// <summary>Pokazuje odjazdy z pętli według zegara scenariusza rezerwy.</summary>
    public sealed class ReserveDemoHud : MonoBehaviour
    {
        [Serializable]
        sealed class Demo
        {
            public string stopId;
            public string reserveId;
            public Scenario[] scenarios;
        }

        [Serializable]
        sealed class Scenario
        {
            public string file;
            public int worstGapSeconds;
            public Line[] lines;
        }

        [Serializable]
        sealed class Line
        {
            public string route;
            public double[] departures;
        }

        ReplayApp app;
        Demo demo;
        TextMeshProUGUI summary, marker;
        RectTransform canvasRect;
        int lastSecond = -1;
        string lastFile;

        public void Init(ReplayApp replay, string path)
        {
            app = replay;
            try
            {
                demo = JsonUtility.FromJson<Demo>(File.ReadAllText(path));
                if (demo?.scenarios == null || demo.scenarios.Length == 0)
                    throw new InvalidDataException("Brak listy scenariuszy odjazdów");
            }
            catch (Exception error)
            {
                Debug.LogWarning($"Pokaz rezerwy: {error.Message}");
                enabled = false;
                return;
            }

            var canvas = HudView.CreateCanvas(transform, "ReserveDemoCanvas", 12);
            canvasRect = (RectTransform)canvas.transform;
            var background = new GameObject("TerminalDepartures").AddComponent<Image>();
            background.transform.SetParent(canvas.transform, false);
            background.color = new Color(.035f, .045f, .065f, .94f);
            background.raycastTarget = false;
            var panel = background.rectTransform;
            panel.anchorMin = panel.anchorMax = panel.pivot = new Vector2(0, 1);
            panel.anchoredPosition = new Vector2(20, -115);
            panel.sizeDelta = new Vector2(405, 175);
            summary = HudView.MakeText(panel, "Departures", 23, TextAlignmentOptions.TopLeft);
            summary.rectTransform.anchorMin = Vector2.zero;
            summary.rectTransform.anchorMax = Vector2.one;
            summary.rectTransform.offsetMin = new Vector2(14, 8);
            summary.rectTransform.offsetMax = new Vector2(-10, -8);
            marker = HudView.MakeText(canvas.transform, "ReserveVehicle", 26, TextAlignmentOptions.Center);
            marker.rectTransform.sizeDelta = new Vector2(220, 38);
            marker.color = new Color(.45f, 1f, .92f);
            marker.fontStyle = FontStyles.Bold;

            var stop = Array.Find(app.Network.Stops, item => item.StopId == demo.stopId);
            if (stop != null && Camera.main != null && Camera.main.TryGetComponent<CameraRig>(out var rig))
                rig.SetView(stop.Pos, 410);
            LateUpdate();
        }

        void LateUpdate()
        {
            if (demo == null || app.Clock == null) return;
            double now = app.Clock.T;
            int second = (int)Math.Floor(now - app.Clock.TMin);
            if (second != lastSecond || lastFile != app.positionsFile)
            {
                lastSecond = second;
                lastFile = app.positionsFile;
                var scenario = Array.Find(demo.scenarios, item => item.file == lastFile);
                summary.text = scenario == null ? "Brak odjazdów dla scenariusza." : Describe(scenario, now);
            }
            var camera = Camera.main;
            if (camera == null || !app.Fleet.Views.TryGetValue(demo.reserveId, out var bus) || !bus.isActiveAndEnabled)
            {
                marker.enabled = false;
                return;
            }
            var screen = camera.WorldToScreenPoint(bus.transform.position + Vector3.up * 8);
            marker.enabled = screen.z > 0 && camera.pixelRect.Contains(new Vector2(screen.x, screen.y));
            if (marker.enabled && RectTransformUtility.ScreenPointToLocalPointInRectangle(canvasRect, screen, null, out var local))
            {
                marker.rectTransform.anchoredPosition = local + Vector2.up * 20;
                marker.text = "REZERWA";
            }
        }

        static string Describe(Scenario scenario, double now)
        {
            var text = new StringBuilder("Os. Podwawelskie\nCzas od ostatniego odjazdu\n");
            foreach (var line in scenario.lines)
            {
                int index = Array.FindLastIndex(line.departures, value => value <= now);
                var elapsed = index >= 0 ? now - line.departures[index] : double.PositiveInfinity;
                if (elapsed < 20) text.Append("<color=#77FFE8>");
                text.Append(line.route).Append("    ")
                    .Append(index >= 0 ? Minutes((int)elapsed) : "-");
                if (elapsed < 20) text.Append("  odjazd</color>");
                text.AppendLine();
            }
            return text.Append("Najdłuższa luka o 17:00  ").Append(Minutes(scenario.worstGapSeconds)).ToString();
        }

        static string Minutes(int seconds) => $"{seconds / 60}:{seconds % 60:00}";
    }
}
