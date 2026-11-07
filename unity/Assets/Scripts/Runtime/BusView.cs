using BusReplay.Core;
using UnityEngine;

namespace BusReplay
{
    /// <summary>Widok jednego autobusu: pozycja, obrot, kolor opoznienia.</summary>
    public class BusView : MonoBehaviour
    {
        public const float BusY = 4.5f;
        public static readonly Vector3 DefaultScale = new Vector3(7.5f, 9f, 36f);
        static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");

        public string VehicleId;
        [System.NonSerialized] public string ModelDescription;
        [System.NonSerialized] public string Source,RunId,ServiceDate;
        [System.NonSerialized] public int? Seed;
        [System.NonSerialized] public IReplaySurface Surface;
        [System.NonSerialized] public BridgeProfiles Bridges;
        [System.NonSerialized] public TrackSample Current;

        BusAppearance appearance;
        SourceMarker sourceMarker;
        bool sourceChecked;
        Renderer rend;
        MaterialPropertyBlock block;
        Color color = Color.white;
        bool highlighted;
        public bool IsHighlighted=>highlighted;
        /// <summary>Próbka jest dostępna, a warstwa floty włączona, niezależnie od kadru kamery.</summary>
        public bool IsAvailableInReplay => Current.Visible && (transform.parent == null || transform.parent.gameObject.activeInHierarchy);
        public string DestinationDisplay { get; set; }
        float zoomScale = 1f;
        float displayScale = 1f;

        void EnsureInit()
        {
            if (appearance == null) TryGetComponent(out appearance);
            if(!sourceChecked){sourceMarker=GetComponent<SourceMarker>();sourceChecked=true;}
            if (rend == null) TryGetComponent(out rend);
            if (block == null) block = new MaterialPropertyBlock();
        }

        public void Apply(TrackSample s,Plane[] frustum=null,bool updateVisual=true)
        {
            EnsureInit();
            float groundY = 0;
            if (s.Visible && !SampleGround(s, out groundY))
                s.Visible = false;
            Current = s;
            var position=new Vector3(s.Pos.x,groundY+(appearance!=null?0:transform.localScale.y*.5f),s.Pos.y);
            bool render=s.Visible&&(frustum==null||GeometryUtility.TestPlanesAABB(frustum,new Bounds(position,Vector3.one*100*Mathf.Max(1,zoomScale)*displayScale)));
            if(!render){if(gameObject.activeSelf)gameObject.SetActive(false);return;}
            if(!updateVisual)return;
            if(!gameObject.activeSelf)gameObject.SetActive(true);
            if(transform.position!=position)transform.position=position;
            var rotation=Quaternion.Euler(0f,s.HeadingDeg,0f);
            if(transform.rotation!=rotation)transform.rotation=rotation;
            color = DelayColors.For(s.DelayS, s.Layover);
            PushColor();
        }

        public void SetHighlighted(bool on)
        {
            EnsureInit();
            highlighted = on;
            UpdateScale();
            PushColor();
        }

        /// <summary>Skala zalezna od wysokosci kamery (>= 1).</summary>
        public void SetZoomScale(float s)
        {
            if (Mathf.Approximately(s, zoomScale)) return;
            zoomScale = s;
            UpdateScale();
        }

        public void SetDisplayScale(float scale)
        {
            EnsureInit();
            displayScale = scale;
            UpdateScale();
            PushColor();
        }

        void UpdateScale()
        {
            transform.localScale = appearance != null ? Vector3.one * displayScale : DefaultScale * zoomScale * displayScale * (highlighted ? 1.3f : 1f);
            if (Current.Visible && SampleGround(Current, out float y))
                transform.position = new Vector3(Current.Pos.x, y + (appearance != null ? 0 : transform.localScale.y * 0.5f), Current.Pos.y);
        }

        void PushColor()
        {
            sourceMarker?.SetDelayColour(color);
            if (appearance != null)
            {
                appearance.Refresh(color, highlighted, zoomScale, DestinationDisplay ?? Current.RouteId);
                return;
            }
            if (rend == null) return;
            Color c = highlighted ? Color.Lerp(color, Color.white, 0.5f) : color;
            rend.GetPropertyBlock(block);
            block.SetColor(BaseColorId, c);
            rend.SetPropertyBlock(block);
        }

        bool SampleGround(TrackSample sample,out float y)
        {
            if(Bridges!=null&&Bridges.TryRouteHeight(sample.RouteId,sample.Pos.x,sample.Pos.y,out y)) return true;
            return TerrainSurface.TryGround(Surface,sample.Pos.x,sample.Pos.y,out y);
        }
    }
}
