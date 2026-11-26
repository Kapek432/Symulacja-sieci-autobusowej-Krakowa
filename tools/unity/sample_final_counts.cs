// Sprawdza pełną wspólną oś końcowej sceny; bez zapisu zmian w scenie.
var outputPath = System.IO.Path.GetFullPath(System.IO.Path.Combine(UnityEngine.Application.dataPath, "../../data/processed/final-v1/replay-audit-inputs/unity-counts.csv"));
long exampleTime = new System.DateTimeOffset(2026,11,9,12,0,0,System.TimeSpan.FromHours(1)).ToUnixTimeSeconds();
var app = UnityEngine.Object.FindAnyObjectByType<BusReplay.ReplayApp>();
if (UnityEngine.SceneManagement.SceneManager.GetActiveScene().name != "BusReplayComparisonCity"
    || app == null || app.Clock == null || app.City == null || !app.City.Ready)
    throw new System.InvalidOperationException("Open BusReplayComparisonCity in Play mode and wait for the city.");

var gps = app.GetLayer("obs");
var des = app.GetLayer("sim");
if (gps == null || des == null || gps.Positions.SkippedLines != 0 || des.Positions.SkippedLines != 0)
    throw new System.InvalidOperationException("Both layers must be loaded without skipped rows.");

var surface = ((BusReplay.Core.CitySurface)app.Surface).Snapshot();
System.Func<BusReplay.ReplayApp.ReplayLayer, double, int[]> count = (layer, time) =>
{
    // Valid sample, terrain rejection, visible in service, visible layover.
    var result = new int[6];
    foreach (var track in layer.Positions.Tracks.Values)
    {
        var sample = track.Sample(time);
        if (!sample.Visible) continue;
        result[0]++;
        result[sample.Layover ? 5 : 4]++;
        float height;
        if (!(app.City.Bridges != null && app.City.Bridges.TryRouteHeight(sample.RouteId, sample.Pos.x, sample.Pos.y, out height))
            && !BusReplay.Core.TerrainSurface.TryGround(surface, sample.Pos.x, sample.Pos.y, out height))
        {
            result[1]++;
            continue;
        }
        result[sample.Layover ? 3 : 2]++;
    }
    return result;
};

var csv = new System.Collections.Generic.List<string>();
csv.Add("t,gps_sample,gps_terrain,gps_run,gps_layover,gps_raw_run,gps_raw_layover,des_sample,des_terrain,des_run,des_layover,des_raw_run,des_raw_layover,gps_unity,des_unity");
var clock = app.Clock;
double original = clock.T;
bool paused = clock.Paused;
var times = new System.Collections.Generic.SortedSet<long>();
double commonStart = System.Math.Max(gps.Positions.TMin, des.Positions.TMin);
double commonEnd = System.Math.Min(gps.Positions.TMax, des.Positions.TMax);
long start = (long)System.Math.Ceiling(commonStart / 60) * 60;
for (long t = start; t <= commonEnd; t += 60) times.Add(t);
// Dodatkowe sekundy wokół ustalonej przed pomiarem godziny 12:00.
for (long t = exampleTime - 60; t <= exampleTime + 120; t++)
    if (t >= commonStart && t <= commonEnd) times.Add(t);
var verify = new System.Collections.Generic.HashSet<long> { start + 3600, exampleTime, exampleTime + 1, start + 36000, start + 72000 };
try
{
    clock.Paused = true;
    foreach (long t in times)
    {
        var a = count(gps, t);
        var b = count(des, t);
        string actual = ",";
        if (verify.Contains(t))
        {
            gps.Fleet.Tick(t, true);
            des.Fleet.Tick(t, true);
            if (gps.Fleet.VisibleCount != a[2] + a[3] || des.Fleet.VisibleCount != b[2] + b[3])
                throw new System.InvalidOperationException("Fleet count differs at " + t);
            actual = gps.Fleet.VisibleCount + "," + des.Fleet.VisibleCount;
        }
        csv.Add(t + "," + string.Join(",", a) + "," + string.Join(",", b) + "," + actual);
    }
}
finally
{
    gps.Fleet.Tick(original, true);
    des.Fleet.Tick(original, true);
    clock.Paused = paused;
}
using (var file = new System.IO.FileStream(outputPath, System.IO.FileMode.CreateNew))
using (var writer = new System.IO.StreamWriter(file))
    foreach (var row in csv) writer.WriteLine(row);

return new { rows = csv.Count - 1, gps = gps.Positions.Tracks.Count, des = des.Positions.Tracks.Count };
