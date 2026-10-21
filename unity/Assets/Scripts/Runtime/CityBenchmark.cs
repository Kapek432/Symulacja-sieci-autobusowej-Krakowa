using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Unity.Profiling;
using UnityEngine;

namespace BusReplay
{
    /// <summary>Repeatable local frame-time sample; stores hardware, view and resource context with the result.</summary>
    public class CityBenchmark : MonoBehaviour
    {
        readonly List<float> frames=new List<float>(10000),draws=new List<float>(10000),triangles=new List<float>(10000);
        ProfilerRecorder drawRecorder,triangleRecorder;
        string output,label;
        double started;
        float warmup,duration;
        public bool Running {get;private set;}
        public bool MoveCamera;
        Vector2 initialFocus;
        CameraRig rig;
        public string OutputFile=>output;
        public void Begin(string path,string name,float seconds=30,float warmupSeconds=5,bool moveCamera=false)
        {
            if(seconds<=0||warmupSeconds<0||!float.IsFinite(seconds)||!float.IsFinite(warmupSeconds)) throw new ArgumentOutOfRangeException(nameof(seconds));
            Dispose();frames.Clear();draws.Clear();triangles.Clear();
            output=path;label=name;duration=seconds;warmup=warmupSeconds;MoveCamera=moveCamera;
            rig=Camera.main!=null?Camera.main.GetComponent<CameraRig>():null;
            if(rig!=null) initialFocus=rig.focus;
            drawRecorder=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Draw Calls Count",1);
            triangleRecorder=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Triangles Count",1);
            started=Time.realtimeSinceStartupAsDouble;Running=true;
        }
        public static double Percentile(float[] samples,double fraction)
        {
            if(samples==null||samples.Length==0||fraction<0||fraction>1||!double.IsFinite(fraction)||!Array.TrueForAll(samples,float.IsFinite))
                throw new ArgumentException("Niepoprawna proba czasu klatki");
            var values=(float[])samples.Clone();Array.Sort(values);
            double at=(values.Length-1)*fraction;int lo=(int)Math.Floor(at),hi=(int)Math.Ceiling(at);
            return values[lo]+(values[hi]-values[lo])*(at-lo);
        }
        void Update()
        {
            if(!Running) return;
            double elapsed=Time.realtimeSinceStartupAsDouble-started;
            if(MoveCamera&&rig!=null)
            {
                float phase=(float)Math.Max(0,elapsed-warmup)/duration;
                rig.focus=initialFocus+new Vector2(Mathf.Sin(phase*Mathf.PI*2)*2500,Mathf.Sin(phase*Mathf.PI)*1200);
            }
            if(elapsed>=warmup&&Time.unscaledDeltaTime>0)
            {
                frames.Add(Time.unscaledDeltaTime*1000);
                if(drawRecorder.Valid&&drawRecorder.Count>0) draws.Add(drawRecorder.GetSample(0).Value);
                if(triangleRecorder.Valid&&triangleRecorder.Count>0) triangles.Add(triangleRecorder.GetSample(0).Value);
            }
            if(elapsed<warmup+duration) return;
            var city=FindFirstObjectByType<CityView>();var app=FindFirstObjectByType<ReplayApp>();
            var report=new {
                label,utc=DateTime.UtcNow.ToString("O"),warmup_s=warmup,duration_s=duration,samples=frames.Count,
                median_ms=frames.Count>0?Percentile(frames.ToArray(),.5):double.NaN,
                p95_ms=frames.Count>0?Percentile(frames.ToArray(),.95):double.NaN,
                max_ms=frames.Count>0?frames.Max():double.NaN,
                draw_calls_valid=draws.Count>0,draw_calls_median=draws.Count>0?Percentile(draws.ToArray(),.5):double.NaN,
                triangles_valid=triangles.Count>0,triangles_median=triangles.Count>0?Percentile(triangles.ToArray(),.5):double.NaN,
                process_bytes=System.Diagnostics.Process.GetCurrentProcess().WorkingSet64,
                unity_allocated_bytes=UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong(),
                texture_bytes=city!=null?city.TextureBytes:0,geometry_bytes=city!=null?city.GeometryBytes:0,
                map_load_ms=city!=null?city.LoadTimeMs:0,
                overview_tiles=city!=null?city.OverviewCount:0,detail_tiles=city!=null?city.DetailCount:0,
                vehicles=app!=null&&app.Fleet!=null?app.Fleet.VisibleCount:0,
                rendered_vehicles=app!=null&&app.Fleet!=null?app.Fleet.RenderedCount:0,
                replay_time=app!=null&&app.Clock!=null?app.Clock.T:0,
                replay_paused=app!=null&&app.Clock!=null&&app.Clock.Paused,
                focused=Application.isFocused,
                camera_pitch=rig!=null?rig.pitch:0,camera_yaw=rig!=null?rig.yaw:0,
                width=Screen.width,height=Screen.height,cpu=SystemInfo.processorType,gpu=SystemInfo.graphicsDeviceName,
                system_memory_mib=SystemInfo.systemMemorySize,unity=Application.unityVersion,
                focus=rig!=null?new[]{rig.focus.x,rig.focus.y}:null,camera_height=rig!=null?rig.height:0,
                moving_camera=MoveCamera};
            string dir=Path.GetDirectoryName(output);if(!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            File.WriteAllText(output,JsonConvert.SerializeObject(report,Formatting.Indented));
            Running=false;Dispose();Debug.Log("Pomiar mapy zapisany: "+output);
        }
        void Dispose() {drawRecorder.Dispose();triangleRecorder.Dispose();}
        void OnDestroy() {Dispose();}
    }
}
