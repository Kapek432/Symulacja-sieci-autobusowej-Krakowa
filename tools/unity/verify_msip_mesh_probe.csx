// Execute after the timed sample. Compare the same road coordinates with the existing NMT.
var controls=UnityEngine.Object.FindFirstObjectByType<MsipMeshProbeControls>();
string path=UnityEngine.Application.dataPath+"/StreamingAssets/data/city_krakow/city.json";
var manifest=BusReplay.Core.CityManifest.Parse(System.IO.File.ReadAllText(path));
string root=System.IO.Path.GetDirectoryName(path);
if(manifest.Generation!=null)root=System.IO.Path.Combine(root,manifest.Generation);
var surfaces=new System.Collections.Generic.Dictionary<string,BusReplay.Core.TerrainSurface>();
var records=new System.Collections.Generic.List<object>();var deltas=new System.Collections.Generic.List<float>();
controls.Alignment.SetActive(true);
foreach(var line in controls.Alignment.GetComponentsInChildren<UnityEngine.LineRenderer>())
{
    var positions=new UnityEngine.Vector3[line.positionCount];line.GetPositions(positions);
    for(int i=1;i<positions.Length;i++)
    {
        int count=UnityEngine.Mathf.Max(1,UnityEngine.Mathf.CeilToInt(UnityEngine.Vector3.Distance(positions[i-1],positions[i])/10));
        for(int j=0;j<count;j++)
        {
            var p=UnityEngine.Vector3.Lerp(positions[i-1],positions[i],(float)j/count);
            UnityEngine.RaycastHit hit;
            if(!UnityEngine.Physics.Raycast(new UnityEngine.Vector3(p.x,500,p.z),UnityEngine.Vector3.down,out hit,1000))continue;
            foreach(var tile in manifest.Tiles)
            {
                if(!tile.Bounds.Contains(new UnityEngine.Vector2(p.x,p.z)))continue;
                BusReplay.Core.TerrainSurface surface;
                if(!surfaces.TryGetValue(tile.Id,out surface))surfaces[tile.Id]=surface=manifest.LoadSurface(root,tile,0);
                float y;if(!surface.TryHeight(p.x,p.z,out y))break;
                float delta=hit.point.y-y;deltas.Add(delta);
                records.Add(new{x=p.x,z=p.z,mesh_y_m=hit.point.y,nmt_y_m=y,delta_m=delta});break;
            }
        }
    }
}
deltas.Sort();
string digest;using(var sha=System.Security.Cryptography.SHA256.Create())digest=System.BitConverter.ToString(sha.ComputeHash(System.IO.File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant();
var report=new{nmt_manifest=path,nmt_sha=digest,nmt_vertical_datum=manifest.VerticalDatum,
    msip_vertical_datum="gravity_related_height, no named vertical CRS in service",height_correction_m=0,
    samples=records.Count,median_mesh_minus_nmt_m=deltas.Count>0?deltas[deltas.Count/2]:0,
    min_mesh_minus_nmt_m=deltas.Count>0?deltas[0]:0,max_mesh_minus_nmt_m=deltas.Count>0?deltas[deltas.Count-1]:0,points=records};
string output=UnityEngine.Application.dataPath+"/../Logs/msip_mesh_probe_2026-11-12/alignment.json";
System.IO.File.WriteAllText(output,Newtonsoft.Json.JsonConvert.SerializeObject(report,Newtonsoft.Json.Formatting.Indented));
return report;
