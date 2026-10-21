using BusReplay.Core;
using NUnit.Framework;

namespace BusReplay.Tests
{
    public class BridgeProfilesTests
    {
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
