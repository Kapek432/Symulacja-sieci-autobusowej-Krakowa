using System;
using System.Collections.Generic;
using System.Linq;
using BusReplay.Core;
using UnityEngine;

namespace BusReplay
{
    /// <summary>Kadry wyznaczane z sieci sceny, bez zapisanych na sztywno współrzędnych.</summary>
    public static class ReplayCameraPresets
    {
        public sealed class Preset
        {
            public string Label;
            public Vector2 Focus;
            public float Height;
        }

        public static Preset[] Build(NetworkData net, Rect mapBounds)
        {
            var result = new List<Preset> { Frame("Miasto", mapBounds) };
            var segments = net.Segments ?? Array.Empty<NetworkSegment>();
            string route = segments.Any(s => Array.IndexOf(s.Routes ?? Array.Empty<string>(), "179") >= 0)
                ? "179" : segments.SelectMany(s => s.Routes ?? Array.Empty<string>()).Distinct().SingleOrDefaultSafe();
            if (route == "libertow") result.Add(LibertowFrame(net));
            else if (route != null)
            {
                var points = SelectedRouteOverlay.RoutePairs(net, route);
                if (points.Length > 0)
                {
                    Vector2 min = points[0], max = min;
                    foreach (var point in points) { min = Vector2.Min(min, point); max = Vector2.Max(max, point); }
                    var label = route == "S6-AGH-ARENA" ? "Cała trasa" : "Linia " + route;
                    result.Add(Frame(label, Rect.MinMaxRect(min.x, min.y, max.x, max.y)));
                }
            }
            var stops = net.Stops ?? Array.Empty<NetworkStop>();
            if (route == "S6-AGH-ARENA")
            {
                Place(result, stops, "Miasteczko AGH", "Miasteczko Studenckie AGH");
                Place(result, stops, "Arena", "TAURON Arena Kraków Al. Pokoju");
            }
            else if (route == "libertow")
            {
                Place(result, stops, "Borek Fałęcki", "Borek Fałęcki");
                Place(result, stops, "Libertów", "Libertów Szkoła");
                Place(result, stops, "Korabniki", "Skawina Korabniki");
                Place(result, stops, "Maki P+R", "Czerwone Maki P+R");
            }
            else Place(result, stops, "Jubilat", "Jubilat");
            // Konkretna pętla 179, a nie dowolny przystanek o podobnej nazwie.
            if (route == "179") Place(result, stops, "Pętla", "Kurdwanów P+R");
            return result.ToArray();
        }

        public static Preset LibertowFrame(NetworkData net)
        {
            if (net.Segments == null || !net.Segments.Any(s => Array.IndexOf(s.Routes ?? Array.Empty<string>(), "libertow") >= 0)) return null;
            var bounds = net.Bbox;
            // Trasa ma sporą rozpiętość z północy na południe. Przesunięcie kadru
            // zostawia miejsce na panel u dołu i odsłania południowy fragment trasy.
            return new Preset { Label = "Cała trasa", Focus = bounds.center - Vector2.up * bounds.height * .33f,
                Height = Mathf.Max(bounds.width, bounds.height) * 1.12f };
        }

        static string SingleOrDefaultSafe(this IEnumerable<string> values)
        {
            var first = values.Take(2).ToArray();
            return first.Length == 1 ? first[0] : null;
        }

        static Preset Frame(string label, Rect bounds) => new Preset {
            Label = label, Focus = bounds.center,
            Height = Mathf.Clamp(Mathf.Max(bounds.width, bounds.height) * .85f, 650, CameraRig.MaxHeight)
        };

        static void Place(List<Preset> into, NetworkStop[] stops, string label, string name)
        {
            var matches = stops.Where(s => string.Equals(s.Name, name, StringComparison.OrdinalIgnoreCase)).ToArray();
            if (matches.Length == 0) return;
            var center = Vector2.zero;
            foreach (var stop in matches) center += stop.Pos;
            into.Add(new Preset { Label = label, Focus = center / matches.Length, Height = 850 });
        }
    }
}
