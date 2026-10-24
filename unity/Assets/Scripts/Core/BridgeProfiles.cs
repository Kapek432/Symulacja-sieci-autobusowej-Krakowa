using System;
using System.Collections.Generic;
using Newtonsoft.Json;
using UnityEngine;

namespace BusReplay.Core
{
    /// <summary>Approximate decks are tied to a route segment, never a blanket XY height override.</summary>
    public class BridgeProfiles
    {
        public class Profile
        {
            [JsonProperty("segment_id")] public string SegmentId;
            [JsonProperty("routes")] public string[] Routes;
            [JsonProperty("points")] public float[][] Points;
            [JsonProperty("tolerance_m")] public float Tolerance=12;
            [JsonIgnore] public Rect Bounds;
        }
        [JsonProperty("schema_version")] public int SchemaVersion;
        [JsonProperty("height_origin_m")] public float HeightOrigin;
        [JsonProperty("profiles")] public Profile[] Profiles;
        NetworkData network;
        readonly Dictionary<string,List<Profile>> bySegment=new Dictionary<string,List<Profile>>(StringComparer.Ordinal);
        readonly Dictionary<string,List<string>> byRoute=new Dictionary<string,List<string>>(StringComparer.Ordinal);
        readonly Dictionary<string,Rect> segmentBounds=new Dictionary<string,Rect>(StringComparer.Ordinal);
        public int LastProfileSegmentTests {get;private set;}
        static bool Inside(Rect bounds,float x,float z)=>x>=bounds.xMin&&x<=bounds.xMax&&z>=bounds.yMin&&z<=bounds.yMax;
        readonly Dictionary<string,List<(NetworkSegment Segment,string Id)>> routeSegments=new Dictionary<string,List<(NetworkSegment,string)>>(StringComparer.Ordinal);
        public void BindNetwork(NetworkData value)
        {
            network=value;routeSegments.Clear();
            if(value==null) return;
            foreach(var segment in value.Segments)
            {
                string id=segment.FromStop+">"+segment.ToStop;
                foreach(string route in segment.Routes)
                {
                    if(!routeSegments.TryGetValue(route,out var list))routeSegments[route]=list=new List<(NetworkSegment,string)>();
                    list.Add((segment,id));
                }
            }
        }
        public static BridgeProfiles Parse(string json)
        {
            try
            {
                var result=JsonConvert.DeserializeObject<BridgeProfiles>(json);
                if(result==null||result.SchemaVersion!=1||!float.IsFinite(result.HeightOrigin)||result.Profiles==null)
                    throw new ReplayDataException("Niepoprawne profile mostow");
                foreach(var p in result.Profiles)
                {
                    if(string.IsNullOrEmpty(p.SegmentId)||p.Routes==null||p.Points==null||p.Points.Length<2||!float.IsFinite(p.Tolerance)||p.Tolerance<=0||p.Tolerance>50)
                        throw new ReplayDataException("Niepoprawny profil mostu");
                    foreach(var xyz in p.Points) if(xyz==null||xyz.Length!=3||!Array.TrueForAll(xyz,float.IsFinite))
                        throw new ReplayDataException("Niepoprawne punkty mostu");
                    float minX=float.PositiveInfinity,minZ=float.PositiveInfinity,maxX=float.NegativeInfinity,maxZ=float.NegativeInfinity;
                    foreach(var xyz in p.Points){minX=Mathf.Min(minX,xyz[0]);minZ=Mathf.Min(minZ,xyz[1]);maxX=Mathf.Max(maxX,xyz[0]);maxZ=Mathf.Max(maxZ,xyz[1]);}
                    float margin=p.Tolerance+.001f;
                    p.Bounds=Rect.MinMaxRect(minX-margin,minZ-margin,maxX+margin,maxZ+margin);
                    if(result.segmentBounds.TryGetValue(p.SegmentId,out var before))
                        result.segmentBounds[p.SegmentId]=Rect.MinMaxRect(Mathf.Min(before.xMin,p.Bounds.xMin),Mathf.Min(before.yMin,p.Bounds.yMin),Mathf.Max(before.xMax,p.Bounds.xMax),Mathf.Max(before.yMax,p.Bounds.yMax));
                    else result.segmentBounds[p.SegmentId]=p.Bounds;
                    if(!result.bySegment.TryGetValue(p.SegmentId,out var segment))result.bySegment[p.SegmentId]=segment=new List<Profile>();
                    segment.Add(p);
                    foreach(string route in p.Routes)
                    {
                        if(string.IsNullOrEmpty(route))throw new ReplayDataException("Niepoprawna linia profilu mostu");
                        if(!result.byRoute.TryGetValue(route,out var list))result.byRoute[route]=list=new List<string>();
                        if(!list.Contains(p.SegmentId))list.Add(p.SegmentId);
                    }
                }
                return result;
            }
            catch(JsonException ex) {throw new ReplayDataException(ex.Message);}
        }
        /// <summary>Independent sampling counters and lookup maps over immutable parsed profiles.</summary>
        public BridgeProfiles SnapshotForSampling()
        {
            var copy=new BridgeProfiles{SchemaVersion=SchemaVersion,HeightOrigin=HeightOrigin,Profiles=Profiles};
            foreach(var p in bySegment) copy.bySegment.Add(p.Key,p.Value);
            foreach(var p in segmentBounds) copy.segmentBounds.Add(p.Key,p.Value);
            return copy;
        }

