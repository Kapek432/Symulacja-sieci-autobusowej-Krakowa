using NUnit.Framework;

namespace BusReplay.Tests
{
    public class CityBenchmarkTests
    {
        [Test] public void FramePercentilesUseAllSamples()
        {
            var values=new float[]{40,10,30,20};
            Assert.AreEqual(25,CityBenchmark.Percentile(values,.5),.0001);
            Assert.AreEqual(38.5,CityBenchmark.Percentile(values,.95),.0001);
        }
    }
}
