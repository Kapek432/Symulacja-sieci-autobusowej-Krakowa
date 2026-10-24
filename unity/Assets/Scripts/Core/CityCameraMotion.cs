using UnityEngine;

namespace BusReplay.Core
{
    /// <summary>Keep current geometry during motion; refine once the camera settles.</summary>
    public sealed class CityCameraMotion
    {
        readonly float delay;
        Vector3 position;Quaternion rotation;
        float fov,changed;int pixels;bool initialized;
        public CityCameraMotion(float settleSeconds) {delay=settleSeconds;}
        public bool Ready(Vector3 next,Quaternion orientation,float fieldOfView,int pixelHeight,float now)
        {
            if(!initialized)
            {initialized=true;position=next;rotation=orientation;fov=fieldOfView;pixels=pixelHeight;changed=float.NegativeInfinity;return true;}
            if((next-position).sqrMagnitude>.0625f||Quaternion.Angle(rotation,orientation)>.1f||Mathf.Abs(fov-fieldOfView)>.01f||pixels!=pixelHeight)
            {position=next;rotation=orientation;fov=fieldOfView;pixels=pixelHeight;changed=now;}
            return now-changed>=delay;
        }
    }
}
