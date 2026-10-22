using UnityEngine;

namespace BusReplay
{
    /// <summary>Neutral source outline: circle=GPS, diamond=DES; delay keeps its colour.</summary>
    public sealed class SourceMarker:MonoBehaviour
    {
        Transform marker;
        public void Init(string source,Material material)
        {
            var go=new GameObject("Source "+source);go.transform.SetParent(transform,false);
            marker=go.transform;
            var line=go.AddComponent<LineRenderer>();
            line.sharedMaterial=material;line.useWorldSpace=false;line.loop=true;line.widthMultiplier=.6f;
            int n=source=="sim"?4:32;line.positionCount=n;
            for(int i=0;i<n;i++)
            {
                float angle=i*Mathf.PI*2/n;
                line.SetPosition(i,new Vector3(Mathf.Sin(angle)*12,.25f,Mathf.Cos(angle)*12));
            }
        }
        void LateUpdate()
        {
            if(marker==null)return;
            float height=Camera.main!=null?Camera.main.transform.position.y:0;
            marker.localScale=Vector3.one*Mathf.Max(1,height/BusFleet.ScaleRefHeight*3);
        }
    }
}