        public bool TryHeight(string segmentId,float x,float z,out float y)
        {
            y=0;LastProfileSegmentTests=0;float best=float.PositiveInfinity;bool found=false;
            if(!segmentBounds.TryGetValue(segmentId,out var bounds)||!Inside(bounds,x,z))return false;
            if(!bySegment.TryGetValue(segmentId,out var candidates))return false;
            foreach(var p in candidates)
            {
                if(!Inside(p.Bounds,x,z))continue;
                for(int i=0;i+1<p.Points.Length;i++)
                {
                    LastProfileSegmentTests++;var a=p.Points[i];var b=p.Points[i+1];
                    float d=Distance(new Vector2(x,z),new Vector2(a[0],a[1]),new Vector2(b[0],b[1]),out float f);
                    if(d<=p.Tolerance&&d<best) {best=d;y=Mathf.Lerp(a[2],b[2],f)-HeightOrigin;found=true;}
                }
            }
            return found;
        }
        public bool TryRouteHeight(string routeId,float x,float z,out float y)
        {
            y=0;if(network==null||routeId==null||!byRoute.TryGetValue(routeId,out var candidates)) return false;
            bool near=false;
            foreach(string segmentId in candidates) if(TryHeight(segmentId,x,z,out _)) {near=true;break;}
            if(!near) return false;
            string bestId=null;float best=float.PositiveInfinity;bool ambiguous=false;
            if(!routeSegments.TryGetValue(routeId,out var segments))return false;
            foreach(var entry in segments)
            {
                var seg=entry.Segment;string id=entry.Id;
                for(int i=0;i+1<seg.Points.Length;i++)
                {
                    float d=Distance(new Vector2(x,z),seg.Points[i],seg.Points[i+1],out _);
                    if(d<best-.5f) {best=d;bestId=id;ambiguous=false;}
                    else if(Mathf.Abs(d-best)<=.5f&&id!=bestId) ambiguous=true;
                }
            }
            return !ambiguous&&bestId!=null&&TryHeight(bestId,x,z,out y);
        }
        static float Distance(Vector2 p,Vector2 a,Vector2 b,out float fraction)
        {
            var d=b-a;fraction=d.sqrMagnitude>1e-8f?Mathf.Clamp01(Vector2.Dot(p-a,d)/d.sqrMagnitude):0;
            return Vector2.Distance(p,a+d*fraction);
        }
    }
}
