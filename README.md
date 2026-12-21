# HSF2J direct rollback test • v0.3.0-alpha.1 candidate

Unofficial noncommercial FBNeo modification for a private one-on-one trial. Windows x64, Hyper Street Fighter II (Japan) only. Keep this candidate local until its source and distribution conditions are satisfied. See [notices](NOTICES.md), [build](BUILD.md) and [Japanese guide](README-ja.md).

1. Extract the entire Windows ZIP to a short, writable NTFS path. Put your own hsf2j.zip and hsf2.zip in roms. Never exchange ROMs or saves. Python, FBNeo and a VPN need no separate installation. Requires D3D11, WASAPI and the Windows [VC++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
2. Plug in your controller. Double-click **Friend.cmd**, select English, then Offline / F5 buttons. Press F5 in the game, assign the P1 coin, start, directions and six attacks. Exit the game normally. Both players use their own P1 profile. Alternatively choose Keyboard (5, 1, arrows, A/S/D and Z/X/C). Avoid typing into other applications during play.
3. Host selects IPv4 or IPv6, an assigned local address, a reachable host IP, UDP port (default 38720) and seat. Try 1F delay and 0F audio hold. Copy the invite and start Test & play. Only accept the expected peer. Invites contain the host IP and a secret key. Share only in private with your trusted friend. Protect clipboard history. Cancel and regenerate if exposed. Valid for 10 minutes.
4. Guest selects Guest, pastes the invite, lists local IPs and chooses a matching address on the active network. Verify the destination with your friend before choosing Test & play. The initial 127.0.0.1 / ::1 settings are for same-PC tests only.
5. Both approve after link testing. Insert coins and press start. Disconnect and save diagnostics on both sides before creating a fresh invitation for a rematch. Remove any temporary network permissions after the test.
6. No relay or automatic port mapping. A direct route is required. Never disable the firewall or use DMZ. Restrict host permission to the specific program, interface, peer and UDP port. Switch hosts if necessary.

## Limitations

Short sessions of about ten minutes. Up to 8 frames of rollback, no run-ahead. Predicted video and audio may differ from confirmed outcomes. Real WAN performance, device compatibility and security against arbitrary adversaries remain unverified. Test-Direct.cmd runs two automated loopback matches, about three minutes total. No network settings are modified.