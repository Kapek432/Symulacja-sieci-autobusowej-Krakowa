using System;
using System.Collections.Generic;
using System.Linq;
using BusReplay;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace BusReplay.Editor
{
    /// <summary>Original lightweight geometry, authored in metres. Rebuild via menu, no external model service.</summary>
    public static class CityModelBuilder
    {
        const string Dir="Assets/Resources/CityModels";
        static Material[] palette;
        class Shape
        {
            readonly List<Vector3> vertices=new List<Vector3>();
            readonly List<int>[] tris=Enumerable.Range(0,9).Select(_=>new List<int>()).ToArray();
            public void Box(int mat, Vector3 center, Vector3 size, float yaw=0)
            {
                var q=Quaternion.Euler(0,yaw,0);
                var pts=new[]{new Vector3(-1,-1,-1),new Vector3(1,-1,-1),new Vector3(1,1,-1),new Vector3(-1,1,-1),
                              new Vector3(-1,-1,1),new Vector3(1,-1,1),new Vector3(1,1,1),new Vector3(-1,1,1)};
                foreach(var face in new[]{new[]{0,3,2,1},new[]{4,5,6,7},new[]{0,4,7,3},new[]{1,2,6,5},new[]{3,7,6,2},new[]{0,1,5,4}})
                {
                    int b=vertices.Count;
                    foreach(int i in face)vertices.Add(center+q*Vector3.Scale(pts[i],size*.5f));
                    tris[mat].AddRange(new[]{b,b+1,b+2,b,b+2,b+3});
                }
            }
            public void Wheel(int mat,Vector3 c,float radius,float width)
            {
                const int sides=20;
                for(int i=0;i<sides;i++)
                {
                    float a=i*2*Mathf.PI/sides, b=(i+1)*2*Mathf.PI/sides;
                    Vector3 p=new Vector3(0,Mathf.Cos(a)*radius,Mathf.Sin(a)*radius);
                    Vector3 n=new Vector3(0,Mathf.Cos(b)*radius,Mathf.Sin(b)*radius);
                    int j=vertices.Count;
                    vertices.AddRange(new[]{c+p+Vector3.left*width/2,c+n+Vector3.left*width/2,c+n+Vector3.right*width/2,c+p+Vector3.right*width/2});
                    tris[mat].AddRange(new[]{j,j+1,j+2,j,j+2,j+3});
                    foreach(float sign in new[]{-1f,1f})
                    {
                        j=vertices.Count;
                        vertices.AddRange(new[]{c+Vector3.right*width/2*sign,c+p+Vector3.right*width/2*sign,c+n+Vector3.right*width/2*sign});
                        tris[mat].AddRange(sign<0?new[]{j,j+2,j+1}:new[]{j,j+1,j+2});
                    }
                }
            }
            public Mesh Mesh(string name)
            {
                var mesh=new Mesh{name=name,indexFormat=IndexFormat.UInt32};
                mesh.SetVertices(vertices);mesh.subMeshCount=9;
                for(int i=0;i<9;i++)mesh.SetTriangles(tris[i],i);
                mesh.RecalculateNormals();mesh.RecalculateBounds();return mesh;
            }
        }
        static Vector3 V(float x,float y,float z)=>new Vector3(x,y,z);
        static Material Mat(string name,Color color)
        {
            string path=Dir+"/"+name+".mat";
            var m=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(m==null){m=new Material(Shader.Find("Universal Render Pipeline/Lit"));AssetDatabase.CreateAsset(m,path);}
            m.color=color;m.enableInstancing=true;
            m.SetFloat("_Smoothness",name=="Glass"?.72f:.3f);
            if(name=="ShelterGlass")
            {
                m.SetFloat("_Surface",1);m.SetFloat("_SrcBlend",5);m.SetFloat("_DstBlend",10);
                m.SetFloat("_ZWrite",0);m.SetFloat("_Cull",0);
                m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");m.SetOverrideTag("RenderType","Transparent");m.renderQueue=3000;
            }
            return m;
        }
        static MeshRenderer Geometry(GameObject root,string name,Shape shape)
        {
            string path=Dir+"/"+root.name+"_"+name+".asset";
            var generated=shape.Mesh(name);
            // Empty palette slots still cost render-thread work for every visible vehicle.
            // Keep each triangle's material, but submit only submeshes that contain faces.
            var used=Enumerable.Range(0,generated.subMeshCount).Where(i=>generated.GetIndexCount(i)>0).ToArray();
            var triangles=used.Select(i=>generated.GetTriangles(i)).ToArray();
            generated.subMeshCount=used.Length;
            for(int i=0;i<used.Length;i++)generated.SetTriangles(triangles[i],i);
            var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(mesh==null){mesh=generated;AssetDatabase.CreateAsset(mesh,path);}
            else {EditorUtility.CopySerialized(generated,mesh);Object.DestroyImmediate(generated);}
            var go=new GameObject(name);go.transform.SetParent(root.transform,false);
            go.AddComponent<MeshFilter>().sharedMesh=mesh;
            var r=go.AddComponent<MeshRenderer>();r.sharedMaterials=used.Select(i=>palette[i]).ToArray();
            r.shadowCastingMode=ShadowCastingMode.Off;return r;
        }
        static TextMeshPro Text(GameObject root,string name,string value,Vector3 pos,Vector2 size,float fontSize,float yaw,Color color)
        {
            var go=new GameObject(name);go.transform.SetParent(root.transform,false);
            go.transform.localPosition=pos;go.transform.localRotation=Quaternion.Euler(0,yaw,0);
            var text=go.AddComponent<TextMeshPro>();text.font=TMP_Settings.defaultFontAsset;
            text.text=value;text.fontSize=fontSize;text.alignment=TextAlignmentOptions.Center;
            text.color=color;text.rectTransform.sizeDelta=size;text.textWrappingMode=TextWrappingModes.NoWrap;
            return text;
        }
        static void Save(GameObject root,Renderer[] detail,Renderer[] far,float threshold)
        {
            var lod=root.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(threshold,detail),new LOD(.0001f,far)});
            lod.RecalculateBounds();
            PrefabUtility.SaveAsPrefabAsset(root,Dir+"/"+root.name+".prefab");Object.DestroyImmediate(root);
        }
        [MenuItem("KrakBus/Rebuild city models")]
        public static void Build()
        {
            System.IO.Directory.CreateDirectory(Dir);AssetDatabase.Refresh();
            palette=new[]{Mat("Ivory",new Color(.94f,.95f,.96f)),Mat("KrakowBlue",new Color(.015f,.19f,.62f)),
                Mat("Glass",new Color(.075f,.16f,.20f)),Mat("Graphite",new Color(.12f,.14f,.16f)),
                Mat("Lime",new Color(.45f,.8f,.08f)),Mat("LED",new Color(1,.65f,.12f)),
                Mat("Aluminium",new Color(.52f,.59f,.62f)),Mat("Bench",new Color(.65f,.43f,.20f)),Mat("ShelterGlass",new Color(.36f,.62f,.7f,.22f))};
            BuildBus();BuildStandardBus();BuildStop(false);BuildStop(true);BuildEquipmentModels();AssetDatabase.SaveAssets();
        }

        /// <summary>Builds only the additional bus, preserving existing models and material edits.</summary>
        [MenuItem("KrakBus/Rebuild standard bus")]
        public static void BuildStandard()
        {
            string[] names={"Ivory","KrakowBlue","Glass","Graphite","Lime","LED","Aluminium","Bench","ShelterGlass"};
            palette=names.Select(name=>Resources.Load<Material>("CityModels/"+name)).ToArray();
            if(palette.Any(material=>material==null))
                throw new InvalidOperationException("Brak materialow CityModels - odtworz podstawowe assety przed budowa autobusu");
            BuildStandardBus();AssetDatabase.SaveAssets();
        }

        /// <summary>Generates modular stop furniture without modifying the existing palette or prefabs.</summary>
        [MenuItem("KrakBus/Rebuild stop equipment")]
        public static void BuildStopEquipment()
        {
            string[] names={"Ivory","KrakowBlue","Glass","Graphite","Lime","LED","Aluminium","Bench","ShelterGlass"};
            palette=names.Select(name=>Resources.Load<Material>("CityModels/"+name)).ToArray();
            if(palette.Any(material=>material==null))throw new InvalidOperationException("Brak palety CityModels");
            BuildEquipmentModels();
        }

        static void BuildEquipmentModels()
        {
            foreach(string kind in new[]{"Shelter","Bench","Bin","Timetable"})
            {
                var root=new GameObject("StopEquipment"+kind);var s=new Shape();
                if(kind=="Shelter")
                {
                    s.Box(6,V(0,.06f,0),V(3.2f,.12f,5.8f));
                    foreach(float z in new[]{-2.4f,0,2.4f})s.Box(6,V(-1.05f,1.4f,z),V(.07f,2.6f,.07f));
                    foreach(float z in new[]{-2.4f,2.4f})s.Box(6,V(1.05f,1.4f,z),V(.07f,2.6f,.07f));
                    s.Box(8,V(-1.06f,1.5f,0),V(.035f,2.1f,4.75f));
                    foreach(float z in new[]{-2.4f,2.4f})s.Box(8,V(0,1.5f,z),V(2.1f,2.1f,.035f));
                    s.Box(6,V(0,2.75f,0),V(2.4f,.13f,5.5f));
                    s.Box(0,V(0,2.85f,0),V(2.3f,.06f,5.4f));
                    // Interior seating is illustrative geometry, not the count of benches outside shelters.
                    s.Box(7,V(-.55f,.63f,0),V(.5f,.09f,3.8f));
                    foreach(float z in new[]{-1.5f,1.5f})s.Box(6,V(-.55f,.36f,z),V(.1f,.52f,.1f));
                }
                else if(kind=="Bench")
                {
                    s.Box(7,V(0,.5f,0),V(.55f,.1f,1.6f));s.Box(7,V(-.24f,.8f,0),V(.08f,.55f,1.6f));
                    foreach(float z in new[]{-.6f,.6f})s.Box(6,V(0,.23f,z),V(.12f,.46f,.1f));
                }
                else if(kind=="Bin")
                {
                    s.Box(6,V(0,.42f,0),V(.48f,.84f,.48f));s.Box(3,V(0,.86f,0),V(.4f,.06f,.4f));
                    s.Box(6,V(0,.98f,-.21f),V(.48f,.24f,.05f));s.Box(6,V(0,1.1f,0),V(.5f,.05f,.5f));
                }
                else
                {
                    s.Box(6,V(0,1.15f,0),V(.06f,2.3f,.06f));
                    s.Box(6,V(0,1.9f,0),V(.08f,.85f,.66f));
                    s.Box(0,V(.05f,1.9f,0),V(.025f,.74f,.56f));
                    for(int i=0;i<8;i++)s.Box(3,V(.066f,2.16f-i*.07f,0),V(.012f,.012f,.44f));
                }
                var detail=new List<Renderer>{Geometry(root,"Structure",s)};
                if(kind=="Shelter")
                {
                    var strip=new Shape();strip.Box(5,V(1.4f,.14f,0),V(.25f,.04f,5.4f));
                    var tactile=Geometry(root,"TactileStrip",strip);detail.Add(tactile);tactile.gameObject.SetActive(false);
                }
                var marker=new Shape();marker.Box(1,V(0,.2f,0),kind=="Shelter"?V(3.2f,.12f,5.8f):V(.8f,.12f,.8f));
                var far=Geometry(root,"Overview",marker);
                // Save only these generated meshes; SaveAssets would also write unrelated dirty materials/fonts.
                foreach(var filter in root.GetComponentsInChildren<MeshFilter>(true))
                {EditorUtility.SetDirty(filter.sharedMesh);AssetDatabase.SaveAssetIfDirty(filter.sharedMesh);}
                Save(root,detail.ToArray(),new Renderer[]{far},.012f);
            }
        }

        static void BuildStandardBus()
        {
            var root=new GameObject("KrakowStandardBus");var s=new Shape();
            // Separate 12 m rigid body: axle, door and window spacing are not scaled from the articulated model.
            s.Box(1,V(0,.94f,0),V(2.55f,.78f,12));
            s.Box(0,V(0,1.45f,0),V(2.55f,.28f,12));
            s.Box(2,V(0,2.15f,0),V(2.56f,1.15f,11.85f));
            s.Box(0,V(0,2.94f,0),V(2.55f,.42f,12));
            s.Box(0,V(0,3.2f,0),V(2.4f,.15f,11.75f));
            foreach(float side in new[]{-1f,1f})
            {
                s.Box(4,V(side*1.29f,1.55f,0),V(.025f,.12f,11.9f));
                s.Box(0,V(side*1.29f,.60f,0),V(.03f,.08f,11.9f));
                for(float z=-5.7f;z<6;z+=1.35f)
                    s.Box(3,V(side*1.29f,2.15f,z),V(.045f,1.2f,.07f));
            }
            s.Box(0,V(0,3.38f,-1),V(1.9f,.26f,2.3f));
            foreach(float z in new[]{3.8f,-2.2f})foreach(float x in new[]{-1.29f,1.29f})
            {
                s.Wheel(3,V(x,.54f,z),.54f,.27f);
                s.Wheel(6,V(x+Mathf.Sign(x)*.15f,.54f,z),.31f,.035f);
                s.Wheel(3,V(x+Mathf.Sign(x)*.175f,.54f,z),.10f,.04f);
            }
            s.Box(2,V(0,2.02f,6.04f),V(2.3f,1.35f,.055f));
            s.Box(3,V(0,2.91f,6.04f),V(2.25f,.32f,.06f));
            s.Box(0,V(0,1.14f,6.04f),V(2.55f,.43f,.14f));
            s.Box(1,V(0,.63f,6.09f),V(2.55f,.35f,.14f));
            s.Box(3,V(0,1.1f,-6.02f),V(2.3f,.48f,.08f));
            foreach(float x in new[]{-.94f,.94f})
            {
                s.Box(5,V(x,.95f,6.13f),V(.40f,.13f,.04f));
                s.Box(3,V(x*1.58f,2.5f,5.6f),V(.15f,.45f,.22f));
                s.Box(6,V(x*1.48f,2.77f,5.65f),V(.4f,.045f,.045f));
                s.Box(5,V(x,1.05f,-6.07f),V(.15f,.30f,.04f));
            }
            foreach(float z in new[]{4.8f,.2f,-4.8f})
            {
                s.Box(3,V(1.291f,1.69f,z),V(.055f,2.1f,1.1f));
                s.Box(2,V(1.325f,1.95f,z),V(.018f,1.4f,.90f));
                s.Box(6,V(1.34f,1.7f,z),V(.025f,2f,.035f));
            }
            var body=Geometry(root,"Body",s);
            var display=Text(root,"RouteDisplay","—",V(0,2.93f,6.09f),new Vector2(2.1f,.3f),2.8f,180,new Color(1,.66f,.12f));
            var indicatorShape=new Shape();indicatorShape.Box(0,V(0,3.7f,1),V(1.3f,.12f,2.6f));
            var indicator=Geometry(root,"DelayIndicator",indicatorShape);
            var farShape=new Shape();farShape.Box(0,V(0,4,0),V(5,.2f,9));
            var far=Geometry(root,"Overview",farShape);
            var ringShape=new Shape();
            ringShape.Box(5,V(-2.9f,4.2f,0),V(.3f,.15f,10));ringShape.Box(5,V(2.9f,4.2f,0),V(.3f,.15f,10));
            ringShape.Box(5,V(0,4.2f,-5),V(6,.15f,.3f));ringShape.Box(5,V(0,4.2f,5),V(6,.15f,.3f));
            var ring=Geometry(root,"Selection",ringShape);ring.gameObject.SetActive(false);
            var collider=root.AddComponent<BoxCollider>();collider.center=V(0,2,0);collider.size=V(2.7f,4.2f,12);
            root.AddComponent<BusView>();var appearance=root.AddComponent<BusAppearance>();
            appearance.physicalLength=12;
            appearance.indicator=indicator;appearance.overview=far;appearance.routeDisplay=display;
            appearance.selection=ring.transform;appearance.pickCollider=collider;
            Save(root,new Renderer[]{body,indicator,display.GetComponent<Renderer>()},new Renderer[]{far},.025f);
        }
        static void BuildBus()
        {
            var root=new GameObject("KrakowArticulatedBus");var s=new Shape();
            foreach(var section in new[]{V(0,0,4),V(0,0,-5.6f)})
            {
                float len=section.z>0?10:6.8f,z=section.z;
                s.Box(1,V(0,.94f,z),V(2.55f,.78f,len));
                s.Box(0,V(0,1.45f,z),V(2.55f,.28f,len));
                s.Box(2,V(0,2.15f,z),V(2.56f,1.15f,len-.15f));
                s.Box(0,V(0,2.94f,z),V(2.55f,.42f,len));
                s.Box(0,V(0,3.2f,z),V(2.4f,.15f,len-.25f));
                for(float dz=-len/2+.2f;dz<len/2;dz+=1.35f)
                    foreach(float side in new[]{-1f,1f})s.Box(3,V(side*1.29f,2.15f,z+dz),V(.045f,1.2f,.07f));
                foreach(float side in new[]{-1f,1f})
                {
                    s.Box(4,V(side*1.29f,1.55f,z),V(.025f,.12f,len-.1f));
                    s.Box(0,V(side*1.29f,.60f,z),V(.03f,.08f,len-.1f));
                }
                s.Box(0,V(0,3.38f,z-.8f),V(1.9f,.26f,2.3f));
            }
            // Bellows: alternating ribs across the 1.2 m joint.
            for(int i=0;i<12;i++)s.Box(i%2==0?3:6,V(0,1.84f,-2.15f+i*.1f),V(i%2==0?2.47f:2.3f,2.55f,.085f));
            foreach(float z in new[]{7.0f,-.05f,-6.9f})foreach(float x in new[]{-1.29f,1.29f})
            {
                s.Wheel(3,V(x,.54f,z),.54f,.27f);s.Wheel(6,V(x+Mathf.Sign(x)*.15f,.54f,z),.31f,.035f);
                s.Wheel(3,V(x+Mathf.Sign(x)*.175f,.54f,z),.10f,.04f);
            }
            // Front windshield, destination panel, bumpers, mirrors and lights.
            s.Box(2,V(0,2.02f,9.04f),V(2.3f,1.35f,.055f));
            s.Box(3,V(0,2.91f,9.04f),V(2.25f,.32f,.06f));
            s.Box(0,V(0,1.14f,9.04f),V(2.55f,.43f,.14f));
            s.Box(1,V(0,.63f,9.09f),V(2.55f,.35f,.14f));
            foreach(float x in new[]{-.94f,.94f})
            {
                s.Box(5,V(x,.95f,9.13f),V(.40f,.13f,.04f));
                s.Box(3,V(x*1.58f,2.5f,8.6f),V(.15f,.45f,.22f));
                s.Box(6,V(x*1.48f,2.77f,8.65f),V(.4f,.045f,.045f));
            }
            foreach(float z in new[]{7.8f,1.45f,-3.5f,-7.55f})
            {
                s.Box(3,V(1.291f,1.69f,z),V(.055f,2.1f,1.1f));
                s.Box(2,V(1.325f,1.95f,z),V(.018f,1.4f,.90f));
                s.Box(6,V(1.34f,1.7f,z),V(.025f,2f,.035f));
            }
            var body=Geometry(root,"Body",s);
            var display=Text(root,"RouteDisplay","179",V(0,2.93f,9.09f),new Vector2(2.1f,.3f),2.8f,180,new Color(1,.66f,.12f));
            var indicatorShape=new Shape();indicatorShape.Box(0,V(0,3.7f,1),V(1.3f,.12f,2.6f));
            var indicator=Geometry(root,"DelayIndicator",indicatorShape);
            var farShape=new Shape();farShape.Box(0,V(0,4.0f,0),V(5,.2f,9));
            var far=Geometry(root,"Overview",farShape);
            var ringShape=new Shape();
            ringShape.Box(5,V(-2.9f,4.2f,0),V(.3f,.15f,10));ringShape.Box(5,V(2.9f,4.2f,0),V(.3f,.15f,10));
            ringShape.Box(5,V(0,4.2f,-5),V(6,.15f,.3f));ringShape.Box(5,V(0,4.2f,5),V(6,.15f,.3f));
            var ring=Geometry(root,"Selection",ringShape);ring.gameObject.SetActive(false);
            var collider=root.AddComponent<BoxCollider>();collider.center=V(0,2,0);collider.size=V(2.7f,4.2f,18);
            root.AddComponent<BusView>();var appearance=root.AddComponent<BusAppearance>();
            appearance.indicator=indicator;appearance.overview=far;appearance.routeDisplay=display;
            appearance.selection=ring.transform;appearance.pickCollider=collider;
            Save(root,new Renderer[]{body,indicator,display.GetComponent<Renderer>()},new Renderer[]{far},.025f);
        }
        static void BuildStop(bool shelter)
        {
            var root=new GameObject(shelter?"StopShelter":"StopPole");var s=new Shape();
            // Platform and tactile strip. Pole is at the stop's GTFS position.
            s.Box(6,V(-1,.06f,0),V(shelter?3.2f:1.3f,.12f,shelter?5.4f:1.8f));
            if(shelter)
            {
                s.Box(7,V(-.1f,.14f,0),V(.25f,.06f,5.2f));
                foreach(float z in new[]{-2.4f,0,2.4f})s.Box(6,V(-2.35f,1.35f,z),V(.07f,2.6f,.07f));
                foreach(float z in new[]{-2.4f,2.4f})s.Box(6,V(-.55f,1.35f,z),V(.07f,2.6f,.07f));
                // Tinted panes separated by aluminium frames, open toward +X (road).
                s.Box(8,V(-2.36f,1.45f,0),V(.035f,2.1f,4.75f));
                foreach(float z in new[]{-2.4f,2.4f})s.Box(8,V(-1.45f,1.45f,z),V(1.75f,2.1f,.035f));
                s.Box(6,V(-1.45f,2.7f,0),V(2.25f,.13f,5.5f));
                s.Box(0,V(-1.45f,2.8f,0),V(2.1f,.06f,5.35f));
                for(int i=0;i<3;i++)s.Box(7,V(-1.85f,.63f,(i-1)*1.3f),V(.48f,.09f,1.25f));
                foreach(float z in new[]{-1.8f,1.8f})s.Box(6,V(-1.85f,.36f,z),V(.10f,.52f,.10f));
                s.Box(6,V(-2.30f,1.45f,-1.2f),V(.08f,.95f,.67f));
                s.Box(0,V(-2.24f,1.45f,-1.2f),V(.025f,.83f,.56f));
                for(int i=0;i<9;i++)s.Box(3,V(-2.22f,1.75f-i*.085f,-1.2f),V(.01f,.015f,.44f));
            }
            s.Box(6,V(0,1.6f,0),V(.075f,3.15f,.075f));
            s.Box(1,V(0,3.15f,0),V(.07f,.66f,.47f));
            s.Box(0,V(.044f,3.15f,0),V(.012f,.49f,.34f));
            s.Box(1,V(.055f,3.16f,0),V(.012f,.19f,.25f));
            s.Box(0,V(0,2.55f,0),V(.10f,.27f,1.75f));
            var body=Geometry(root,"Structure",s);
            var label=Text(root,"StopName","PRZYSTANEK",V(.065f,2.55f,0),new Vector2(1.65f,.22f),1.5f,-90,new Color(.05f,.12f,.2f));
            var farShape=new Shape();farShape.Box(1,V(0,.15f,0),V(1.5f,.12f,1.5f));
            var far=Geometry(root,"Overview",farShape);
            Save(root,new Renderer[]{body,label.GetComponent<Renderer>()},new Renderer[]{far},.012f);
        }
    }
}
