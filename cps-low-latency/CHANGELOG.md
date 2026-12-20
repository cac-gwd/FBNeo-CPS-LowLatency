# v0.2.0-preview · FBNeo CPS Low Latency for Windows

**Pre-release / 非公式プレリリース** · Windows x64 · Based on FBNeo 1.0.0.03

## Changes since v0.1.0-preview

- Keep same-RunFrame D3D11 presentation with supported run-ahead. Same-frame presentation itself shipped in the previous preview.
- Choose 0F, 1F or 2F per game. Follow recommendations for 17 tested Japanese ROM sets or keep your own override.
- Switch between English and Japanese in the launcher and run-ahead menu. Search, filter and sort by game and version. 506 identifiers are catalogued, not 506 verified games.
- Restore CPS2 QSound gain after state load. Preserve launch failure codes and keep a copy of damaged profiles on save.
- The development baseline completed four 54,000-frame runs on one PC. After startup, one draw was skipped in Hyper Fighting. No Present calls failed in those tests. This is not a measurement of physical latency.

## 前版からの変更

- 前版のD3D11同一フレーム内Presentを対応ゲームのランアヘッド使用時にも維持。
- 検証済み日本版17セットに推奨値を提供。0F・1F・2Fの個別指定と保存に対応。
- 起動画面とランアヘッドメニューを日英切り替え式に変更。ゲーム名検索、基板絞り込み、並べ替え、版の識別に対応。識別情報506件すべてを検証したわけではありません。
- CPS2のステート復元時にQSoundゲインを反映。起動エラーコードの保持、破損設定の退避に対応。
- 開発基準版では1台のPCで4作品を各54,000フレーム試験。起動後300枚を除くとダッシュターボで描画省略1件、Present失敗0件。物理入力から表示までの遅延を測定した試験ではありません。

## Scope and limitations / 制約

- Predictions may briefly differ on backgrounds, gauges or hit flashes. Unverified sets can behave differently. Use 0F if needed. Timing depends on the PC, monitor and display path.
- 予測画像には背景・ゲージ・被弾点滅等の一時的な違いがあり得ます。未検証版は動作未確認です。必要に応じて0Fで比較してください。表示遅延は環境に依存します。
- Extract to a new folder and run Play-FBNeo.cmd. / 新規フォルダーに展開し、Play-FBNeo.cmdを起動してください。
## CPS offline edition / CPS専用オフライン版

- This package focuses on CPS1, CPS2 and CPS3. Other boards, home consoles (including GBA), CD systems, online play, memory card controls, CHM and external SDK bundles are outside its scope. Software scalers are limited to Plain and AdvanceMAME Scale2x/3x. Use F6 to browse CPS drivers. No manufacturer or replacement BIOS is included.
- 本プロジェクトの目的と配布方針に合わせ、対象をCPS1・CPS2・CPS3に限定しました。他基板、家庭用機（GBAを含む）、CD、ネット対戦、メモリーカード操作、CHM、SDK一式は対象外です。ソフトウェア拡大はPlainとAdvanceMAME Scale2x/3xに限定。ローカル2人対戦、ゲーム別設定、セーブステートを維持。純正・代替BIOSとも同梱しません。
- The long runs noted above used the personal development build. 本配布候補の試験と開発版の長時間試験は別です。
