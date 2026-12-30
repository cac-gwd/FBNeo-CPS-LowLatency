# CPS 17 • v0.3.0-alpha.5 • Distribution / 配布条件

This unofficial noncommercial derivative is independent of the upstream authors, Microsoft and game publishers. No endorsement. Preserve original notices and disclaimers. Each component retains its own terms. Read [FBNeo including Final Burn](src/license.txt), [legacy MAME](cps-low-latency/licenses/MAME-legacy.txt) and [CPS credits and component inventory](cps-low-latency/THIRD-PARTY.md).

- Publish all changes, include the complete corresponding sources with every modified binary, and allow derivatives under applicable conditions. No sale, rental, profit, commercial activities or donation solicitation. No game assets, BIOS or ROMs provided. The dedicated source ZIP accompanies the Windows binary inside its archive. Do not omit it.
- fbneo64.exe derives from the CPS preview, Team FB Neo, Dave, Nicola Salmoria, MAME team and contributors. See [changes](CHANGELOG.md), all original file headers and cps-low-latency/licenses. Core notices are embedded. Scale2x/3x use the alternative noncommercial grant with full source and permission for derivatives. The included GPL texts preserve upstream references. GCC runtime libraries use the Runtime Library Exception. The included MinGW-w64 notice covers the toolchain components. Windows system libraries are external.
- queue.dll includes selected [GGPO sources](https://github.com/pond3r/ggpo/tree/7ddadef8546a7d99ff0b3530c6056bc8ee4b9c0a) and an adapter. GroundStorm Studios LLC 2009–2019. Preserve [MIT notice and disclaimer](ggpo/LICENSE).
- rbcrypto.dll includes a local bridge and statically linked [libsodium 1.0.22](https://download.libsodium.org/libsodium/releases/), Frank Denis 2013–2026. Retain [ISC notice](sodium.LICENSE). The upstream source and signatures accompany this version. Build and verification inputs are listed in sources.lock.

## Separately obtained runtime / 各自が取得する実行環境

No CPython binaries, Python libraries, Tcl/Tk payload, Python extension modules or Microsoft VC redistributables are shipped. Setup-Python.cmd checks an independently acquired [PSF 3.14.11 Windows ZIP](https://www.python.org/ftp/python/3.14.11/), selects unmodified files by digest and adds an isolation path file. See [PSF terms](third-party/Python-LICENSE.txt), [Windows code conditions](third-party/Windows-CRT.txt) and runtime/LICENSE.txt after setup. The Windows terms require downstream agreement for redistribution of Microsoft code. Do not redistribute the resulting folder.

The third-party directory retains reference notices for local Python dependencies, including HACL*, Tcl/Tk 9.0.5.0, libtommath, Tcl zlib, libffi 3.4.4, mpdecimal 4.0.0, bzip2 1.0.8, XZ 5.2.5, zlib-ng 2.2.5 and Zstandard 1.6.0. These are external runtime dependencies. No automatic download or installer is bundled.

非公式・非営利限定。販売・貸与・収益化・寄付募集は禁止です。改変を公開し、完全な対応ソース、原文、著作権表示、免責を保持し、各条件に沿った派生を認めます。ゲーム類の提供はありません。Python、Tcl/Tk、Microsoft 再頒布パッケージは各自で取得する外部環境です。セットアップ後のフォルダーを第三者に渡さないでください。Microsoft該当コードを再配布する場合は受領者の同意等、追加条件が適用されます。
