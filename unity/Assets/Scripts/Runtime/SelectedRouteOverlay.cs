using System;
using System.Collections;
using System.Collections.Generic;
using BusReplay.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace BusReplay
{
    /// <summary>Jedna geometria całej wybranej linii, odbudowywana w porcjach po zmianie terenu.</summary>
    public sealed class SelectedRouteOverlay : MonoBehaviour
    {
        ReplayApp app;
        MeshFilter filter;
        MeshRenderer rendererView;
        Material material;
        Mesh mesh;
        Vector2[] pairs = Array.Empty<Vector2>();
        IEnumerator build;
        bool rebuildRequested;
        string route;
        public int RebuildCount { get; private set; }
        public bool Pending => build != null;
        public string Route => route;

        public static Vector2[] RoutePairs(NetworkData net, string route)
        {
            var result = new List<Vector2>();
            foreach (var segment in net.Segments ?? Array.Empty<NetworkSegment>())
            {
                if (Array.IndexOf(segment.Routes ?? Array.Empty<string>(), route) < 0) continue;
                var points = segment.Points ?? Array.Empty<Vector2>();
                for (int i = 1; i < points.Length; i++)
                {
                    if (points[i - 1] == points[i]) continue;
                    result.Add(points[i - 1]); result.Add(points[i]);
                }
            }
            return result.ToArray();
        }

        public void Init(ReplayApp replay)
        {
            app = replay;
            filter = gameObject.AddComponent<MeshFilter>();
            rendererView = gameObject.AddComponent<MeshRenderer>();
            rendererView.shadowCastingMode = ShadowCastingMode.Off;
            rendererView.receiveShadows = false;
            material = new Material(app.route) { name = "Wybrana linia", color = new Color(.05f, .9f, 1f) };
            rendererView.sharedMaterial = material;
            rendererView.enabled = false;
            if (app.Surface != null) app.Surface.Changed += SurfaceChanged;
        }

        public void SelectRoute(string next)
        {
            if (route == next) return;
            route = next;
            pairs = string.IsNullOrEmpty(next) ? Array.Empty<Vector2>() : RoutePairs(app.Network, next);
            (build as IDisposable)?.Dispose();
            rebuildRequested = false;
            build = pairs.Length == 0 ? null : Build();
            // Stara geometria nie może zostać przypisana do innej wybranej linii.
            if (rendererView != null) rendererView.enabled = false;
        }

        void SurfaceChanged(Rect changed)
        {
            for (int i = 0; i < pairs.Length; i += 2)
            {
                Vector2 min = Vector2.Min(pairs[i], pairs[i + 1]), max = Vector2.Max(pairs[i], pairs[i + 1]);
                if (changed.Overlaps(Rect.MinMaxRect(min.x - 8, min.y - 8, max.x + 8, max.y + 8)))
                {
                    // Seria zmian kafelków daje najwyżej jedną dodatkową budowę.
                    // Nie gaś linii i nie przerywaj stale tej samej rozpoczętej pracy.
                    if (build == null) build = Build(); else rebuildRequested = true;
                    break;
                }
            }
        }

        void Update()
        {
            if (build == null || build.MoveNext()) return;
            (build as IDisposable)?.Dispose();
            build = null;
            if (rebuildRequested) { rebuildRequested = false; build = Build(); }
        }

        bool Height(Vector2 point, out float height)
        {
            if (app.City?.Bridges != null && app.City.Bridges.TryRouteHeight(route, point.x, point.y, out height)) return true;
            return TerrainSurface.TryGround(app.Surface, point.x, point.y, out height);
        }

        IEnumerator Build()
        {
            var vertices = new List<Vector3>();
            var indices = new List<int>();
            int work = 0;
            for (int i = 0; i < pairs.Length; i += 2)
            {
                Vector2 a = pairs[i], b = pairs[i + 1];
                float spacing = app.Surface == null ? 20f : Mathf.Min(20f, app.Surface.SpacingAt(a.x, a.y), app.Surface.SpacingAt(b.x, b.y));
                int steps = Mathf.Max(1, Mathf.CeilToInt(Vector2.Distance(a, b) / Mathf.Max(1, spacing)));
                Vector2 side = new Vector2(-(b - a).y, (b - a).x).normalized * 7f;
                for (int k = 0; k < steps; k++)
                {
                    Vector2 p = Vector2.Lerp(a, b, (float)k / steps), q = Vector2.Lerp(a, b, (float)(k + 1) / steps);
                    Vector2 p0 = p - side, p1 = p + side, q0 = q - side, q1 = q + side;
                    if (Height(p0, out float y0) && Height(p1, out float y1) && Height(q0, out float y2) && Height(q1, out float y3))
                    {
                        int n = vertices.Count;
                        vertices.Add(new Vector3(p0.x, y0 + .8f, p0.y));
                        vertices.Add(new Vector3(p1.x, y1 + .8f, p1.y));
                        vertices.Add(new Vector3(q0.x, y2 + .8f, q0.y));
                        vertices.Add(new Vector3(q1.x, y3 + .8f, q1.y));
                        indices.Add(n); indices.Add(n + 1); indices.Add(n + 2);
                        indices.Add(n + 1); indices.Add(n + 3); indices.Add(n + 2);
                    }
                    // Nie próbkuj całej linii w jednej klatce, także po przełączeniu LOD terenu.
                    if (++work >= 32) { work = 0; yield return null; }
                }
            }
            var next = new CityMeshData { Vertices = vertices.ToArray(), Indices = indices.ToArray() }.Upload("Wybrana linia " + route);
            var previous = mesh;
            mesh = next; filter.sharedMesh = next;
            rendererView.enabled = indices.Count > 0; RebuildCount++;
            if (previous != null) DisposeObject(previous);
        }

        void OnDestroy()
        {
            if (app?.Surface != null) app.Surface.Changed -= SurfaceChanged;
            (build as IDisposable)?.Dispose();
            if (mesh != null) DisposeObject(mesh);
            if (material != null) DisposeObject(material);
        }

        static void DisposeObject(UnityEngine.Object value)
        {
            if (Application.isPlaying) Destroy(value); else DestroyImmediate(value);
        }
    }
}
