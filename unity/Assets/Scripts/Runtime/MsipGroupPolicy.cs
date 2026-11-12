using System.Collections.Generic;

namespace BusReplay
{
    /// <summary>Atomowy wybór natywnego LOD: zastąpienie dopiero po gotowości wszystkich potomków.</summary>
    public static class MsipGroupPolicy
    {
        public sealed class Cost
        {
            public readonly long Texture,Geometry;
            public Cost(long texture,long geometry){Texture=texture;Geometry=geometry;}
        }
        public sealed class DetailRequest
        {
            public readonly string Id;public readonly string[] Keys;
            public DetailRequest(string id,string[] keys){Id=id;Keys=keys;}
        }
        /// <summary>Rezerwuje całe zestawy detalu po uwzględnieniu wszystkich wymaganych modeli dalszych.</summary>
        public static HashSet<string> Admit(IEnumerable<DetailRequest> ordered,IEnumerable<string> mandatory,
            IReadOnlyDictionary<string,Cost> costs,long textureLimit,long geometryLimit,int countLimit)
        {
            var used=new HashSet<string>(mandatory);var selected=new HashSet<string>();long texture=0,geometry=0;
            foreach(string key in used){texture+=costs[key].Texture;geometry+=costs[key].Geometry;}
            foreach(var group in ordered)
            {
                long addTexture=0,addGeometry=0;var additional=new HashSet<string>(group.Keys);additional.ExceptWith(used);
                foreach(string key in additional){addTexture+=costs[key].Texture;addGeometry+=costs[key].Geometry;}
                if(texture+addTexture>textureLimit||geometry+addGeometry>geometryLimit||used.Count+additional.Count>countLimit)continue;
                used.UnionWith(additional);texture+=addTexture;geometry+=addGeometry;selected.Add(group.Id);
            }
            return selected;
        }
        public static bool DetailReady(string[] detail,ISet<string> ready)
        {
            if(detail==null||detail.Length==0)return false;
            foreach(string key in detail)if(!ready.Contains(key))return false;
            return true;
        }
        public static IEnumerable<string> Visible(bool wanted,bool detailed,string coarse,string[] detail,ISet<string> ready)
        {
            if(!wanted)yield break;
            if(detailed&&DetailReady(detail,ready)){foreach(string key in detail)yield return key;}
            else if(ready.Contains(coarse))yield return coarse;
        }
    }
}
