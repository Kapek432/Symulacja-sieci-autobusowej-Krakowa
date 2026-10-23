using UnityEngine;

namespace BusReplay
{
    /// <summary>Camera-facing source shape coloured by delay, with a dark casing independent of terrain depth.</summary>
    public sealed class SourceMarker:MonoBehaviour
    {
        Transform marker;
        LineRenderer foreground,outline;
        MaterialPropertyBlock colours;
        Color lastColour;
        bool hasColour;
        static readonly int ColourId=Shader.PropertyToID("_BaseColor");
        public void Init(string source,Material material,Material casing)
        {
            var go=new GameObject("Source "+source);go.transform.SetParent(transform,false);
            marker=go.transform;
            foreground=go.AddComponent<LineRenderer>();
            var backing=new GameObject("Source outline");backing.transform.SetParent(marker,false);
            outline=backing.AddComponent<LineRenderer>();
            int n=source=="sim"?4:32;
            Configure(foreground,material,n);Configure(outline,casing,n);
            for(int i=0;i<n;i++)
            {
                float angle=i*Mathf.PI*2/n;
                var position=new Vector3(Mathf.Sin(angle)*12,.25f,Mathf.Cos(angle)*12);
                foreground.SetPosition(i,position);outline.SetPosition(i,position);
            }
        }
        static void Configure(LineRenderer line,Material material,int count)
        {
            line.sharedMaterial=material;line.useWorldSpace=false;line.loop=true;line.positionCount=count;
            line.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;line.receiveShadows=false;
        }
        public void SetDelayColour(Color colour)
        {
            if(foreground==null||(hasColour&&lastColour==colour))return;
            if(colours==null)colours=new MaterialPropertyBlock();
            foreground.GetPropertyBlock(colours);colours.SetColor(ColourId,colour);foreground.SetPropertyBlock(colours);
            lastColour=colour;hasColour=true;
        }
        void LateUpdate()=>Refresh(Camera.main);
        public void Refresh(Camera camera)
        {
            if(marker==null||camera==null)return;
            float depth=Vector3.Dot(transform.position-camera.transform.position,camera.transform.forward);
            if(depth<=0)return;
            float height=camera.orthographic?camera.orthographicSize*2:2*depth*Mathf.Tan(camera.fieldOfView*Mathf.Deg2Rad*.5f);
            float unitsPerPixel=height/Mathf.Max(1,camera.pixelHeight);
            marker.rotation=camera.transform.rotation*Quaternion.Euler(90,0,0);
            marker.localScale=Vector3.one*Mathf.Max(1,unitsPerPixel*14/12);
            foreground.widthMultiplier=unitsPerPixel*3;
            outline.widthMultiplier=unitsPerPixel*7;
        }
    }
}
