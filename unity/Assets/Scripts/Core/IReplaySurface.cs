using System;
using UnityEngine;

namespace BusReplay.Core
{
    public interface IReplaySurface
    {
        Rect Bounds { get; }
        bool Contains(float x,float z);
        bool TryHeight(float x,float z,out float y);
        float SpacingAt(float x,float z);
        event Action<Rect> Changed;
    }
}
