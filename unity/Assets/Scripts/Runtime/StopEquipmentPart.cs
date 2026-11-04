using UnityEngine;

namespace BusReplay
{
    /// <summary>Pochodzenie liczby elementów; rozmieszczenie i geometria nie są pomiarem.</summary>
    public sealed class StopEquipmentPart : MonoBehaviour
    {
        public string stop_id, source_stop_code, kind;
        public bool count_from_inventory;
        public string source_url, retrieved_at_utc, response_sha256;
        [TextArea] public string placement_note;
        public StopEquipmentSetting equipment;
    }
}
