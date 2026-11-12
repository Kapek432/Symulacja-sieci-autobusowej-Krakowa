using System;
using UnityEngine;

namespace BusReplay
{
    /// <summary>Własność wyniku asynchronicznego, także gdy właściciel został już zamknięty.</summary>
    public sealed class MsipBundleOwner : IDisposable
    {
        public AssetBundle Bundle{get;private set;}
        bool closed;
        public void Adopt(AssetBundle bundle)
        {
            if(bundle==null)return;
            if(closed){bundle.Unload(true);return;}
            if(Bundle!=null&&Bundle!=bundle)throw new InvalidOperationException("Właściciel ma już inną paczkę");
            Bundle=bundle;
        }
        public void Dispose()
        {
            closed=true;
            if(Bundle!=null)Bundle.Unload(true);
            Bundle=null;
        }
    }
}
