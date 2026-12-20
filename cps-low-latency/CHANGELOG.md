# v0.2.0-preview

## CPS1 · CPS2 · CPS3 only / CPS専用版

This unofficial Windows x64 preview focuses on low-latency offline CPS play. Non-CPS arcade boards, consoles, CD systems and online play from the previous package are outside this edition. Extract the **Windows x64 ZIP** into a new folder and run `Play-FBNeo.cmd`. No games or BIOS are included.

- Keep the previous preview’s same-RunFrame D3D11 presentation with supported run-ahead. Choose 0F, 1F or 2F per game.
- Search by title or revision and save settings in English or Japanese. 946 candidate sets, 506 launcher identifiers and 17 tested recommendation profiles.
- Restore QSound gain on state load. Keep a backup when saving over a damaged profile.
- Predictions can briefly differ in backgrounds, gauges or hit flashes. Try 0F for accuracy. Untested sets and PC performance vary.

低遅延のオフラインプレイに特化し、今回から**CPS1・CPS2・CPS3専用**になりました。旧版の非CPS基板・家庭用機・CD・ネット対戦は対象外です。Windows x64版ZIPを新しいフォルダーに展開し、`Play-FBNeo.cmd` を起動してください。ゲームやBIOSは含みません。

- 前版のD3D11同一RunFrame内Presentを、対応するランアヘッド使用時にも維持。ゲーム別に0F・1F・2Fを選べます。
- 日英設定画面でゲーム名や版を検索して設定を保存できます。候補946セット、起動画面の識別情報506件、推奨設定を検証したのは17作品です。
- ステート復元時のQSoundゲインを修正し、破損設定の保存時に元ファイルを退避します。
- 背景、ゲージ、被弾時の点滅などに一時的な予測差が出る場合があります。気になる場合は0Fをお試しください。未検証セットの動作やPCごとの性能は保証していません。

[English guide](https://github.com/cac-gwd/FBNeo-CPS-LowLatency/blob/v0.2.0-preview/README.md) · [日本語ガイド](https://github.com/cac-gwd/FBNeo-CPS-LowLatency/blob/v0.2.0-preview/README-ja.md) · [Candidate sets / 対応候補](https://github.com/cac-gwd/FBNeo-CPS-LowLatency/blob/v0.2.0-preview/cps-low-latency/supported.csv)

The Windows ZIP includes the matching full source and license notices. / Windows版ZIPに対応ソースとライセンス表示を同梱しています。
