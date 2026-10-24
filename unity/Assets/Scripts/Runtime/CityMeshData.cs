using UnityEngine;
using UnityEngine.Rendering;

namespace BusReplay
{
    /// <summary>Managed buffers may be prepared by a worker; Upload must run on Unity's main thread.</summary>
    public sealed class CityMeshData
    {
        public Vector3[] Vertices;
        public Vector2[] UV;
        public int[] Indices;
        public MeshTopology Topology=MeshTopology.Triangles;

        public Mesh Upload(string name="City geometry",bool normals=false)
        {
            var mesh=new Mesh{name=name,indexFormat=IndexFormat.UInt32};
            Apply(mesh,normals);return mesh;
        }
        public void Apply(Mesh mesh,bool normals=false)
        {
            mesh.Clear();mesh.vertices=Vertices;
            if(UV!=null)mesh.uv=UV;
            mesh.SetIndices(Indices,Topology,0);
            if(normals)mesh.RecalculateNormals();
            mesh.RecalculateBounds();
        }
    }
}
