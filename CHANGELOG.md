# v0.3.0-alpha.3 RC · experimental/rollback-netplay

Based on public alpha.2 commit `acbdf5ef40a4e89081ad97162b292aa3e7cd9f4e`. The internal build identifier in the paired archives is `03a1d7ee570a18855865c04e82a66cf2447460ed`. It identifies the source used for the private build. Use the public commit permalink for browsing this snapshot. These identifiers belong to separate histories. All build inputs and player code match the RC source archive. Repository documentation is expanded here. External inputs are pinned in [sources.lock](sources.lock) and described in [BUILD.md](BUILD.md).

- Kept the 17 Japanese revisions, authenticated direct UDP, peer approval, local controls, saved placement, diagnostics and 8-frame correction window. Use the same alpha.3 binaries on both ends. Protocol version 5 alone is insufficient.
- Added independent per-game display prediction after the ordinary frame, restore before advancing, a monitor selector, borderless D3D11 and per-game display preferences. No extra network frames or predicted audio are sent.
- Expanded post-session diagnostics and comparison. The friend launcher omits standalone development simulators. No matchmaking or relay. No changes to third-party runtime dependencies.
- Local two-process checks only for this build. Other computers, devices and real Internet paths remain unverified. Short frame hitches, incorrect predicted pictures, differences in submitted audio and intermittent budget overruns remain possible. Each session ends at 108,000 frames or earlier on disconnect. Save diagnostics before starting another session.

## 日本語

alpha.2 の17作品と直接接続を維持し、表示専用の先行実行、画面とモニターの選択、ゲーム別保存、終了後の診断項目を追加しました。試験専用の起動経路は友人用画面から外しています。通信版番号が同じでも旧版との混在は避けてください。両者に同じ実行版を用意します。別PC間の実回線試験は未実施です。1回の対戦は最大108,000フレームで、終了後にログを保存してから新しい招待を作ります。

同梱 ZIP の SOURCE-REVISION.txt はビルド元の内部識別子です。公開コミットでは説明文書を追加し、第三者依存物は取得先と検証値で管理します。対応するソース一式は別添のソース ZIP にあります。
