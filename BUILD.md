# Windows x64 build • v0.3.0-alpha.5

## 日本語

1. CPS17-alpha.5-source.zip を新しい短い NTFS パスに展開します。単独版と Windows ZIP 内の同名ファイルは同一です。GitHub 自動生成版には libsodium ソースアーカイブはありません。
2. MSYS2 MINGW64、make、perl、GCC、binutils、Windows PowerShell と tar を準備。MINGW64 シェルでこのフォルダーから `sh build-rollback.sh` を実行。ヘッダー変更後は新しい作業先を使います。
3. sources.lock の sodium-1022.tar.gz のURLから公式 MinGW アーカイブを別途取得し、指定の名前で scratch に保存。SHA-256 と署名を照合し、同じ MinGW64 の bin を PATH に置いた PowerShell で `.\build-direct.ps1` を実行します。同梱の sodium-src.tar.gz は対応する上流ソースです。
4. 起動時は [導入手順](README-ja.md) に従い Python の公式 ZIP を個別に取得します。ビルドに Git は不要です。両者で同じバイナリを使用します。ツールの差で rbcrypto.dll の照合値が変わったら利用を止め、入力とツールを調査します。

## English

Extract the dedicated source archive to a new writable local NTFS path. GitHub-generated archives omit upstream archives. No game data or Git is needed for compilation. Use MSYS2 MINGW64 with make, perl, GCC (tested 16.2.0 Rev7), binutils, PowerShell and tar. Run `sh build-rollback.sh` here to build fbneo64.exe and queue.dll. Always rebuild in a fresh tree after header changes.

Download the official MinGW archive identified by sources.lock as scratch/sodium-1022.tar.gz. Verify its SHA-256 and both sodium signatures against the [upstream key](https://doc.libsodium.org/installation). The complete upstream source is included as scratch/sodium-src.tar.gz. With the same MinGW64 bin on PATH run `.\build-direct.ps1` in PowerShell. This links the local bridge to the official static x64 library. Check rbcrypto.dll against the digest in direct.py. Investigate toolchain or archive differences before using a different pin. Keep verification enabled. Use identical builds on both PCs.

Follow [runtime setup](README.md) in the built folder. Run `runtime\python.exe -I -B -X utf8 transfer_checks.py` to test imports. Check `runtime\python.exe -I -B -X utf8 launcher_checks.py` and `runtime\python.exe -I -B -X utf8 front.py --test`. For maintainers only, a clean committed checkout with build outputs can run `python -B package_alpha.py CACHE` with Python 3.9+ and Git. CACHE contains the exact inputs at paths from sources.lock, including the PSF ZIP used solely to verify runtime-files.sha256. Never publish this cache or your configured folder. See [notices](NOTICES.md).


## 配布物の照合 / Verifying a rebuild

`SOURCE-REVISION.txt` は専用ZIPの元コミットです。ソースZIPの展開後、ビルド用の `scratch/sodium-1022.tar.gz` は別途用意します。ビルド時刻や PE ヘッダーの差があるため、再ビルドの評価では実行コードとファイル全体を分けて照合してください。ゲームの起動前に設定引き継ぎを試す場合はセットアップ後に `runtime\python.exe -I -B -X utf8 transfer_checks.py` を実行します。

The dedicated ZIP identifies the source commit in `SOURCE-REVISION.txt`. Keep the published files unchanged. Compare the PE code sections separately from timestamp and checksum differences. A successful rebuild does not make two independently built clients interchangeable online.
