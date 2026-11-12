using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace BusReplay
{
    /// <summary>Budżetowany front drzewa MSIP; przodkowie pozostają rezerwą dla niepełnych zestawów dzieci.</summary>
    public sealed class MsipTreePolicy
    {
        [Serializable] public sealed class Node
        {
            public string key;
            public string[] children;
            public float[] rect;
            public float refine_height;
        }
        public sealed class Selection
        {
            public readonly HashSet<string> Wanted=new HashSet<string>();
            public readonly HashSet<string> Refined=new HashSet<string>();
            public readonly List<string> Priority=new List<string>();
        }
        readonly Dictionary<string,Node> nodes;
        readonly string[] roots;
        readonly IReadOnlyDictionary<string,MsipGroupPolicy.Cost> costs;
        public MsipTreePolicy(Node[] source,string[] rootKeys,IReadOnlyDictionary<string,MsipGroupPolicy.Cost> assetCosts)
        {
            if(source==null||source.Length==0||rootKeys==null||rootKeys.Length==0)throw Invalid();
            nodes=new Dictionary<string,Node>();costs=assetCosts;roots=(string[])rootKeys.Clone();
            foreach(var n in source)
            {
                if(n==null||string.IsNullOrEmpty(n.key)||nodes.ContainsKey(n.key)||!costs.ContainsKey(n.key)||
                   n.children==null||n.rect==null||n.rect.Length!=4||n.rect.Any(v=>!float.IsFinite(v))||
                   n.rect[0]>=n.rect[2]||n.rect[1]>=n.rect[3]||!float.IsFinite(n.refine_height)||n.refine_height<0||
                   (n.children.Length>0&&n.refine_height==0))throw Invalid();
                nodes.Add(n.key,n);
            }
            var parents=new HashSet<string>();
            foreach(var n in source)foreach(string child in n.children)
                if(child==null||!nodes.ContainsKey(child)||!parents.Add(child))throw Invalid();
            var rootSet=new HashSet<string>(roots);
            if(rootSet.Count!=roots.Length||roots.Any(k=>k==null||!nodes.ContainsKey(k)||parents.Contains(k)))throw Invalid();
            var visited=new HashSet<string>();var active=new HashSet<string>();
            foreach(string key in roots)ValidateBranch(key,visited,active);
            // Niedostępne węzły oraz cykle poza korzeniami również są błędem manifestu.
            if(visited.Count!=nodes.Count)throw Invalid();
        }
        static InvalidDataException Invalid()=>new InvalidDataException("Niepoprawna hierarchia MSIP");
        void ValidateBranch(string key,HashSet<string> visited,HashSet<string> active)
        {
            if(!active.Add(key))throw Invalid();
            foreach(string child in nodes[key].children)ValidateBranch(child,visited,active);
            active.Remove(key);visited.Add(key);
        }
        public static float Distance(Node node,float x,float z)
        {
            float dx=Math.Max(Math.Max(node.rect[0]-x,0),x-node.rect[2]);
            float dz=Math.Max(Math.Max(node.rect[1]-z,0),z-node.rect[3]);
            return (float)Math.Sqrt(dx*dx+dz*dz);
        }
        /// <summary>Dopuszcza całe rodzeństwa; rezerwacje odwołanych odczytów nadal zajmują budżet.</summary>
        public Selection Plan(float x,float z,float height,Func<Node,bool> intersects,ISet<string> failed,
            long textureLimit,long geometryLimit,int countLimit,IEnumerable<string> pending=null)
        {
            var result=new Selection();var used=new HashSet<string>(roots);
            if(pending!=null)used.UnionWith(pending);
            long texture=0,geometry=0;
            foreach(string key in used){texture+=costs[key].Texture;geometry+=costs[key].Geometry;}
            var queue=new List<Node>();
            foreach(string key in roots.OrderBy(k=>Distance(nodes[k],x,z)).ThenBy(k=>k,StringComparer.Ordinal))
            {result.Wanted.Add(key);result.Priority.Add(key);queue.Add(nodes[key]);}
            while(queue.Count>0)
            {
                queue.Sort((a,b)=>
                {
                    int d=Distance(a,x,z).CompareTo(Distance(b,x,z));if(d!=0)return d;
                    // Oba prostokąty mogą obejmować kamerę. Lokalny region ma pierwszeństwo
                    // przed szerokim regionem, którego obwiednia obejmuje także dziury w modelu.
                    double areaA=((double)a.rect[2]-a.rect[0])*((double)a.rect[3]-a.rect[1]);
                    double areaB=((double)b.rect[2]-b.rect[0])*((double)b.rect[3]-b.rect[1]);
                    int area=areaA.CompareTo(areaB);return area!=0?area:StringComparer.Ordinal.Compare(a.key,b.key);
                });
                var node=queue[0];queue.RemoveAt(0);
                if(node.children.Length==0||height>=node.refine_height||Distance(node,x,z)>Math.Max(0,height)+350||
                    !intersects(node)||node.children.Any(failed.Contains))continue;
                var additional=node.children.Where(k=>!used.Contains(k)).ToArray();
                long addTexture=additional.Sum(k=>costs[k].Texture),addGeometry=additional.Sum(k=>costs[k].Geometry);
                if(texture+addTexture>textureLimit||geometry+addGeometry>geometryLimit||used.Count+additional.Length>countLimit)continue;
                texture+=addTexture;geometry+=addGeometry;used.UnionWith(additional);result.Refined.Add(node.key);
                foreach(string child in node.children)
                {
                    if(result.Wanted.Add(child))result.Priority.Add(child);
                    queue.Add(nodes[child]);
                }
            }
            return result;
        }
        public IEnumerable<string> Visible(Selection selection,ISet<string> ready)
        {
            foreach(string key in roots)foreach(string visible in VisibleBranch(key,selection,ready))yield return visible;
        }
        IEnumerable<string> VisibleBranch(string key,Selection selection,ISet<string> ready)
        {
            var node=nodes[key];
            if(selection.Refined.Contains(key)&&MsipGroupPolicy.DetailReady(node.children,ready))
            {foreach(string child in node.children)foreach(string visible in VisibleBranch(child,selection,ready))yield return visible;}
            else if(ready.Contains(key))yield return key;
        }
    }
}
