using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using BusReplay.Core;
using UnityEngine;

namespace BusReplay
{
    /// <summary>One bounded in-flight transition. The displayed tile and neighbours stay untouched until Commit.</summary>
    public sealed class CityTileTransition : IDisposable
    {
        sealed class Prepared
        {
            public CityTilePreparation Tile;
            public CityTilePreparation.StitchData[] Stitches;
        }
        readonly Task<Prepared> task;
        readonly CityTileView[] targets;
        readonly List<CityTileView.StitchUpload> stitches=new List<CityTileView.StitchUpload>();
        Prepared prepared;
        IEnumerator upload;
        int nextStitch;
        bool committed;
        public readonly CityManifest.Tile Tile;
        public readonly int Lod,Version;
        public readonly string Key;
        public readonly long Token;
        public bool Cancelled;
        public bool WorkerComplete=>task.IsCompleted&&(Loaded==null||Loaded.ColourPreparationDone);
        public CityTileView Loaded {get;private set;}

        public CityTileTransition(string root,CityManifest manifest,CityManifest.Tile tile,int lod,int mask,int version,
            string key,long token,bool load,CityTileView[] neighbours,CityTilePreparation.StitchInput[] inputs)
        {
            Tile=tile;Lod=lod;Version=version;Key=key;Token=token;targets=neighbours;
            // Capture only immutable managed inputs, never a view, Transform, Mesh or Texture.
            task=Task.Run(()=>new Prepared {
                Tile=load?CityTilePreparation.Load(root,manifest,tile,lod,mask):null,
                Stitches=inputs.Select(CityTilePreparation.Stitch).ToArray()});
        }

        /// <summary>Returns ready only when all uploads are prepared; each yielded step gets a separate Tick.</summary>
        public bool Advance(Transform parent,Material ground,Material osm)
        {
            if(!task.IsCompleted)return false;
            if(Cancelled)return WorkerComplete;
            if(prepared==null)
            {
                prepared=task.GetAwaiter().GetResult();
                if(prepared.Tile!=null)
                {
                    Loaded=CityTileView.CreatePrepared(prepared.Tile,parent);
                    upload=Loaded.UploadPrepared(prepared.Tile,ground,osm);
                }
            }
            if(upload!=null)
            {
                if(upload.MoveNext())return false;
                (upload as IDisposable)?.Dispose();upload=null;
            }
            if(nextStitch<prepared.Stitches.Length)
            {
                var stage=new CityTileView.StitchUpload {Data=prepared.Stitches[nextStitch++]};
                stitches.Add(stage);upload=stage.Steps();return false;
            }
            return true;
        }

        public void Commit(CitySurface surface)
        {
            for(int i=0;i<stitches.Count;i++)stitches[i].Commit(targets[i]);
            // Publish CPU sampling only after all matching meshes have been installed.
            if(prepared.Tile!=null)surface.SetTile(Tile.Id,prepared.Tile.Patch);
            for(int i=0;i<stitches.Count;i++)surface.SetTile(targets[i].Tile.Id,stitches[i].Data.Patch);
            if(prepared.Tile?.Warning!=null)Debug.LogWarning("OSM "+Tile.Id+": "+prepared.Tile.Warning);
            committed=true;
        }

        public void Dispose()
        {
            (upload as IDisposable)?.Dispose();
            foreach(var stage in stitches)stage.Dispose();
            if(!committed&&Loaded!=null)
            {
                Loaded.ReleaseResources();
                if(Application.isPlaying)UnityEngine.Object.Destroy(Loaded.gameObject);
                else UnityEngine.Object.DestroyImmediate(Loaded.gameObject);
            }
            // Scene teardown may outlive pure CPU work; observe faults without accessing Unity from a worker.
            _=task.ContinueWith(t=>{var ignored=t.Exception;},TaskContinuationOptions.OnlyOnFaulted);
        }
    }
}
