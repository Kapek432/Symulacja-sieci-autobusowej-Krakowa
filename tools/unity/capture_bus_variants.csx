// Execute as a method body through Unity MCP execute_code, outside Play mode.
// Temporary additive scenes preserve the user's open scene and are never saved.
if (Application.isPlaying)
    throw new InvalidOperationException("Zatrzymaj Play przed wykonaniem zrzutow modeli");
var originalScene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var outputs = new System.Collections.Generic.List<string>();
for (int panel = 0; panel < 2; panel++)
{
    var preview = UnityEditor.SceneManagement.EditorSceneManager.NewScene(
        UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,
        UnityEditor.SceneManagement.NewSceneMode.Additive);
    UnityEngine.SceneManagement.SceneManager.SetActiveScene(preview);
    RenderTexture target = null;
    Texture2D capture = null;
    var previousTarget = RenderTexture.active;
    try
    {
        bool far = panel == 1;
        string[] names = { "KrakowStandardBus", "KrakowArticulatedBus" };
        for (int i = 0; i < names.Length; i++)
        {
            var prefab = Resources.Load<GameObject>("CityModels/" + names[i]);
            var model = (GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(prefab, preview);
            var view = model.GetComponent<BusReplay.BusView>();
            view.SetDisplayScale(1);
            view.SetZoomScale(far ? 30 : 1);
            view.Apply(new BusReplay.Core.TrackSample {
                Visible = true, Pos = new Vector2((i == 0 ? -1 : 1) * (far ? 200 : 5), 0),
                RouteId = "124", DelayS = 180
            });
            view.SetHighlighted(far && i == 0);
            foreach (var child in model.GetComponentsInChildren<Transform>(true))
                child.gameObject.layer = 31;
        }
        var camera = new GameObject("Bus variants capture").AddComponent<Camera>();
        camera.cullingMask = 1 << 31;
        camera.transform.position = far ? new Vector3(0, 1000, 0) : new Vector3(24, 24, 30);
        camera.transform.LookAt(Vector3.zero, far ? Vector3.forward : Vector3.up);
        camera.orthographic = true;
        // Keep both models below the detail threshold even with the project's LOD bias.
        camera.orthographicSize = far ? 1000 * Mathf.Max(1, QualitySettings.lodBias / 2) : 12;
        camera.farClipPlane = 2000;
        camera.clearFlags = CameraClearFlags.SolidColor;
        camera.backgroundColor = new Color(.86f, .9f, .93f);
        int width = far ? 1200 : 1600, height = far ? 800 : 1000;
        target = new RenderTexture(width, height, 24);
        camera.targetTexture = target;
        camera.Render();
        RenderTexture.active = target;
        capture = new Texture2D(width, height, TextureFormat.RGB24, false);
        capture.ReadPixels(new Rect(0, 0, width, height), 0, 0);
        capture.Apply();
        string path = System.IO.Path.GetFullPath(System.IO.Path.Combine(Application.dataPath,
            "../../docs/images/bus_variants" + (far ? "_far" : "") + "_2026-11-04.png"));
        System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(path));
        System.IO.File.WriteAllBytes(path, capture.EncodeToPNG());
        outputs.Add(path);
        camera.targetTexture = null;
    }
    finally
    {
        RenderTexture.active = previousTarget;
        if (capture != null) UnityEngine.Object.DestroyImmediate(capture);
        if (target != null) UnityEngine.Object.DestroyImmediate(target);
        UnityEngine.SceneManagement.SceneManager.SetActiveScene(originalScene);
        UnityEditor.SceneManagement.EditorSceneManager.CloseScene(preview, true);
    }
}
return outputs;
