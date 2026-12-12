# FBNeo CPS低遅延版

FinalBurn Neoをベースにした非公式のWindows x64版です。標準CPS1、CPS2、CPS3で、D3D11の描画が完了したフレームを同じ `RunFrame` 内でPresentできるようにしました。アプリ内のQPC計測機能も含みます。

## 起動

1. Windows x64版ZIPを展開し、利用権限のあるFBNeo対応のROMセットをZIPのまま `roms/` に置きます。分割セットには親セットも必要です。
2. **Play-FBNeo.cmd** を実行し、**F6** でゲームを選びます。追加したROMが表示されなければ **Scan ROMs** を押します。
3. **Alt＋Enter** でボーダーレスに切り替えられます。ボタン割り当ては **F5**。**Misc → Save input mapping now** で保存できます。

出荷時の設定はD3D11、VSync OFF、WASAPI 48 kHz、ランアヘッド無効です。同一フレーム内Presentはこの条件のウィンドウまたはボーダーレスで有効になります。表示経路はOS・モニター・ドライバーに依存します。標準CPS1に含まれないCPS1 QSound・CPS1 Genericや、ほかのハードウェアでは従来のPresent順序を使用します。

## ソースと差分

上流は [FinalBurn Neo](https://github.com/finalburnneo/FBNeo) のコミット [ee9f71b](https://github.com/finalburnneo/FBNeo/commit/ee9f71ba88c8597d7defd566babc321761bba740) です。リリースの **Source code (zip)** に対応するソース一式が入っています。**fbneo-upstream-ee9f71b.patch** は同じ上流コミットからエミュレーター本体への全変更をまとめたパッチです。上流の作業ツリーで `git apply --check fbneo-upstream-ee9f71b.patch`、続けて `git apply fbneo-upstream-ee9f71b.patch` で適用できます。

Windows x64版はMSYS2のMINGW64シェルでビルドできます。`make`、`perl`、`mingw-w64-x86_64-gcc` を導入し、ソースの最上位で次を実行します。

```sh
make -j4 mingw BUILD_X64_EXE=1 SKIPDEPEND=1 RELEASEBUILD=1
```

成果物は `fbneo64.exe` です。配布版の初期設定と起動バッチはソース内の `cps-low-latency/` にあります。

## 確認した動作

HSF2、ストIIダッシュターボ、ストIII 3rd STRIKEの日本版で確認しました。3rd STRIKEでは描画準備完了からPresent開始までの中央値が16.124 msから0.011 msに短縮しました。アプリ内部の計測値であり、物理ボタンから画面が変化するまでの測定は今後の検証項目です。

FBNeoのライセンス全文はバイナリZIP内の `license.txt` と、ソース内の `src/license.txt` にあります。ROMやCHDは同梱していません。
