using TMPro;
using UnityEngine;

namespace BusReplay
{
    /// <summary>Maly, nieblokujacy komunikat u gory ekranu; replay dziala dalej (w odroznieniu od ErrorOverlay).</summary>
    public static class NoticeOverlay
    {
        public static void Show(string msg)
        {
            var existing = GameObject.Find("NoticeOverlay");
            if (existing != null) Object.Destroy(existing);
            var canvas = HudView.CreateCanvas(null, "NoticeOverlay", 900);
            var text = HudView.MakeText(canvas.transform, "Text", 20, TextAlignmentOptions.Top);
            text.text = msg;
            text.color = new Color(1f, .85f, .25f);
            var rt = text.rectTransform;
            rt.anchorMin = new Vector2(.25f, 1);
            rt.anchorMax = new Vector2(.75f, 1);
            rt.pivot = new Vector2(.5f, 1);
            rt.anchoredPosition = new Vector2(0, -12);
            rt.sizeDelta = new Vector2(0, 90);
        }
    }
}
