using System.Collections.Generic;
using NUnit.Framework;

namespace BusReplay.Tests
{
    public class MsipGroupPolicyTests
    {
        [Test] public void Detail_requires_the_entire_replacing_set()
        {
            var ready=new HashSet<string>{"a"};
            Assert.IsFalse(MsipGroupPolicy.DetailReady(new[]{"a","b"},ready));
            ready.Add("b");Assert.IsTrue(MsipGroupPolicy.DetailReady(new[]{"a","b"},ready));
            Assert.IsFalse(MsipGroupPolicy.DetailReady(new string[0],ready));
        }
        [Test] public void Pending_replacement_keeps_coarse_and_late_results_do_not_enable_an_unwanted_group()
        {
            var ready=new HashSet<string>{"coarse","a"};
            CollectionAssert.AreEquivalent(new[]{"coarse"},MsipGroupPolicy.Visible(true,true,"coarse",new[]{"a","b"},ready));
            ready.Add("b");
            CollectionAssert.AreEquivalent(new[]{"a","b"},MsipGroupPolicy.Visible(true,true,"coarse",new[]{"a","b"},ready));
            Assert.IsEmpty(MsipGroupPolicy.Visible(false,true,"coarse",new[]{"a","b"},ready));
            CollectionAssert.AreEquivalent(new[]{"coarse"},MsipGroupPolicy.Visible(true,false,"coarse",new[]{"a","b"},ready));
        }
        [Test] public void Budget_denial_retains_coarse_and_stale_reservation_cannot_reappear()
        {
            var cache=new CityTileCache(100,100,8);
            long a=cache.Request("coarse"),b=cache.Request("fine");
            Assert.IsTrue(cache.TryReserve("coarse",a,60,20));
            Assert.IsFalse(cache.TryReserve("fine",b,60,20));
            cache.Release("fine",b);Assert.IsFalse(cache.IsCurrent("fine",b));
            cache.Release("coarse",a);cache.CollectReleased();
            Assert.AreEqual(0,cache.TextureBytes);Assert.AreEqual(0,cache.Count);
        }
        [Test] public void Whole_group_admission_reclaims_detail_when_a_new_coarse_group_is_needed()
        {
            var cost=new Dictionary<string,MsipGroupPolicy.Cost>{
                {"A",new MsipGroupPolicy.Cost(10,10)},{"B",new MsipGroupPolicy.Cost(40,10)},
                {"a1",new MsipGroupPolicy.Cost(30,10)},{"a2",new MsipGroupPolicy.Cost(30,10)}};
            var requests=new[]{new MsipGroupPolicy.DetailRequest("A",new[]{"a1","a2"})};
            CollectionAssert.AreEquivalent(new[]{"A"},MsipGroupPolicy.Admit(requests,new[]{"A"},cost,100,100,10));
            Assert.IsEmpty(MsipGroupPolicy.Admit(requests,new[]{"A","B"},cost,100,100,10));
        }
    }
}
