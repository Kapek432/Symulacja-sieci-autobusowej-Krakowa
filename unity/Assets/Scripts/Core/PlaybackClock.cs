using System;
using System.Globalization;

namespace BusReplay.Core
{
    /// <summary>Zegar replayu; pauza i przewijanie nie zmieniaja predkosci.</summary>
    public class PlaybackClock
    {
        public double TMin { get; }
        public double TMax { get; }
        public double T { get; private set; }
        public bool Paused { get; set; }
        public double Duration => TMax - TMin;
        public double NormalizedTime => Duration > 0 ? (T - TMin) / Duration : 0;

        float speed;
        public float Speed
        {
            get => speed;
            set
            {
                if (float.IsNaN(value) || float.IsInfinity(value) || value < 0)
                    throw new ArgumentOutOfRangeException(nameof(value));
                speed = value;
            }
        }

        public PlaybackClock(double tMin, double tMax, float speed = 10f)
        {
            if (!Finite(tMin) || !Finite(tMax) || tMax < tMin || !Finite(tMax - tMin))
                throw new ArgumentOutOfRangeException(nameof(tMax));
            TMin = tMin;
            TMax = tMax;
            Speed = speed;
            T = tMin;
        }

        public void Advance(float dtReal)
        {
            if (float.IsNaN(dtReal) || float.IsInfinity(dtReal) || dtReal < 0)
                throw new ArgumentOutOfRangeException(nameof(dtReal));
            if (Paused || Duration == 0) return;
            T += dtReal * (double)Speed;
            // Ostatnia probka pozostaje osiagalna; zawijamy dopiero po jej przekroczeniu.
            if (T > TMax) T = TMin + (T - TMin) % Duration;
        }

        public void Seek(double time)
        {
            if (!Finite(time)) throw new ArgumentOutOfRangeException(nameof(time));
            T = Math.Max(TMin, Math.Min(TMax, time));
        }

        public void SeekNormalized(double fraction)
        {
            if (!Finite(fraction)) throw new ArgumentOutOfRangeException(nameof(fraction));
            Seek(TMin + Math.Max(0, Math.Min(1, fraction)) * Duration);
        }

        public void Restart() => T = TMin;
        static bool Finite(double value) => !double.IsNaN(value) && !double.IsInfinity(value);

        /// <summary>Czas lokalny HH:MM:SS dla czasu epoch i przesuniecia lokalnego.</summary>
        public static string LocalHms(double t, double localOffsetS)
        {
            double s = (t + localOffsetS) % 86400.0;
            if (s < 0) s += 86400.0;
            int sec = (int)Math.Floor(s);
            return string.Format(CultureInfo.InvariantCulture, "{0:00}:{1:00}:{2:00}",
                sec / 3600, sec / 60 % 60, sec % 60);
        }
    }
}
