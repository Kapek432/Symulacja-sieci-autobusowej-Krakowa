using TMPro;
using UnityEngine;

namespace BusReplay
{
    /// <summary>Paint stays fixed; only the separate delay indicator and overview marker change colour.</summary>
    public class BusAppearance : MonoBehaviour
    {
        public Renderer indicator, overview;
        public TMP_Text routeDisplay;
        public Transform selection;
        public BoxCollider pickCollider;
        [Min(1f)] public float physicalLength = 18f;
        MaterialPropertyBlock block;
        string lastRoute;
        bool hasRoute,hasAppearance,lastSelected;
        Color lastDelay;
        float lastScale;
        public int AppearanceUpdates {get;private set;}
        static readonly int ColorId = Shader.PropertyToID("_BaseColor");

        void Tint(Renderer r, Color color)
        {
            if(r==null)return;
            if(block==null)block=new MaterialPropertyBlock();
            r.GetPropertyBlock(block);block.SetColor(ColorId,color);r.SetPropertyBlock(block);
        }
        public void Refresh(Color delay, bool selected, float overviewScale, string route)
        {
            float nextScale=Mathf.Max(1,overviewScale);
            if(hasAppearance&&lastDelay==delay&&lastSelected==selected&&Mathf.Approximately(lastScale,nextScale)&&lastRoute==route)return;
            hasAppearance=true;lastDelay=delay;lastSelected=selected;lastScale=nextScale;AppearanceUpdates++;
            Tint(indicator,delay); Tint(overview,delay);
            float scale = Mathf.Max(1, overviewScale);
            if (overview != null) overview.transform.localScale = new Vector3(scale,1,scale);
            // The collider follows the marker at network zoom, preserving selection.
            if (pickCollider != null)
                pickCollider.size = new Vector3(Mathf.Max(2.7f,5*scale),4.2f,Mathf.Max(physicalLength,9*scale));
            if (selection != null)
            {
                selection.gameObject.SetActive(selected);
                selection.localScale = new Vector3(scale,1,scale);
            }
            if (routeDisplay != null && (!hasRoute || lastRoute != route))
                routeDisplay.text = string.IsNullOrEmpty(route) ? "—" : route;
            hasRoute=true;lastRoute=route;
        }
    }
}
