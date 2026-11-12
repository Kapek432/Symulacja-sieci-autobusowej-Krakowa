// Kopiowany wyłącznie do ignorowanego Assets/LocalMsipProbe przez skrypt setup.
using UnityEngine;
using UnityEngine.InputSystem;

public class MsipMeshProbeControls : MonoBehaviour
{
    public Camera ViewCamera;
    public GameObject Alignment;
    public Vector3 Center;
    public string ViewName = "aerial";

    public static float Ground(float x, float z)
    {
        RaycastHit hit;
        return Physics.Raycast(new Vector3(x, 500, z), Vector3.down, out hit, 1000) ? hit.point.y : 5;
    }

    public void SetView(string view)
    {
        ViewName = view;
        Vector3 position, target;
        if (view == "street")
        {
            position = new Vector3(-909, Ground(-909, -220) + 2.8f, -220);
            target = new Vector3(-974, 18, -147);
        }
        else if (view == "facade")
        {
            position = new Vector3(-990, Ground(-990, -224) + 2.8f, -224);
            target = new Vector3(-985, 18, -150);
        }
        else
        {
            position = Center + new Vector3(135, 155, -205);
            target = Center + new Vector3(0, 12, 0);
        }
        ViewCamera.transform.position = position;
        ViewCamera.transform.LookAt(target);
    }

    void Update()
    {
        var keyboard = Keyboard.current;
        var mouse = Mouse.current;
        if (keyboard == null) return;
        if (keyboard.digit1Key.wasPressedThisFrame) SetView("aerial");
        if (keyboard.digit2Key.wasPressedThisFrame) SetView("street");
        if (keyboard.digit3Key.wasPressedThisFrame) SetView("facade");
        if (keyboard.tKey.wasPressedThisFrame && Alignment != null) Alignment.SetActive(!Alignment.activeSelf);
        Vector3 move = Vector3.zero;
        if (keyboard.wKey.isPressed) move.z += 1;
        if (keyboard.sKey.isPressed) move.z -= 1;
        if (keyboard.dKey.isPressed) move.x += 1;
        if (keyboard.aKey.isPressed) move.x -= 1;
        if (keyboard.eKey.isPressed) move.y += 1;
        if (keyboard.qKey.isPressed) move.y -= 1;
        ViewCamera.transform.Translate(move * (keyboard.leftShiftKey.isPressed ? 40 : 10) * Time.unscaledDeltaTime);
        if (mouse != null && mouse.rightButton.isPressed)
        {
            var delta = mouse.delta.ReadValue();
            var angles = ViewCamera.transform.eulerAngles;
            ViewCamera.transform.rotation = Quaternion.Euler(angles.x - delta.y * .15f, angles.y + delta.x * .15f, 0);
        }
    }

    void OnGUI()
    {
        GUI.Box(new Rect(10, 10, 650, 80), "Proba lokalna MSIP Krakow 2023 | " + ViewName);
        if (GUI.Button(new Rect(20, 40, 100, 28), "1 - Z gory")) SetView("aerial");
        if (GUI.Button(new Rect(125, 40, 100, 28), "2 - Ulica")) SetView("street");
        if (GUI.Button(new Rect(230, 40, 110, 28), "3 - Elewacja")) SetView("facade");
        if (GUI.Button(new Rect(345, 40, 125, 28), "T - Trasa GTFS")) Alignment.SetActive(!Alignment.activeSelf);
        GUI.Label(new Rect(480, 40, 175, 40), "WASD/QE, Shift, PPM");
        GUI.Box(new Rect(10, Screen.height - 38, 760, 28), "Model mesh: Urzad Miasta Krakowa / MSIP, 2023 | Proba lokalna, bez integracji z replayem");
    }
}
