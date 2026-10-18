using BusReplay.Core;
using NUnit.Framework;

namespace BusReplay.Tests
{
    public class PlaybackClockTests
    {
        [Test] public void Clock_advances_with_speed()
        {
            var c = new PlaybackClock(0, 1800, 10);
            c.Advance(1f);
            Assert.AreEqual(10d, c.T, 1e-9);
        }

        [Test] public void Clock_wraps()
        {
            var c = new PlaybackClock(0, 1800, 10);
            c.Advance(181f);
            Assert.AreEqual(10d, c.T, 1e-6);
        }

        [Test] public void Local_hms() =>
            Assert.AreEqual("07:30:00", PlaybackClock.LocalHms(1791955800, 27000 - 1791955800d));

        [Test] public void Pause_preserves_selected_speed_and_resume_continues()
        {
            var clock = new PlaybackClock(100, 200, 60);
            clock.Paused = true;
            clock.Advance(1);
            Assert.AreEqual(100, clock.T);
            Assert.AreEqual(60, clock.Speed);
            clock.Paused = false;
            clock.Advance(1);
            Assert.AreEqual(160, clock.T);
        }

        [Test] public void Seek_clamps_and_moves_backwards_while_paused()
        {
            var clock = new PlaybackClock(100, 200, 10);
            clock.Paused = true;
            clock.Seek(175d);
            Assert.AreEqual(175, clock.T);
            clock.Seek(120d);
            Assert.AreEqual(120, clock.T);
            clock.Seek(-1d);
            Assert.AreEqual(100, clock.T);
            clock.Seek(201d);
            Assert.AreEqual(200, clock.T);
        }

        [Test] public void Normalized_seek_retains_epoch_precision()
        {
            var clock = new PlaybackClock(1791955800, 1791957600);
            clock.SeekNormalized(.25d);
            Assert.AreEqual(1791956250d, clock.T, 1e-6);
        }

        [Test] public void Restart_preserves_pause_and_speed()
        {
            var clock = new PlaybackClock(100, 200, 60);
            clock.Paused = true;
            clock.Seek(150d);
            clock.Restart();
            clock.Advance(1);
            Assert.AreEqual(100, clock.T);
            Assert.AreEqual(60, clock.Speed);
        }

        [Test] public void Single_instant_never_advances()
        {
            var clock = new PlaybackClock(100, 100, 60);
            clock.Advance(1000);
            Assert.AreEqual(100, clock.T);
        }

        [Test] public void Exact_end_is_visible_before_looping()
        {
            var clock = new PlaybackClock(100, 200, 10);
            clock.Advance(10);
            Assert.AreEqual(200, clock.T);
            clock.Advance(.5f);
            Assert.AreEqual(105, clock.T);
        }

        [Test] public void Clock_rejects_invalid_ranges_and_speed()
        {
            Assert.Throws<System.ArgumentOutOfRangeException>(() => new PlaybackClock(2, 1));
            Assert.Throws<System.ArgumentOutOfRangeException>(() => new PlaybackClock(double.NaN, 1));
            Assert.Throws<System.ArgumentOutOfRangeException>(() => new PlaybackClock(0, double.PositiveInfinity));
            var clock = new PlaybackClock(0, 10);
            Assert.Throws<System.ArgumentOutOfRangeException>(() => clock.Speed = -1);
            Assert.Throws<System.ArgumentOutOfRangeException>(() => clock.Speed = float.NaN);
            Assert.Throws<System.ArgumentOutOfRangeException>(() => clock.Advance(-1));
        }
    }
}
