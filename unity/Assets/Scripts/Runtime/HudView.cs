using System.Collections.Generic;
using System.Globalization;
using BusReplay.Core;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace BusReplay
{
    /// <summary>Zegar i predkosc w lewym gornym rogu, legenda kolorow w lewym dolnym.</summary>
    public class HudView : MonoBehaviour
    {
        ReplayApp app;
        TextMeshProUGUI clockText;
        RectTransform legendBg, noticeRect;
        int lastSec = -1;
        float lastSpeed = -1f;
        bool lastPaused;
        readonly Vector3[] corners = new Vector3[4];

        public static Canvas CreateCanvas(Transform parent, string name, int order)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var canvas = go.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = order;
            var scaler = go.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920, 1080);
            return canvas;
        }

        public static TextMeshProUGUI MakeText(Transform parent, string name, float size, TextAlignmentOptions align)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var t = go.AddComponent<TextMeshProUGUI>();
            t.fontSize = size;
            t.color = Color.white;
            t.alignment = align;
            t.raycastTarget = false;
            return t;
        }

        public void Init(ReplayApp replay)
        {
            app = replay;
            var canvas = CreateCanvas(transform, "HudCanvas", 10);

            clockText = MakeText(canvas.transform, "Clock", 44, TextAlignmentOptions.TopLeft);
            var rt = clockText.rectTransform;
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0f, 1f);
            rt.anchoredPosition = new Vector2(20f, -15f);
            rt.sizeDelta = new Vector2(500f, 120f);

            if (!string.IsNullOrWhiteSpace(app.sceneNotice))
            {
                var panel = new GameObject("SceneNoticeBackground").AddComponent<Image>();
                panel.transform.SetParent(canvas.transform, false);
                panel.color = new Color(0f, 0f, 0f, .82f);
                panel.raycastTarget = false;
                noticeRect = panel.rectTransform;
                noticeRect.anchorMin = noticeRect.anchorMax = noticeRect.pivot = new Vector2(.5f, 1f);
                noticeRect.anchoredPosition = new Vector2(0f, -12f);
                noticeRect.sizeDelta = new Vector2(760f, 88f);
                var notice = MakeText(panel.transform, "SceneNotice", 24, TextAlignmentOptions.Center);
                notice.text = app.sceneNotice;
                notice.rectTransform.anchorMin = Vector2.zero;
                notice.rectTransform.anchorMax = Vector2.one;
                notice.rectTransform.offsetMin = new Vector2(14f, 4f);
                notice.rectTransform.offsetMax = new Vector2(-14f, -4f);
            }

            // legenda: wiersze od dolu, z ciemnym tlem
            var legend = DelayColors.Legend;
            var bgImg = new GameObject("LegendBg").AddComponent<Image>();
            bgImg.transform.SetParent(canvas.transform, false);
            bgImg.color = new Color(0f, 0f, 0f, 0.8f);
            bgImg.raycastTarget = false;
            legendBg = bgImg.rectTransform;
            legendBg.anchorMin = legendBg.anchorMax = legendBg.pivot = Vector2.zero;
            legendBg.anchoredPosition = new Vector2(10f, 10f);
            legendBg.sizeDelta = new Vector2(400f, legend.Length * 34f + 14f);
            for (int i = 0; i < legend.Length; i++)
            {
                float y = 20f + (legend.Length - 1 - i) * 34f;
                var sq = new GameObject("Swatch" + i).AddComponent<Image>();
                sq.transform.SetParent(canvas.transform, false);
                sq.color = legend[i].color;
                sq.raycastTarget = false;
                var srt = sq.rectTransform;
                srt.anchorMin = srt.anchorMax = srt.pivot = Vector2.zero;
                srt.anchoredPosition = new Vector2(20f, y);
                srt.sizeDelta = new Vector2(26f, 26f);

                var label = MakeText(canvas.transform, "Label" + i, 24, TextAlignmentOptions.MidlineLeft);
                var lrt = label.rectTransform;
                lrt.anchorMin = lrt.anchorMax = lrt.pivot = Vector2.zero;
                lrt.anchoredPosition = new Vector2(56f, y - 2f);
                lrt.sizeDelta = new Vector2(420f, 30f);
                label.text = legend[i].label;
            }
        }

        void Update()
        {
            if (app == null || app.Clock == null) return;
            int sec = (int)System.Math.Floor(app.Clock.T);
            float speed = app.Clock.Speed;
            if (sec == lastSec && speed == lastSpeed && app.Clock.Paused == lastPaused) return;
            lastSec = sec;
            lastSpeed = speed;
            lastPaused = app.Clock.Paused;
            string hms = PlaybackClock.LocalHms(app.Clock.T, app.Positions.LocalOffsetS);
            clockText.text = hms + "\n<size=60%>\u00d7" + speed.ToString("0.##", CultureInfo.InvariantCulture) +
                (lastPaused ? " · pauza" : "") + "</size>";
        }

        /// <summary>Dopisuje prostokaty zegara i legendy (piksele ekranu).</summary>
        public void GetScreenRects(List<Rect> into)
        {
            if (clockText == null) return;
            into.Add(ScreenRect(clockText.rectTransform));
            into.Add(ScreenRect(legendBg));
            if (noticeRect != null) into.Add(ScreenRect(noticeRect));
        }

        Rect ScreenRect(RectTransform rt)
        {
            rt.GetWorldCorners(corners);
            return Rect.MinMaxRect(corners[0].x, corners[0].y, corners[2].x, corners[2].y);
        }
    }
}
