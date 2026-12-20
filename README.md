# FBNeo CPS Low Latency for Windows

**CPS1, CPS2 and CPS3 only.** See [supported.csv](cps-low-latency/supported.csv) for 946 working-flag driver entries including variants. The launcher identifies 506 sets. Only 17 have verified profiles. Inclusion does not guarantee compatibility. Other boards, home consoles, CD and online play are outside this edition.

**v0.2.0-preview · Windows x64 · unofficial, offline build**  
[日本語](README-ja.md) · [Releases](https://github.com/cac-gwd/FBNeo-CPS-LowLatency/releases) · [Official FBNeo](https://github.com/finalburnneo/FBNeo)

An independent modification of FinalBurn Neo focused on offline CPS fighting games. Team FB Neo did not publish or endorse this build. No game ROMs, manufacturer BIOS images, CHDs or personal settings are supplied. No replacement firmware is included. Use only game files you have the right to use.

This unofficial Windows x64 edition aims to reduce input latency. Non-CPS arcade boards and consoles in the previous preview are no longer included. Use a keyboard, gamepad or arcade stick, play local two-player games where supported, and save or load states. Online play is unavailable. When upgrading, extract into a new folder and keep your previous installation separate.

## Play

1. On Windows 11 x64, download the **Windows x64 ZIP** and extract the entire folder to a short writable path. The source archive is for developers. Windows PowerShell 5.1, .NET Framework, graphics and sound drivers are required. No Python or MSYS2 is needed to play.
2. Put compatible game archives in `roms/` beside `Play-FBNeo.cmd`. Keep the ZIP or 7z files intact. Split sets need parent archives. Some games require separately supplied BIOS or other data. An archive filename alone does not guarantee a complete set.
3. Run **Play-FBNeo.cmd**. Choose English or 日本語 at the top right, search by title, region, revision or ROM ID, and choose **Save and launch**. Save remembers the language. This affects the launcher and run-ahead menu. Other FBNeo menus retain upstream language support.
4. Use **F5** to assign P1/P2 controls, including coin and start. Use **Misc → Save input mapping now** to keep your mapping. **F6** opens the built-in game browser. Select the exact child set under its parent. Rescan ROMs if necessary. **Alt+Enter** toggles full screen. Direct execution of fbneo64.exe bypasses launcher options.

## Recommendations

**Recommended** is the tested value for an exact set. **Setting** shows the current choice. “Recommended (1F)” follows the table. “1F” fixes the depth even if the recommendation changes. Choose 0F to disable prediction, 1F for a one-frame preview, or 2F for a two-frame preview at higher CPU cost. Use **Use recommended** then save to reset one entry. **Restore all recommendations** asks for confirmation and clears all overrides, including the default for unverified CPS2 games.

The catalog has 506 identifiers. Only the 17 exact sets below were evaluated on the development system. Only catalogued local sets appear in the launcher alongside the verified sets. Use F6 for other supported sets. Other revisions and regions do not inherit a verified badge. Unverified eligible CPS2 games start at 0F unless you set an override or change their default. Unverified CPS1/CPS3 sets remain at 0F.

| Game | Board | ROM ID | Japan revision | Recommended |
|---|---|---|---|---:|
| Street Fighter II: The World Warrior | CPS1 | sf2j | 911210 B-13 | 2F |
| Street Fighter II': Champion Edition | CPS1 | sf2cejc | 920803 | 2F |
| Street Fighter II' Turbo: Hyper Fighting | CPS1 | sf2hfj | 921209 | 2F |
| Super Street Fighter II: The New Challengers | CPS2 | ssf2j | 931005 | 2F |
| Super Street Fighter II X: Grand Master Challenge | CPS2 | ssf2xj | 940311 | 2F |
| Hyper Street Fighter II: The Anniversary Edition | CPS2 | hsf2j | 040202 | 2F |
| Street Fighter Zero | CPS2 | sfzj | 950727 | 0F |
| Street Fighter Zero 2 | CPS2 | sfz2j | 960430 | 1F |
| Street Fighter Zero 3 | CPS2 | sfz3j | 980904 | 1F |
| Vampire: The Night Warriors | CPS2 | vampj | 940705 | 2F |
| Vampire Hunter: Darkstalkers' Revenge | CPS2 | vhuntj | 950316 | 1F |
| Vampire Savior: The Lord of Vampire | CPS2 | vsavj | 970519 | 1F |
| Vampire Savior 2: The Lord of Vampire | CPS2 | vsav2 | 970913 | 1F |
| Vampire Hunter 2: Darkstalkers Revenge | CPS2 | vhunt2 | 970929 | 1F |
| Street Fighter III: New Generation | CPS3 | sfiiij | 970204 | 1F |
| Street Fighter III 2nd Impact: Giant Attack | CPS3 | sfiii2j | 970930 | 1F |
| Street Fighter III 3rd Strike: Fight for the Future | CPS3 | sfiii3nr1 | 990512 NO CD | 1F |

## Timing and limits

- The previous preview already presented a completed frame during the same RunFrame call. D3D11 windowed and borderless output can now keep that order with supported run-ahead. The supplied configuration uses VSync off and WASAPI 48 kHz. Tearing is possible. Actual display composition depends on Windows, drivers and monitor.
- Input acquisition was measured after pacing, close to emulation. The existing order is retained. Preview frames reuse current input and restore the committed state. The game does not intentionally run faster. Audio follows the committed timeline.
- Tests compared predicted images with later committed images at matching frame numbers, plus game memory, state and PCM where available. Predictions can disagree on backgrounds, flashes, gauges and other animation. Choose 0F if accuracy or audio alignment matters most.
- Four 54,000-frame tests on one PC used the development baseline. One post-startup frame was skipped in Dash Turbo. No Present call failed in those runs. The packaged build has separate compatibility changes listed in the changelog. App timing ends before physical display. No fixed input-to-photon result is promised.

## Upgrade and recovery

Extract into a **new folder**. Back up your old config, mappings and saves. Keep the new launcher files together. Copy only your own compatible per-game files from config/games and place your own archives in roms. The previous preview had no recommendation profile. See [CHANGELOG.md](cps-low-latency/CHANGELOG.md) for excluded drivers and filters. Do not replace the new defaults with a full old INI. Recheck device bindings. To reset just run-ahead and language, close FBNeo and rename config/runahead.ini. Invalid profiles fall back to recommendations and 0F for unverified sets. Saving preserves a separate damaged copy.

## Build and legal

Use the matching full source ZIP. In a clean MSYS2 MINGW64 shell install make, perl and mingw-w64-x86_64-gcc. Run `make -j4 mingw BUILD_X64_EXE=1 SKIPDEPEND=1 RELEASEBUILD=1` from the source root. Use a fresh tree when headers change. Place fbneo64.exe next to the files from cps-low-latency, plus the unmodified src/license.txt. In the player ZIP see BUILD.txt for the corresponding revision and checksum.

Non-commercial use only. No fundraising for this derivative. Preserve the full license, credits and applicable notices, publish modifications and supply the complete corresponding source with any redistribution. See license.txt (src/license.txt in source), [THIRD-PARTY.md](cps-low-latency/THIRD-PARTY.md) and licenses/. Credits include Team FB Neo, Dave, Nicola Salmoria, MAME contributors, Karl Stenerud and the component authors listed there.
