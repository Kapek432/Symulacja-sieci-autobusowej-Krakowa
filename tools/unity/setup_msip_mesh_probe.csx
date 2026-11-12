// Execute in Edit Mode after copying MsipMeshProbeControls.cs into Assets/LocalMsipProbe.
if(UnityEditor.EditorApplication.isPlaying) throw new System.Exception("Stop Play before setup");
var active=UnityEditor.SceneManagement.EditorSceneManager.GetActiveScene();
if(active.isDirty) throw new System.Exception("Preserve unsaved scene before setup");
string folder="Assets/LocalMsipProbe";
string data=System.IO.Path.GetFullPath(UnityEngine.Application.dataPath+"/../../data/msip_mesh_probe/export");
var manifest=Newtonsoft.Json.Linq.JObject.Parse(System.IO.File.ReadAllText(data+"/manifest.json"));
if(UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>(folder+"/MsipMeshProbe.unity")!=null)
    throw new System.Exception("Probe already exists; preserve it before rebuilding");
var scene=UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,UnityEditor.SceneManagement.NewSceneMode.Single);
var root=new UnityEngine.GameObject("MSIP Krakow 2023 - local mesh");
int vertices=0;
foreach(var entry in manifest["tiles"])
{
    string stem="tile_"+(string)entry["resource"];
    var bytes=System.IO.File.ReadAllBytes(data+"/"+(string)entry["file"]);
    int count=System.BitConverter.ToInt32(bytes,0);
    var positions=new UnityEngine.Vector3[count];var uv=new UnityEngine.Vector2[count];var indices=new int[count];
    for(int i=0;i<count;i++)
    {
        int p=4+12*i,u=4+12*count+8*i;
        positions[i]=new UnityEngine.Vector3(System.BitConverter.ToSingle(bytes,p),System.BitConverter.ToSingle(bytes,p+4),System.BitConverter.ToSingle(bytes,p+8));
        // I3S ma początek obrazu u góry; tekstura importowana przez Unity u dołu.
        uv[i]=new UnityEngine.Vector2(System.BitConverter.ToSingle(bytes,u),1-System.BitConverter.ToSingle(bytes,u+4));
        // Zamiana osi (lon,lat,H) na (x,H,z) odwraca orientację układu.
        indices[i]=i%3==1?i+1:i%3==2?i-1:i;
    }
    var mesh=new UnityEngine.Mesh();mesh.name=stem;mesh.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;
    mesh.vertices=positions;mesh.uv=uv;mesh.triangles=indices;mesh.RecalculateNormals();mesh.RecalculateBounds();
    UnityEditor.AssetDatabase.CreateAsset(mesh,folder+"/"+stem+".asset");
    string texturePath=folder+"/"+stem+".jpg";
    System.IO.File.Copy(data+"/"+(string)entry["texture"],texturePath,false);
    UnityEditor.AssetDatabase.ImportAsset(texturePath,UnityEditor.ImportAssetOptions.ForceSynchronousImport);
    var importer=(UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(texturePath);
    importer.wrapMode=UnityEngine.TextureWrapMode.Clamp;importer.mipmapEnabled=true;importer.maxTextureSize=4096;importer.SaveAndReimport();
    var mat=new UnityEngine.Material(UnityEngine.Shader.Find("Universal Render Pipeline/Unlit"));mat.name=stem;
    mat.SetTexture("_BaseMap",UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture2D>(texturePath));mat.SetFloat("_Cull",0);
    UnityEditor.AssetDatabase.CreateAsset(mat,folder+"/"+stem+".mat");
    var go=new UnityEngine.GameObject(stem);go.transform.SetParent(root.transform,false);
    go.AddComponent<UnityEngine.MeshFilter>().sharedMesh=mesh;go.AddComponent<UnityEngine.MeshRenderer>().sharedMaterial=mat;
    go.AddComponent<UnityEngine.MeshCollider>().sharedMesh=mesh;vertices+=count;
}
var camGo=new UnityEngine.GameObject("Main Camera");camGo.tag="MainCamera";
var cam=camGo.AddComponent<UnityEngine.Camera>();cam.nearClipPlane=.15f;cam.farClipPlane=2500;cam.fieldOfView=60;
cam.clearFlags=UnityEngine.CameraClearFlags.SolidColor;cam.backgroundColor=new UnityEngine.Color(.48f,.66f,.83f);
camGo.AddComponent<UnityEngine.AudioListener>();
var light=new UnityEngine.GameObject("Directional Light").AddComponent<UnityEngine.Light>();light.type=UnityEngine.LightType.Directional;light.transform.rotation=UnityEngine.Quaternion.Euler(50,-30,0);
var controls=new UnityEngine.GameObject("Probe controls").AddComponent<MsipMeshProbeControls>();controls.ViewCamera=cam;
double lat=(double)manifest["center"][1],lon=(double)manifest["center"][0];
controls.Center=new UnityEngine.Vector3((float)((lon-19.9373)*System.Math.PI/180*6371000*System.Math.Cos(50.0617*System.Math.PI/180)),0,(float)((lat-50.0617)*System.Math.PI/180*6371000));
UnityEngine.Physics.SyncTransforms();
controls.Alignment=new UnityEngine.GameObject("GTFS 179 - horizontal alignment, sampled mesh height");controls.Alignment.SetActive(false);
var net=Newtonsoft.Json.Linq.JObject.Parse(System.IO.File.ReadAllText(UnityEngine.Application.dataPath+"/StreamingAssets/data/network.json"));
int segments=0;
foreach(var edge in net["segments"])
{
    if(!System.Linq.Enumerable.Any(edge["routes"],r=>(string)r=="179"))continue;
    var points=(Newtonsoft.Json.Linq.JArray)edge["points"];var line=new System.Collections.Generic.List<UnityEngine.Vector3>();
    for(int j=0;j<points.Count;j+=2)
    {
        float x=(float)points[j],z=(float)points[j+1];
        if(UnityEngine.Vector2.Distance(new UnityEngine.Vector2(x,z),new UnityEngine.Vector2(controls.Center.x,controls.Center.z))>115)continue;
        line.Add(new UnityEngine.Vector3(x,MsipMeshProbeControls.Ground(x,z)+.35f,z));
    }
    if(line.Count<2)continue;
    var go=new UnityEngine.GameObject("GTFS179_"+segments++);go.transform.SetParent(controls.Alignment.transform,false);
    var renderer=go.AddComponent<UnityEngine.LineRenderer>();renderer.positionCount=line.Count;renderer.SetPositions(line.ToArray());renderer.widthMultiplier=.5f;
    var mat=new UnityEngine.Material(UnityEngine.Shader.Find("Universal Render Pipeline/Unlit"));mat.SetColor("_BaseColor",UnityEngine.Color.cyan);
    UnityEditor.AssetDatabase.CreateAsset(mat,folder+"/route_"+segments+".mat");renderer.sharedMaterial=mat;
}
UnityEngine.Physics.SyncTransforms();controls.SetView("aerial");
UnityEditor.AssetDatabase.SaveAssets();UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene,folder+"/MsipMeshProbe.unity");
return new{scene=scene.path,tiles=((Newtonsoft.Json.Linq.JArray)manifest["tiles"]).Count,vertices,triangles=vertices/3,route_segments=segments};
