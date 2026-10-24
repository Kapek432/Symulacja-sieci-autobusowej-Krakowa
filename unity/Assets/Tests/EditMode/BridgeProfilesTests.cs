using BusReplay.Core;
using NUnit.Framework;

namespace BusReplay.Tests
{
    public class BridgeProfilesTests
    {
        static BridgeProfiles BoundProfiles()
        {
            var p=BridgeProfiles.Parse("{\"schema_version\":1,\"height_origin_m\":200,\"profiles\":["+
                "{\"segment_id\":\"a>b\",\"routes\":[\"179\"],\"points\":[[0,0,220],[100,0,240]]}]}");
            p.BindNetwork(new NetworkData{Segments=new[]{Segment("a","b",0),Segment("c","d",100)}});
            return p;
        }
        static NetworkSegment Segment(string from,string to,float z)=>new NetworkSegment {
            FromStop=from,ToStop=to,Routes=new[]{"179"},
            Points=new[]{new UnityEngine.Vector2(0,z),new UnityEngine.Vector2(100,z)}};

        [Test] public void WarmBridgeRouteQueriesDoNotAllocateSegmentIdentifiers()
        {
            var p=BoundProfiles();
            for(int i=0;i<10;i++)p.TryRouteHeight("179",50,0,out _);
            System.GC.Collect();
            long before=UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong();bool valid=true;float y=0;
            for(int i=0;i<10000;i++)valid&=p.TryRouteHeight("179",50,0,out y);
            long allocated=UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong()-before;
            Assert.IsTrue(valid);Assert.AreEqual(30,y,.001f);
            Assert.AreEqual(0,allocated,"Bridge sampling must not repeatedly concatenate segment identifiers");
        }
        [Test] public void RebindingRouteDiscardsPreviousBridgeSegmentIdentity()
        {
            var p=BoundProfiles();Assert.IsTrue(p.TryRouteHeight("179",50,0,out _));
            p.BindNetwork(new NetworkData{Segments=new[]{Segment("c","d",0)}});
            Assert.IsFalse(p.TryRouteHeight("179",50,0,out _));
            p.BindNetwork(null);Assert.IsFalse(p.TryRouteHeight("179",50,0,out _));
        }
        [Test] public void CoincidentDifferentSegmentsStillRejectAmbiguousBridgeHeight()
        {
            var p=BoundProfiles();
            p.BindNetwork(new NetworkData{Segments=new[]{Segment("a","b",0),Segment("c","d",0)}});
            Assert.IsFalse(p.TryRouteHeight("179",50,0,out _));
        }

        [Test] public void FarQueriesRejectProfilesBeforeWalkingTheirSegments()
        {
            var p=BridgeProfiles.Parse("{\"schema_version\":1,\"height_origin_m\":200,\"profiles\":["+
                "{\"segment_id\":\"a>b\",\"routes\":[\"179\"],\"tolerance_m\":12,\"points\":[[0,0,220],[100,0,240]]}]}");
            Assert.IsFalse(p.TryHeight("a>b",100000,100000,out _));Assert.AreEqual(0,p.LastProfileSegmentTests);
            Assert.IsTrue(p.TryHeight("a>b",50,12,out float height));Assert.AreEqual(30,height,.001);
            Assert.AreEqual(1,p.LastProfileSegmentTests);
        }
        [Test] public void SegmentBoundsIncludeAllProfilesRegardlessOfRouteLabels()
        {
            var p=BridgeProfiles.Parse("{\"schema_version\":1,\"height_origin_m\":200,\"profiles\":["+
                "{\"segment_id\":\"a>b\",\"routes\":[\"179\"],\"points\":[[0,0,220],[100,0,220]]},"+
                "{\"segment_id\":\"a>b\",\"routes\":[\"194\"],\"points\":[[1000,0,240],[1100,0,240]]}]}");
            p.BindNetwork(new NetworkData{Segments=new[]{new NetworkSegment{FromStop="a",ToStop="b",Routes=new[]{"179"},Points=new[]{new UnityEngine.Vector2(0,0),new UnityEngine.Vector2(1100,0)}}}});
            Assert.IsTrue(p.TryRouteHeight("179",1050,0,out float height));Assert.AreEqual(40,height,.001);
        }
        [Test] public void LowerCrossingRouteKeepsGroundHeight()
        {
            var profiles=BridgeProfiles.Parse("{\"schema_version\":1,\"height_origin_m\":200,\"profiles\":["+
                "{\"segment_id\":\"a>b\",\"routes\":[\"179\"],\"tolerance_m\":12,\"points\":[[0,0,220],[100,0,240]]}]}");
            Assert.IsTrue(profiles.TryHeight("a>b",50,0,out float y));Assert.AreEqual(30,y,.001);
            Assert.IsFalse(profiles.TryHeight("c>d",50,0,out _));
            Assert.IsFalse(profiles.TryRouteHeight("144",50,0,out _));
        }
    }
}
