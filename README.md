# CPS 17 direct play • v0.3.0-alpha.4 candidate

Independent noncommercial Windows x64 test build. Hold distribution until the corresponding changes are public and all terms have been met. Keep both ZIPs, SHA256SUMS.txt, the matching SOURCE-REVISION.txt and [notices](NOTICES.md) together. See [build steps](BUILD.md), [games](GAMES.md) and [日本語](README-ja.md).

1. Both players extract the same build to separate writable NTFS folders. Keep previous versions. Windows x64, D3D11, WASAPI and the Microsoft Visual C++ x64 runtime are required. Python is included. Put your own archives in roms (start with hsf2j.zip and hsf2.zip). No games are provided or sent.
2. Run Friend.cmd, select English. Import settings from a previous Friend.cmd or open Offline, press F5, set P1 coin, start, directions and six buttons on each PC, exit normally. Select Saved stick for either seat. Game-specific profiles take precedence over the hsf2j fallback.
3. Use direct IPv4 or IPv6. Select your local interface. Host enters the reachable address and UDP port 38720, shares a single-use invitation privately, then starts Test & play. Invite contains an IP and a temporary key. Avoid clipboard sync. Guest pastes, verifies both addresses and starts Test & play. Host approves the expected peer only. Verify quality before starting. No relay. Keep any host network permissions narrow and remove them after testing.
4. For HSF2J try 2F run-ahead, 0F input delay, 0F audio hold and borderless. Each player may reduce prediction separately. Try 1F or 0F for visual corrections. Try 1F input delay for unstable links. Start CPS3 at 0F. No automatic adjustment. Real Internet play on this build remains unverified.
5. Disconnect or wait for the session limit (about 30 minutes). Save both diagnostic JSON files before a new invitation or exit. Place paired files in 04-Logs and run Compare-Logs.cmd. To revert, both exit and run the previous build from its own folder.

## Experimental source snapshot

This branch tracks the source for a private Windows x64 test. It does not distribute a playable build, ROMs, or a relay service. Changes since alpha.3 and the match between this checkout and the complete source package are documented in [CHANGELOG.md](CHANGELOG.md). A GitHub source download does not contain the third-party archives included with the separate companion source ZIP. See [component terms](NOTICES.md) and the [original license](src/license.txt).

Run-ahead changes the local picture only. A predicted action can be corrected even if all confirmed hashes agree. Audio already submitted to the device cannot be recalled. A player who reaches a frame boundary earlier may need to predict further. This can affect either seat. Sound or picture differences do not by themselves diagnose desynchronization. Compare both players' logs before changing settings.

## Alpha 4
Use the same alpha.4 kit on both PCs. Old invites are rejected. Borderless and monitor preferences are shared unless overridden for a game. Simulate.cmd is loopback only, with editable RTT from 0 to 200 ms. Direct matches never inherit it. Match summaries are saved locally to Saved-Logs on exit from play unless unchecked. Manual export remains available. Pair the two seat files in 04-Logs.

For CPS3 try 1F only after checking performance. Keep full copy unchecked for automatic write tracking. Check storage=watch, watch_scans>0 and watch_fallback=0. A switch to full reports fallback_reason and fallback_frame. Present intervals are software timestamps, not pixel latency. The 108,000-frame cap remains.
