using System;
using System.Collections.Generic;
using System.IO;
using NUnit.Framework;

namespace BusReplay.Tests
{
    public class MsipTreePolicyTests
    {
        static MsipTreePolicy.Node N(string key, params string[] children) => new MsipTreePolicy.Node
            {key=key, children=children, rect=new float[]{0,0,10,10}, refine_height=1000};
        static MsipTreePolicy.Node[] Tree() => new[]{N("r","a","b"),N("a","c","d"),N("b"),N("c"),N("d")};
        static Dictionary<string,MsipGroupPolicy.Cost> Costs()
        {
            var result=new Dictionary<string,MsipGroupPolicy.Cost>();
            foreach(var n in Tree())result[n.key]=new MsipGroupPolicy.Cost(10,10);
            result["pending"]=new MsipGroupPolicy.Cost(10,10);return result;
        }
        static MsipTreePolicy Policy(MsipTreePolicy.Node[] nodes=null) => new MsipTreePolicy(nodes??Tree(),new[]{"r"},Costs());
        [Test] public void Three_levels_replace_only_complete_sibling_sets()
        {
            var policy=Policy();var plan=policy.Plan(0,0,50,_=>true,new HashSet<string>(),100,100,20);
            CollectionAssert.AreEquivalent(new[]{"r","a","b","c","d"},plan.Wanted);
            var ready=new HashSet<string>{"r","a","c","d"};
            CollectionAssert.AreEquivalent(new[]{"r"},policy.Visible(plan,ready));
            ready.Add("b");ready.Remove("d");
            CollectionAssert.AreEquivalent(new[]{"a","b"},policy.Visible(plan,ready));
            ready.Add("d");CollectionAssert.AreEquivalent(new[]{"b","c","d"},policy.Visible(plan,ready));
        }
        [TestCase(29,100,20)] [TestCase(100,29,20)] [TestCase(100,100,2)]
        public void Budget_denies_entire_set_and_retains_root(long texture,long geometry,int count)
        {
            var plan=Policy().Plan(0,0,50,_=>true,new HashSet<string>(),texture,geometry,count);
            CollectionAssert.AreEquivalent(new[]{"r"},plan.Wanted);Assert.IsEmpty(plan.Refined);
        }
        [Test] public void Ancestors_and_canceled_pending_work_consume_the_budget()
        {
            var policy=Policy();var plan=policy.Plan(0,0,50,_=>true,new HashSet<string>(),40,100,20,new[]{"pending"});
            CollectionAssert.AreEquivalent(new[]{"r","a","b"},plan.Wanted);
            CollectionAssert.AreEquivalent(new[]{"r"},plan.Refined);
        }
        [Test] public void Failed_child_blocks_parent_but_other_sibling_can_still_refine()
        {
            var policy=Policy();var plan=policy.Plan(0,0,50,_=>true,new HashSet<string>{"d"},100,100,20);
            CollectionAssert.AreEquivalent(new[]{"r","a","b"},plan.Wanted);
            plan=policy.Plan(0,0,50,_=>true,new HashSet<string>{"b"},100,100,20);
            CollectionAssert.AreEquivalent(new[]{"r"},plan.Wanted);
        }
        [Test] public void Height_focus_or_frustum_change_returns_to_root()
        {
            var policy=Policy();var ready=new HashSet<string>{"r","a","b","c","d"};
            foreach(var plan in new[]{policy.Plan(0,0,1000,_=>true,new HashSet<string>(),100,100,20),
                policy.Plan(10000,0,50,_=>true,new HashSet<string>(),100,100,20),
                policy.Plan(0,0,50,_=>false,new HashSet<string>(),100,100,20)})
            {
                CollectionAssert.AreEquivalent(new[]{"r"},plan.Wanted);
                CollectionAssert.AreEquivalent(new[]{"r"},policy.Visible(plan,ready));
            }
        }
        [Test] public void Nearest_root_gets_detail_first_while_all_roots_remain_mandatory()
        {
            var nodes=new[]{N("r","a","b"),N("a"),N("b"),N("c","d","pending"),N("d"),N("pending")};
            nodes[3].rect=new float[]{100,0,110,10};
            var policy=new MsipTreePolicy(nodes,new[]{"c","r"},Costs());
            var plan=policy.Plan(0,0,50,_=>true,new HashSet<string>(),40,100,20);
            CollectionAssert.AreEquivalent(new[]{"r","c","a","b"},plan.Wanted);
        }
        [Test] public void Invalid_hierarchies_are_rejected_before_streaming()
        {
            Assert.Throws<InvalidDataException>(()=>Policy(new[]{N("r","absent")}));
            Assert.Throws<InvalidDataException>(()=>Policy(new[]{N("r","a"),N("a","r")}));
            Assert.Throws<InvalidDataException>(()=>new MsipTreePolicy(Tree(),new[]{"absent"},Costs()));
            var nodes=Tree();nodes[0].rect=new float[]{1,0,0,10};Assert.Throws<InvalidDataException>(()=>Policy(nodes));
            nodes=Tree();nodes[0].refine_height=float.NaN;Assert.Throws<InvalidDataException>(()=>Policy(nodes));
            nodes=Tree();nodes[0].refine_height=-1;Assert.Throws<InvalidDataException>(()=>Policy(nodes));
            Assert.Throws<InvalidDataException>(()=>new MsipTreePolicy(Tree(),new string[0],Costs()));
        }
        [Test] public void Overlapping_regions_prioritize_the_local_region_at_equal_distance()
        {
            var wide=N("a-wide","w1","w2");wide.rect=new float[]{-100,-100,100,100};
            var local=N("z-local","s1","s2");
            var nodes=new[]{wide,local,N("w1"),N("w2"),N("s1"),N("s2")};
            var costs=new Dictionary<string,MsipGroupPolicy.Cost>();
            foreach(var node in nodes)costs[node.key]=new MsipGroupPolicy.Cost(1,1);
            var policy=new MsipTreePolicy(nodes,new[]{wide.key,local.key},costs);
            var plan=policy.Plan(5,5,50,_=>true,new HashSet<string>(),4,4,4);
            CollectionAssert.AreEquivalent(new[]{local.key},plan.Refined);
            CollectionAssert.AreEquivalent(new[]{wide.key,local.key,"s1","s2"},plan.Wanted);
        }
    }
}
