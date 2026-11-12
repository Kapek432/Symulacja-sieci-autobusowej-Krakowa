// Kopiowany do lokalnego Assets/LocalMsipProbe/Editor, uruchamiany wyłącznie w Edit Mode.
using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;

public static class MsipPackageBuilder
{
    static JObject source;
    static JArray entries;
    static string input,output,assets;
    static int index;
    static bool busy;
    static readonly List<AssetBundleBuild> builds=new List<AssetBundleBuild>();
    static readonly List<object> records=new List<object>();

    public static string StartBuild(string dataset="msip_179")
    {
        if(EditorApplication.isPlaying||busy)throw new InvalidOperationException("Builder wymaga wolnego Edit Mode");
        if(dataset!="msip_179"&&dataset!="msip_city")throw new ArgumentException("Nieznany zestaw MSIP");
        input=Path.GetFullPath(Application.dataPath+"/../../data/"+dataset+"/export");
        output=Path.GetFullPath(Application.streamingAssetsPath+"/data/"+dataset);
        assets="Assets/LocalMsipProbe/StreamAssets_"+dataset+"_"+Hash(input+"/manifest.json").Substring(0,12);
        if(File.Exists(output+"/msip.json"))throw new InvalidOperationException("Zachowaj istniejącą paczkę przed przebudową");
        if(!AssetDatabase.IsValidFolder(assets))AssetDatabase.CreateFolder("Assets/LocalMsipProbe",Path.GetFileName(assets));
        Directory.CreateDirectory(output+"/bundles");
        source=JObject.Parse(File.ReadAllText(input+"/manifest.json"));entries=(JArray)source["assets"];
        index=0;builds.Clear();records.Clear();busy=true;SaveStatus("importing",null);EditorApplication.update+=Tick;
        return "Importing "+entries.Count+" assets";
    }
    static void SaveStatus(string phase,string error)
    {
        File.WriteAllText(input+"/build_status.json",JsonConvert.SerializeObject(new{phase,index,total=entries.Count,error,utc=DateTime.UtcNow.ToString("O")}));
    }
    static void Tick()
    {
        try
        {
            if(index<entries.Count)
            {
                var slice=System.Diagnostics.Stopwatch.StartNew();
                // Krótkie serie ograniczają koszt wolnych ticków edytora w tle bez długiej blokady UI.
                for(int batch=0;index<entries.Count&&batch<8;batch++)
                {
                    Import((JObject)entries[index]);index++;
                    if(index%25==0)Debug.Log("MSIP: import "+index+"/"+entries.Count);
                    if(slice.ElapsedMilliseconds>=200)break;
                }
                SaveStatus("importing",null);
                return;
            }
            EditorApplication.update-=Tick;SaveStatus("building_bundles",null);AssetDatabase.SaveAssets();
            var result=BuildPipeline.BuildAssetBundles(output+"/bundles",builds.ToArray(),BuildAssetBundleOptions.ChunkBasedCompression|BuildAssetBundleOptions.StrictMode,EditorUserBuildSettings.activeBuildTarget);
            if(result==null)throw new InvalidOperationException("BuildAssetBundles zwrócił null");
            var final=new List<object>();
            foreach(JObject record in JArray.FromObject(records))
            {
                string file="bundles/"+(string)record["key"];
                record["file"]=file;record["bytes"]=new FileInfo(output+"/"+file).Length;record["sha256"]=Hash(output+"/"+file);final.Add(record);
            }
            File.WriteAllText(output+"/msip.json",JsonConvert.SerializeObject(new{schema_version=1,target=Application.platform.ToString(),
                attribution=(string)source["attribution"],assets=final,groups=source["groups"],nodes=source["nodes"],roots=source["roots"],origin=source["origin"],height_origin_m=source["height_origin_m"],route_lines=source["route_lines"],corridor_bounds=source["corridor_bounds"],network_sha256=source["network_sha256"]},Formatting.Indented));
            File.Copy(input+"/manifest.json",output+"/provenance.json",true);
            SaveStatus("complete",null);busy=false;Debug.Log("MSIP: gotowe "+output);
        }
        catch(Exception e){EditorApplication.update-=Tick;busy=false;SaveStatus("failed",e.ToString());Debug.LogException(e);}
    }
    static string Hash(string file)
    {
        using(var sha=SHA256.Create())using(var stream=File.OpenRead(file))return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant();
    }
    static void Import(JObject record)
    {
        string key=(string)record["key"],meshPath=assets+"/"+key+".asset",texturePath=assets+"/"+key+".jpg";
        string stampPath=assets+"/"+key+".source.json";
        if(Hash(input+"/"+(string)record["mesh_file"])!=(string)record["mesh_sha256"]||Hash(input+"/"+(string)record["texture_file"])!=(string)record["texture_sha256"])
            throw new InvalidDataException("Niepoprawne SHA źródeł "+key);
        Mesh mesh=AssetDatabase.LoadAssetAtPath<Mesh>(meshPath);
        if(mesh!=null&&(!File.Exists(stampPath)||(string)JObject.Parse(File.ReadAllText(stampPath))["mesh_sha256"]!=(string)record["mesh_sha256"]))
            throw new InvalidDataException("Nieudokumentowana lub nieaktualna siatka w cache "+key);
        if(File.Exists(texturePath)&&Hash(texturePath)!=(string)record["texture_sha256"])throw new InvalidDataException("Nieaktualna tekstura w cache "+key);
        if(mesh==null)
        {
            if(Hash(input+"/"+(string)record["mesh_file"])!=(string)record["mesh_sha256"])throw new InvalidDataException("Mesh SHA: "+key);
            byte[] data=File.ReadAllBytes(input+"/"+(string)record["mesh_file"]);int count=BitConverter.ToInt32(data,0);
            var positions=new Vector3[count];var uv=new Vector2[count];var indices=new int[count];
            for(int i=0;i<count;i++)
            {
                int p=4+12*i,u=4+12*count+8*i;
                positions[i]=new Vector3(BitConverter.ToSingle(data,p),BitConverter.ToSingle(data,p+4),BitConverter.ToSingle(data,p+8));
                uv[i]=new Vector2(BitConverter.ToSingle(data,u),1-BitConverter.ToSingle(data,u+4));indices[i]=i%3==1?i+1:i%3==2?i-1:i;
            }
            mesh=new Mesh{name=key,indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};mesh.vertices=positions;mesh.uv=uv;mesh.triangles=indices;
            mesh.RecalculateNormals();mesh.RecalculateBounds();mesh.UploadMeshData(true);AssetDatabase.CreateAsset(mesh,meshPath);
        }
        if(!File.Exists(texturePath))
        {
            if(Hash(input+"/"+(string)record["texture_file"])!=(string)record["texture_sha256"])throw new InvalidDataException("Texture SHA: "+key);
            File.Copy(input+"/"+(string)record["texture_file"],texturePath);
        }
        var importer=AssetImporter.GetAtPath(texturePath) as TextureImporter;
        if(importer==null)
        {
            AssetDatabase.ImportAsset(texturePath,ImportAssetOptions.ForceSynchronousImport);
            importer=(TextureImporter)AssetImporter.GetAtPath(texturePath);
        }
        if(importer.maxTextureSize!=4096||importer.isReadable||!importer.mipmapEnabled||importer.wrapMode!=TextureWrapMode.Clamp||importer.textureCompression!=TextureImporterCompression.Compressed)
        {
            importer.maxTextureSize=4096;importer.isReadable=false;importer.mipmapEnabled=true;importer.wrapMode=TextureWrapMode.Clamp;
            importer.textureCompression=TextureImporterCompression.Compressed;importer.compressionQuality=50;importer.SaveAndReimport();
        }
        var texture=AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath);
        File.WriteAllText(stampPath,JsonConvert.SerializeObject(new{mesh_sha256=(string)record["mesh_sha256"],texture_sha256=(string)record["texture_sha256"]}));
        records.Add(new{key,mesh=meshPath.ToLowerInvariant(),texture=texturePath.ToLowerInvariant(),
            texture_bytes=(long)(UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(texture)*1.15)+65536,
            mesh_bytes=(long)(UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(mesh)*1.15)+65536});
        builds.Add(new AssetBundleBuild{assetBundleName=key,assetNames=new[]{meshPath,texturePath}});
        // Przy tysiącach plików importer nie powinien przechowywać wszystkich obiektów w RAM.
        Resources.UnloadAsset(mesh);Resources.UnloadAsset(texture);
    }
}

// Parametry przed pierwszym importem unikają ponownej kompresji każdej nowej tekstury.
public sealed class MsipTextureImportSettings : AssetPostprocessor
{
    void OnPreprocessTexture()
    {
        if(!assetPath.StartsWith("Assets/LocalMsipProbe/StreamAssets_",StringComparison.Ordinal))return;
        var importer=(TextureImporter)assetImporter;
        importer.maxTextureSize=4096;importer.isReadable=false;importer.mipmapEnabled=true;
        importer.wrapMode=TextureWrapMode.Clamp;importer.textureCompression=TextureImporterCompression.Compressed;
        importer.compressionQuality=50;
    }
}
