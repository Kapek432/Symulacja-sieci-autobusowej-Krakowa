// Edit Mode, after importing MsipLodComparisonControls.cs into Assets/LocalMsipProbe.
if(UnityEditor.EditorApplication.isPlaying)throw new System.Exception("Stop Play before setup");
var active=UnityEditor.SceneManagement.EditorSceneManager.GetActiveScene();
if(active.isDirty)throw new System.Exception("Preserve unsaved scene first");
string folder="Assets/LocalMsipProbe/LodComparison";
if(UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>(folder+"/MsipLodComparison.unity")!=null)
    throw new System.Exception("Preserve the existing comparison before rebuilding");
if(!UnityEditor.AssetDatabase.IsValidFolder(folder))UnityEditor.AssetDatabase.CreateFolder("Assets/LocalMsipProbe","LodComparison");
var scene=UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,UnityEditor.SceneManagement.NewSceneMode.Single);
string data=System.IO.Path.GetFullPath(Application.dataPath+"/../../data/msip_mesh_probe/comparison");
string[] names={"high","medium","low"};
var roots=new GameObject[names.Length];var labels=new string[names.Length];var reports=new System.Collections.Generic.List<object>();
for(int variant=0;variant<names.Length;variant++)
{
    string name=names[variant],assets=folder+"/"+name;
    if(!UnityEditor.AssetDatabase.IsValidFolder(assets))UnityEditor.AssetDatabase.CreateFolder(folder,name);
    var manifest=Newtonsoft.Json.Linq.JObject.Parse(System.IO.File.ReadAllText(data+"/"+name+"/manifest.json"));
    var root=new GameObject("MSIP "+name);roots[variant]=root;
    int triangles=0,tiles=0;long textureBytes=0,meshBytes=0,pixels=0;
    foreach(var entry in manifest["tiles"])
    {
        string stem="tile_"+(string)entry["resource"];
        var bytes=System.IO.File.ReadAllBytes(data+"/"+name+"/"+(string)entry["file"]);
        int count=System.BitConverter.ToInt32(bytes,0);
        var positions=new Vector3[count];var uv=new Vector2[count];var indices=new int[count];
        for(int i=0;i<count;i++)
        {
            int p=4+12*i,u=4+12*count+8*i;
            positions[i]=new Vector3(System.BitConverter.ToSingle(bytes,p),System.BitConverter.ToSingle(bytes,p+4),System.BitConverter.ToSingle(bytes,p+8));
            uv[i]=new Vector2(System.BitConverter.ToSingle(bytes,u),1-System.BitConverter.ToSingle(bytes,u+4));
            indices[i]=i%3==1?i+1:i%3==2?i-1:i;
        }
        var mesh=new Mesh();mesh.name=stem;mesh.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;
        mesh.vertices=positions;mesh.uv=uv;mesh.triangles=indices;mesh.RecalculateNormals();mesh.RecalculateBounds();
        UnityEditor.AssetDatabase.CreateAsset(mesh,assets+"/"+stem+".asset");
        string texturePath=assets+"/"+stem+".jpg";
        System.IO.File.Copy(data+"/"+name+"/"+(string)entry["texture"],texturePath,false);
        UnityEditor.AssetDatabase.ImportAsset(texturePath,UnityEditor.ImportAssetOptions.ForceSynchronousImport);
        var importer=(UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(texturePath);
        importer.wrapMode=TextureWrapMode.Clamp;importer.mipmapEnabled=true;importer.maxTextureSize=4096;
        importer.textureCompression=UnityEditor.TextureImporterCompression.Compressed;importer.compressionQuality=50;importer.SaveAndReimport();
        var texture=UnityEditor.AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath);
        var material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));material.name=stem;material.SetTexture("_BaseMap",texture);material.SetFloat("_Cull",0);
        UnityEditor.AssetDatabase.CreateAsset(material,assets+"/"+stem+".mat");
        var go=new GameObject(stem);go.transform.SetParent(root.transform,false);
        go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterial=material;
        triangles+=count/3;tiles++;pixels+=(long)texture.width*texture.height;
        textureBytes+=UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(texture);
        meshBytes+=UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(mesh);
    }
    labels[variant]=name+" | "+triangles+" tris";
    reports.Add(new{variant=name,source_lod_up=(int)(manifest["lod_up"]??new Newtonsoft.Json.Linq.JValue(0)),tiles,triangles,
        texture_object_bytes=textureBytes,mesh_object_bytes=meshBytes,texture_pixels=pixels,clip_rect=manifest["clip_rect_xz"]});
    root.SetActive(false);
}
var cameraObject=new GameObject("Main Camera");cameraObject.tag="MainCamera";
var camera=cameraObject.AddComponent<Camera>();camera.nearClipPlane=.15f;camera.farClipPlane=2500;camera.fieldOfView=60;
camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.48f,.66f,.83f);cameraObject.AddComponent<AudioListener>();
var light=new GameObject("Directional Light").AddComponent<Light>();light.type=LightType.Directional;light.transform.rotation=Quaternion.Euler(50,-30,0);
var controls=new GameObject("LOD comparison controls").AddComponent<MsipLodComparisonControls>();
controls.ViewCamera=camera;controls.Variants=roots;controls.Labels=labels;controls.Select(1);controls.SetView(false);
UnityEditor.AssetDatabase.SaveAssets();UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene,folder+"/MsipLodComparison.unity");
System.IO.File.WriteAllText(data+"/unity_resources.json",Newtonsoft.Json.JsonConvert.SerializeObject(new{scene=scene.path,unity=Application.unityVersion,
    note="Per-variant mesh and texture object sizes; comparison scene keeps all variants resident for instant switching",variants=reports},Newtonsoft.Json.Formatting.Indented));
return reports;
