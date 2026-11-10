using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using BusReplay.Core;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace BusReplay
{
    /// <summary>Wyszukuje słupki w sieci sceny i ustawia na nich kamerę.</summary>
    public sealed class ReplayStopSearch : MonoBehaviour
    {
        const int PageSize = 6;
        const float Width = 390;
        const float RowHeight = 36;
        static readonly Color PanelColor = new Color(.035f, .045f, .065f, .97f);
        static readonly Color ButtonColor = new Color(.18f, .22f, .28f);
        readonly Button[] buttons = new Button[PageSize];
        readonly TMP_Text[] labels = new TMP_Text[PageSize];
        readonly Vector3[] corners = new Vector3[4];
        (NetworkStop Stop, string Name)[] index;
        NetworkStop[] matches = Array.Empty<NetworkStop>();
        CameraRig rig;
        Camera cameraView;
        RectTransform canvasRect, field, results;
        TMP_InputField input;
        Button previous, next;
        TMP_Text pageLabel, marker;
        NetworkStop selectedStop;
        int page;

        public bool IsEditing => input != null && input.isFocused;

        public void Init(Canvas canvas, NetworkStop[] stops, Camera camera, CameraRig cameraRig, float left)
        {
            rig = cameraRig;
            cameraView = camera;
            canvasRect = (RectTransform)canvas.transform;
            index = (stops ?? Array.Empty<NetworkStop>()).Select(stop => (Stop: stop, Name: Normalize(stop.Name)))
                .OrderBy(item => item.Name, StringComparer.Ordinal)
                .ThenBy(item => item.Stop.StopId, StringComparer.Ordinal)
                .ToArray();

            var fieldObject = TMP_DefaultControls.CreateInputField(new TMP_DefaultControls.Resources());
            fieldObject.name = "Szukaj przystanku";
            fieldObject.transform.SetParent(canvasRect, false);
            field = (RectTransform)fieldObject.transform;
            Place(field, left, -128, Width, 48);
            fieldObject.GetComponent<Image>().color = PanelColor;
            input = fieldObject.GetComponent<TMP_InputField>();
            input.interactable = rig != null;
            input.characterLimit = 96;
            input.textComponent.fontSize = 24;
            input.textComponent.color = Color.white;
            input.textComponent.richText = false;
            var placeholder = (TMP_Text)input.placeholder;
            placeholder.text = "Szukaj przystanku";
            placeholder.fontSize = 24;
            placeholder.color = new Color(.76f, .83f, .89f);
            input.onSelect.AddListener(Search);
            input.onValueChanged.AddListener(Search);
            input.onSubmit.AddListener(_ => Select(0));

            results = MakePanel(canvasRect, "Wyniki wyszukiwania", PanelColor);
            Place(results, left, -180, Width, 40);
            for (int i = 0; i < PageSize; i++)
            {
                int row = i;
                buttons[i] = MakeButton(results, "Wynik " + (i + 1), 6, -4 - i * RowHeight,
                    Width - 12, () => Select(row), out labels[i]);
                labels[i].alignment = TextAlignmentOptions.MidlineLeft;
                labels[i].margin = new Vector4(8, 0, 8, 0);
                labels[i].textWrappingMode = TextWrappingModes.NoWrap;
                labels[i].overflowMode = TextOverflowModes.Ellipsis;
            }

            previous = MakeButton(results, "Poprzednia strona", 6, -4, 40,
                () => { page--; Render(); }, out var previousLabel);
            previousLabel.text = "<";
            next = MakeButton(results, "Następna strona", Width - 46, -4, 40,
                () => { page++; Render(); }, out var nextLabel);
            nextLabel.text = ">";
            pageLabel = HudView.MakeText(results, "Strona wyników", 21, TextAlignmentOptions.Center);
            results.gameObject.SetActive(false);

            var pin = MakePanel(canvasRect, "Znaleziony przystanek", new Color(.03f, .32f, .36f, .98f));
            pin.GetComponent<Image>().raycastTarget = false;
            pin.sizeDelta = new Vector2(360, 42);
            var tip = MakePanel(pin, "Pozycja słupka", new Color(.45f, 1f, .92f));
            tip.GetComponent<Image>().raycastTarget = false;
            tip.anchorMin = tip.anchorMax = new Vector2(.5f, 0);
            tip.anchoredPosition = new Vector2(0, -2);
            tip.sizeDelta = new Vector2(10, 10);
            tip.localRotation = Quaternion.Euler(0, 0, 45);
            marker = HudView.MakeText(pin, "Nazwa słupka", 21, TextAlignmentOptions.Center);
            marker.rectTransform.anchorMin = Vector2.zero;
            marker.rectTransform.anchorMax = Vector2.one;
            marker.rectTransform.offsetMin = new Vector2(8, 0);
            marker.rectTransform.offsetMax = new Vector2(-8, 0);
            marker.textWrappingMode = TextWrappingModes.NoWrap;
            marker.overflowMode = TextOverflowModes.Ellipsis;
            marker.richText = false;
            pin.gameObject.SetActive(false);
        }

        static string Normalize(string text)
        {
            var result = new StringBuilder();
            foreach (char c in (text ?? "").Normalize(NormalizationForm.FormD))
            {
                if (CharUnicodeInfo.GetUnicodeCategory(c) == UnicodeCategory.NonSpacingMark) continue;
                if (char.IsWhiteSpace(c))
                {
                    if (result.Length > 0 && result[result.Length - 1] != ' ') result.Append(' ');
                }
                else result.Append(c == 'ł' || c == 'Ł' ? 'l' : char.ToLowerInvariant(c));
            }
            return result.ToString().TrimEnd();
        }

        void Search(string query)
        {
            string term = Normalize(query);
            matches = term.Length == 0 ? Array.Empty<NetworkStop>() : index
                .Where(item => item.Name.Contains(term) || item.Stop.StopId == term)
                .OrderBy(item => item.Name == term || item.Stop.StopId == term ? 0
                    : item.Name.StartsWith(term, StringComparison.Ordinal) ? 1 : 2)
                .Select(item => item.Stop).ToArray();
            page = 0;
            Render();
        }

        void Render()
        {
            results.gameObject.SetActive(true);
            int count = Mathf.Min(PageSize, matches.Length - page * PageSize);
            for (int i = 0; i < PageSize; i++)
            {
                buttons[i].gameObject.SetActive(i < count);
                if (i < count) labels[i].text = Label(matches[page * PageSize + i]);
            }
            int pages = (matches.Length + PageSize - 1) / PageSize;
            bool navigation = pages > 1;
            previous.gameObject.SetActive(navigation);
            next.gameObject.SetActive(navigation);
            previous.interactable = page > 0;
            next.interactable = page + 1 < pages;
            float footerY = -4 - count * RowHeight;
            Place((RectTransform)previous.transform, 6, footerY, 40, RowHeight - 2);
            Place((RectTransform)next.transform, Width - 46, footerY, 40, RowHeight - 2);
            Place(pageLabel.rectTransform, 50, footerY, Width - 100, RowHeight - 2);
            pageLabel.gameObject.SetActive(navigation || count == 0);
            pageLabel.text = navigation ? $"{page + 1} / {pages}"
                : string.IsNullOrWhiteSpace(input.text) ? "Wpisz nazwę lub ID słupka" : "Brak wyników";
            results.sizeDelta = new Vector2(Width, 8 + RowHeight * (count + (navigation || count == 0 ? 1 : 0)));
        }

        void Select(int row)
        {
            int match = page * PageSize + row;
            if (!results.gameObject.activeSelf || match >= matches.Length) return;
            selectedStop = matches[match];
            rig.SetView(selectedStop.Pos, 300);
            input.SetTextWithoutNotify(selectedStop.Name);
            marker.text = Label(selectedStop);
            Close();
        }

        void Close()
        {
            input.DeactivateInputField();
            results.gameObject.SetActive(false);
        }

        void LateUpdate()
        {
            if (results.gameObject.activeSelf)
            {
                var mouse = Mouse.current;
                if (Keyboard.current?.escapeKey.wasPressedThisFrame == true ||
                    (mouse != null && mouse.leftButton.wasPressedThisFrame &&
                     !RectTransformUtility.RectangleContainsScreenPoint(field, mouse.position.ReadValue()) &&
                     !RectTransformUtility.RectangleContainsScreenPoint(results, mouse.position.ReadValue())))
                    Close();
            }

            if (selectedStop == null) return;
            var pos = selectedStop.Pos;
            TerrainSurface.TryGround(rig.Surface, pos.x, pos.y, out float height);
            var screen = cameraView.WorldToScreenPoint(new Vector3(pos.x, height, pos.y));
            var pin = (RectTransform)marker.transform.parent;
            bool visible = screen.z > 0 && cameraView.pixelRect.Contains(new Vector2(screen.x, screen.y));
            pin.gameObject.SetActive(visible);
            if (visible && RectTransformUtility.ScreenPointToLocalPointInRectangle(canvasRect, screen, null, out var local))
                pin.anchoredPosition = local + Vector2.up * 23;
        }

        public void GetScreenRects(List<Rect> into)
        {
            AddScreenRect(field, into);
            if (results.gameObject.activeSelf) AddScreenRect(results, into);
        }

        void AddScreenRect(RectTransform rect, List<Rect> into)
        {
            rect.GetWorldCorners(corners);
            into.Add(Rect.MinMaxRect(corners[0].x, corners[0].y, corners[2].x, corners[2].y));
        }

        static string Label(NetworkStop stop) => $"ID {stop.StopId} | {stop.Name}";

        static RectTransform MakePanel(Transform parent, string name, Color color)
        {
            var image = new GameObject(name).AddComponent<Image>();
            image.transform.SetParent(parent, false);
            image.color = color;
            return image.rectTransform;
        }

        static Button MakeButton(Transform parent, string name, float x, float y, float width,
            UnityEngine.Events.UnityAction click, out TMP_Text label)
        {
            var rect = MakePanel(parent, name, ButtonColor);
            Place(rect, x, y, width, RowHeight - 2);
            var button = rect.gameObject.AddComponent<Button>();
            button.targetGraphic = rect.GetComponent<Image>();
            button.navigation = new Navigation { mode = Navigation.Mode.None };
            button.onClick.AddListener(click);
            label = HudView.MakeText(rect, "Etykieta", 21, TextAlignmentOptions.Center);
            label.richText = false;
            label.rectTransform.anchorMin = Vector2.zero;
            label.rectTransform.anchorMax = Vector2.one;
            label.rectTransform.offsetMin = label.rectTransform.offsetMax = Vector2.zero;
            return button;
        }

        static void Place(RectTransform rect, float x, float y, float width, float height)
        {
            rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0, 1);
            rect.anchoredPosition = new Vector2(x, y);
            rect.sizeDelta = new Vector2(width, height);
        }
    }
}
