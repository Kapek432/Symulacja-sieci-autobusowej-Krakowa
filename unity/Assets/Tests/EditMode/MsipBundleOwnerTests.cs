using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using NUnit.Framework;
using UnityEngine;

namespace BusReplay.Tests
{
    public class MsipBundleOwnerTests
    {
        static AssetBundle LoadLocalBundle()
        {
            string root=Application.streamingAssetsPath+"/data/msip_179";
            if(!File.Exists(root+"/msip.json"))Assert.Ignore("Lokalne paczki MSIP nie są w repozytorium");
            var manifest=JObject.Parse(File.ReadAllText(root+"/msip.json"));
            var bundle=AssetBundle.LoadFromFile(root+"/"+(string)manifest["assets"][0]["file"]);
            Assert.IsNotNull(bundle);return bundle;
        }
        [Test] public void Completion_after_owner_destruction_immediately_unloads_the_result()
        {
            var owner=new MsipBundleOwner();owner.Dispose();
            var bundle=LoadLocalBundle();owner.Adopt(bundle);
            Assert.IsNull(owner.Bundle);
            Assert.IsFalse(AssetBundle.GetAllLoadedAssetBundles().Contains(bundle));
        }
        [Test] public void Destruction_between_completion_and_coroutine_resume_unloads_owned_bundle()
        {
            var owner=new MsipBundleOwner();var bundle=LoadLocalBundle();
            owner.Adopt(bundle);owner.Dispose();owner.Dispose();
            Assert.IsNull(owner.Bundle);
            Assert.IsFalse(AssetBundle.GetAllLoadedAssetBundles().Contains(bundle));
        }
    }
}
