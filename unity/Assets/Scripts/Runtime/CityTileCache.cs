using System.Collections.Generic;

namespace BusReplay
{
    /// <summary>Counts reservations and delayed GPU disposal; invalidated jobs cannot resurrect a tile.</summary>
    public class CityTileCache
    {
        class Entry { public long Token,Texture,Geometry;public bool Reserved,Released; }
        readonly Dictionary<string,Entry> entries=new Dictionary<string,Entry>();
        readonly List<Entry> retired=new List<Entry>();
        readonly long textureLimit,geometryLimit;
        readonly int countLimit;
        long sequence;
        public long TextureBytes {get;private set;}
        public long GeometryBytes {get;private set;}
        public int Count {get;private set;}
        public CityTileCache(long textures,long geometry,int count) {textureLimit=textures;geometryLimit=geometry;countLimit=count;}
        public long Request(string key)
        {
            if(entries.TryGetValue(key,out var old)&&old.Reserved) {old.Released=true;retired.Add(old);}
            var entry=new Entry{Token=++sequence};entries[key]=entry;return entry.Token;
        }
        public bool IsCurrent(string key,long token) => entries.TryGetValue(key,out var e)&&e.Token==token&&!e.Released;
        public bool TryReserve(string key,long token,long texture,long geometry,string replacing=null)
        {
            int replaced=replacing!=null&&entries.TryGetValue(replacing,out var previous)&&previous.Reserved&&!previous.Released?1:0;
            if(!IsCurrent(key,token)||texture<0||geometry<0||Count-replaced>=countLimit||TextureBytes+texture>textureLimit||GeometryBytes+geometry>geometryLimit) return false;
            var e=entries[key];if(e.Reserved) return false;
            e.Reserved=true;e.Texture=texture;e.Geometry=geometry;
            TextureBytes+=texture;GeometryBytes+=geometry;Count++;return true;
        }
        public void Release(string key,long token)
        {
            if(entries.TryGetValue(key,out var e)&&e.Token==token)
            {entries.Remove(key);e.Released=true;if(e.Reserved) retired.Add(e);}
        }
        public void CollectReleased()
        {
            foreach(var e in retired) {TextureBytes-=e.Texture;GeometryBytes-=e.Geometry;Count--;}
            retired.Clear();
        }
    }
}
