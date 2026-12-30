# CPS 17 low-latency play • v0.3.0-alpha.5

[日本語](README-ja.md) · [17 games and settings](GAMES.md) · [Changes](CHANGELOG.md) · [Build](BUILD.md) · [Terms](NOTICES.md)

Unofficial noncommercial Windows x64 derivative of FBNeo. A dedicated launcher focuses on 17 Japanese CPS1/2/3 revisions, offline play and direct rollback matches with a trusted peer. No matchmaking, relay or official support.

## Install once

1. Verify CPS17-alpha.5-win64.zip against SHA256SUMS.txt. Extract everything to a new short writable local NTFS path. Keep older builds separate. Leave the included matching source ZIP compressed.
2. Personally download the [official Python x64 ZIP](https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.zip). Put python-3.14.11-amd64.zip beside Setup-Python.cmd without renaming or extracting it. Installers, other versions and embeddable packages will fail verification.
3. Run Setup-Python.cmd. Windows PowerShell 5.1 and .NET verify SHA-256 and create an isolated runtime here. No admin or system Python changes are needed. After “Setup complete” you may move the Python ZIP away. Setup refuses to replace runtime. Retry in a fresh folder if necessary.
4. Requires D3D11, WASAPI and the [Microsoft Visual C++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist). Supply your own lawful game and parent ZIPs in roms, for example hsf2j.zip and hsf2.zip. No games, BIOS or game transfer included.

## Language and saved settings

Setup progress follows the preferred Windows language, with Japanese for Japanese and English otherwise. **The launcher opens in English on first use.** Run `Friend.cmd` and select **日本語** from the top-right **English** menu to switch to Japanese.

- `Friend.cmd` and `Simulate.cmd` share the language, ROM folder and volume. Use Browse to select an external directory. Short local ZIP paths can contain Japanese characters with or without spaces.
- Volume changes take effect **the next time a game starts**. Set 0% to mute offline and online play. System volume is unchanged.
- Each launcher remembers its own game, input device, input delay and audio hold. Start a game or close the launcher normally to save under `scratch`. Addresses and invitations are excluded. Keep settings and backups private.
- Enable **Borderless fullscreen** for a frameless match, or disable it to play in a window. To override the common settings, check **Set fullscreen/windowed mode and monitor for this game only** before selecting the mode and monitor. Unchecking restores the common settings. Run-ahead is always per game.

## Play offline and configure controls

You can import settings first if you have an older installation. Otherwise choose a game, select **Offline (F5 to set buttons)** and press F5. Bind P1 coin, start, four directions and six attacks on each PC, including the guest playing P2. Check your buttons and volume, adjust window placement and exit normally.

- Both seats use local P1 controls. If the status under the input section shows the intended profile, neither player needs to click Choose P1. Check the actual device offline.
- Close offline play. Select Import settings from previous Friend.cmd, choose the old configured launcher and check the items to import. You can select per-game P1 bindings even if the first offline launch has already created defaults. Groups replacing existing files start unchecked. Replaced files are backed up under scratch/import-backups. The old installation is unchanged.
- Import requires all 12 P1 bindings per title and keeps local P2 and game settings. Shared P1, window placement, display and run-ahead settings, ROM location and volume can also be selected when available. ROMs, addresses and invitations are never copied. Enabled shared P1 takes priority online.
- With Saved stick, use Choose P1 (.ini) once on a configured game file under scratch/offline/config/games. Use shared P1 saves a snapshot of all 12 bindings across games, invitations and restarts. Select again after changes with F5. Existing offline game files stay intact.
- Uncheck to use individual profiles with hsf2j as fallback. Keyboard mode ignores shared P1. Check your buttons before connecting.

## Connect directly

1. Use identical alpha.5 packages. Older invites are rejected. Select your local bind address and IPv4 or IPv6. Start with delay and audio hold at 0F. Choose run-ahead locally per game.
2. Host chooses the game, seat, reachable host address and UDP port (default 38720). IPv4 NAT may require forwarding to the host PC. Check inbound rules for this copy of runtime/python.exe, restricted to the expected peer and port. IPv6 needs reachable addresses and appropriate inbound rules. Double NAT and carrier NAT can prevent direct play. Never disable the firewall.
3. Host creates a single-use invitation valid for ten minutes. Send privately to a trusted peer. It contains an IP and temporary key. Avoid public posts and clipboard sync. Guest pastes, verifies the selected game, endpoint and seat. Both use **Test & play** at the bottom. Host approves only the intended peer. Confirm the connection report.
4. Use Disconnect / cancel to leave. Sessions end at 108,000 frames (about 30 minutes). Create and paste a fresh invite for each rematch. Auto-save local log or save manually. Put both Saved-Logs JSONs for the same match_id into 04-Logs and run Compare-Logs.cmd. No automatic upload. Never share private settings or invitations.

## Performance and limits

Borderless D3D11 with VSync off and queue depth one reduces display waiting. Tearing is possible. Display and monitor preferences are shared unless overridden per game. Each player controls run-ahead independently. Simulate.cmd is for localhost. Its artificial RTT never applies to Friend.cmd.

Missing remote inputs are predicted and corrected by replaying up to eight frames. Run-ahead renders future video and restores the ordinary state. Motion may be corrected and video can lead audio. CPS3 automatically tracks writes where available with full snapshots as fallback. Full mode is for diagnosis. Check storage=watch, positive watch_scans and watch_fallback=0 in logs.

Earlier alpha.4 Internet play on two PCs was reported smooth with both players at 1F for all three SFIII games and 2F for Hyper SFII. Start CPS3 at 0F. Try 1F with sufficient headroom and revert only on the slower PC if needed. Results depend on hardware and network.

Noncommercial only. Publish changes and include matching sources and verbatim terms. No fundraising. Never redistribute your configured folder or downloaded runtime.
