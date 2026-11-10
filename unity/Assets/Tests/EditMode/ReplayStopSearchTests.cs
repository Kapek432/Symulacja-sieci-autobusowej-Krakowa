using System.Linq;
using BusReplay.Core;
using NUnit.Framework;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace BusReplay.Tests
{
    public sealed class ReplayStopSearchTests
    {
        [Test]
        public void Search_folds_diacritics_and_selects_the_requested_platform_on_the_next_page()
        {
            var root = new GameObject("Wyszukiwarka testowa");
            try
            {
                var camera = root.AddComponent<Camera>();
                var rig = root.AddComponent<CameraRig>();
                var canvas = HudView.CreateCanvas(root.transform, "Test canvas", 0);
                var stops = Enumerable.Range(1, 7).Select(id => new NetworkStop
                {
                    StopId = id.ToString(),
                    Name = "Łąkowa",
                    Pos = new Vector2(id * 10, 50)
                }).ToArray();
                var search = root.AddComponent<ReplayStopSearch>();
                search.Init(canvas, stops, camera, rig, 430);
                var input = root.GetComponentInChildren<TMP_InputField>();
                var results = canvas.transform.Find("Wyniki wyszukiwania");
                input.text = "  LAKO ";
                Assert.That(results.Find("Wynik 1").GetComponentInChildren<TMP_Text>().text,
                    Is.EqualTo("ID 1 | Łąkowa"));
                results.Find("Następna strona").GetComponent<Button>().onClick.Invoke();
                Assert.That(results.Find("Wynik 1").GetComponentInChildren<TMP_Text>().text,
                    Is.EqualTo("ID 7 | Łąkowa"));
                results.Find("Wynik 1").GetComponent<Button>().onClick.Invoke();
                Assert.That(rig.focus, Is.EqualTo(stops[6].Pos));
                Assert.That(rig.height, Is.EqualTo(300));
                Assert.IsFalse(results.gameObject.activeSelf);
                Assert.That(input.text, Is.EqualTo("Łąkowa"));
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }
    }
}
