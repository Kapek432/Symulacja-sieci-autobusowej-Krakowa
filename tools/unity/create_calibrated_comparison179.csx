if(UnityEditor.EditorApplication.isPlaying)throw new System.Exception("Najpierw zakoncz Play");
if(UnityEngine.SceneManagement.SceneManager.GetActiveScene().isDirty)throw new System.Exception("Aktywna scena ma niezapisane zmiany");
string path="Assets/Scenes/BusReplayComparison179Calibrated.unity";
if(UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(path)!=null)throw new System.Exception("Scena juz istnieje");
if(!UnityEditor.AssetDatabase.CopyAsset("Assets/Scenes/BusReplayComparison179.unity",path))throw new System.Exception("Kopia sceny nie powiodla sie");
var scene=UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path);
var app=UnityEngine.Object.FindFirstObjectByType<BusReplay.ReplayApp>();
app.networkFile="des_179_fit_20261027/network.json";
app.positionsFile="des_179_fit_20261027/obs_179.jsonl";
app.comparisonFile="des_179_fit_20261027/2026-10-26_179_fit_20261027_simpy_s0_replay_179.jsonl";
app.scenarios=new[]{new BusReplay.ReplayApp.ScenarioChoice{name="DES po ponownym dopasowaniu",file=app.comparisonFile,description="Parametry z pięciu dni kalibracyjnych w październiku. Każdy kurs zaczyna się najwcześniej o godzinie rozkładowej."}};
app.busDisplayScale=2;
UnityEditor.EditorUtility.SetDirty(app);
UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
var scenes=new System.Collections.Generic.List<UnityEditor.EditorBuildSettingsScene>(UnityEditor.EditorBuildSettings.scenes);
if(!scenes.Exists(s=>s.path==path)){scenes.Add(new UnityEditor.EditorBuildSettingsScene(path,true));UnityEditor.EditorBuildSettings.scenes=scenes.ToArray();}
return new {scene=path,app.networkFile,app.positionsFile,app.comparisonFile};
