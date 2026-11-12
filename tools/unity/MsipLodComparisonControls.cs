// Lokalna próba: identyczna kamera i obszar dla źródłowych poziomów I3S.
using UnityEngine;
using UnityEngine.InputSystem;

public class MsipLodComparisonControls : MonoBehaviour
{
    public Camera ViewCamera;
    public GameObject[] Variants;
    public string[] Labels;
    public int Selected;
    public bool Street;

    public void Select(int index)
    {
        Selected = index;
        for (int i = 0; i < Variants.Length; i++) Variants[i].SetActive(i == index);
    }

    public void SetView(bool street)
    {
        Street = street;
        ViewCamera.transform.position = street ? new Vector3(-909, 6.25340748f, -220) : new Vector3(-821.531555f, 155, -360.6729f);
        ViewCamera.transform.LookAt(street ? new Vector3(-974, 18, -147) : new Vector3(-956.531555f, 12, -155.6729f));
    }

    void Update()
    {
        var kb = Keyboard.current;
        var mouse = Mouse.current;
        if (kb == null) return;
        if (kb.digit1Key.wasPressedThisFrame) Select(0);
        if (kb.digit2Key.wasPressedThisFrame) Select(1);
        if (kb.digit3Key.wasPressedThisFrame) Select(2);
        if (kb.vKey.wasPressedThisFrame) SetView(!Street);
        Vector3 move = Vector3.zero;
        if (kb.wKey.isPressed) move.z++;
        if (kb.sKey.isPressed) move.z--;
        if (kb.aKey.isPressed) move.x--;
        if (kb.dKey.isPressed) move.x++;
        if (kb.qKey.isPressed) move.y--;
        if (kb.eKey.isPressed) move.y++;
        ViewCamera.transform.Translate(move * (kb.leftShiftKey.isPressed ? 40 : 10) * Time.unscaledDeltaTime);
        if (mouse != null && mouse.rightButton.isPressed)
        {
            Vector2 delta = mouse.delta.ReadValue();
            Vector3 angles = ViewCamera.transform.eulerAngles;
            ViewCamera.transform.rotation = Quaternion.Euler(angles.x - delta.y * .15f, angles.y + delta.x * .15f, 0);
        }
    }

    void OnGUI()
    {
        GUI.Box(new Rect(10, 10, 880, 90), "MSIP Krakow 2023 - to samo miejsce i kamera | " + Labels[Selected]);
        for (int i = 0; i < Variants.Length; i++)
            if (GUI.Button(new Rect(20 + i * 210, 40, 205, 30), (i + 1) + " - " + Labels[i])) Select(i);
        if (GUI.Button(new Rect(655, 40, 220, 30), "V - Z gory / Ulica")) SetView(!Street);
        GUI.Label(new Rect(20, 73, 650, 25), "WASD/QE - ruch; Shift - szybciej; PPM - obrot. Klawisze 1/2/3 zachowuja kamere.");
        GUI.Box(new Rect(10, Screen.height - 38, 730, 28), "Model mesh: Urzad Miasta Krakowa / MSIP, 2023 | Lokalna proba LOD");
    }
}
