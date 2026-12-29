# CPS 17 • 日本版オンライン対戦 / Trial compatibility

通信版5。日本版の対象リビジョンだけを表示します。すべて実験版です。実戦済はハイパーストIIと3rdの旧版での確認を示します。今回の版は別PC・実回線で未確認です。日本版セットと親セットのZIPを自分で用意してください。日本版の内容をすべて含む親ZIPのみで起動できる場合もあります。ROM、BIOS、セーブは同梱も通信も行いません。

Use the specified revision and its parent. Fully merged sets can work. HSF2J and 3rd in an earlier build were tested over the Internet. Local results are short two-process tests, not a guarantee for other machines.

|基板|ゲーム|セット|親|版|確認範囲|
|---|---|---|---|---|---|
|CPS1|ストリートファイターII|sf2j|sf2|911210 B-13|ローカル試験|
|CPS1|ストリートファイターII ダッシュ|sf2cejc|sf2ce|920803|ローカル試験|
|CPS1|ストリートファイターII ダッシュターボ|sf2hfj|sf2hf|921209|ローカル試験|
|CPS2|スーパーストリートファイターII|ssf2j|ssf2|931005|ローカル試験|
|CPS2|スーパーストリートファイターII X|ssf2xj|ssf2t|940311|ローカル試験|
|CPS2|ハイパーストリートファイターII|hsf2j|hsf2|040202|旧版実戦・ローカル|
|CPS2|ストリートファイターZERO|sfzj|sfa|950727|ローカル試験|
|CPS2|ストリートファイターZERO2|sfz2j|sfa2|960430|ローカル試験|
|CPS2|ストリートファイターZERO3|sfz3j|sfa3|980904|ローカル試験|
|CPS2|ヴァンパイア|vampj|dstlk|940705|ローカル試験|
|CPS2|ヴァンパイア ハンター|vhuntj|nwarr|950316|ローカル試験|
|CPS2|ヴァンパイア セイヴァー|vsavj|vsav|970519|ローカル試験|
|CPS2|ヴァンパイア セイヴァー2|vsav2|vsav2|970913|ローカル試験|
|CPS2|ヴァンパイア ハンター2|vhunt2|vhunt2|970929|ローカル試験|
|CPS3|ストリートファイターIII NEW GENERATION|sfiiij|sfiii|970204|ローカル試験|
|CPS3|ストリートファイターIII 2nd IMPACT|sfiii2j|sfiii2|970930|ローカル試験|
|CPS3|ストリートファイターIII 3rd STRIKE|sfiii3nr1|sfiii3|990512 NO CD|旧版実戦済|

先行表示の推奨値と選択上限です。両者で異なる値を使用できます。数字はフレーム単位。

|セット|推奨|上限|注意点（オフライン版の過去の観測）|
|---|---:|---:|---|
|sf2j|1|2|2Fで予測画像の差は5264組中0件。|
|sf2cejc|1|2|2Fで予測画像の差は5264組中0件。|
|sf2hfj|1|2|2Fの差は4652組中3件。いずれも背景のスクロールで各1枚。|
|ssf2j|1|2|2Fの操作別試験と連続試験で予測画像が一致。|
|ssf2xj|1|2|2Fの差はKO後とリザルト画面で各1枚。|
|hsf2j|2|2|2Fで5048組中1件の差は床の模様に限定。|
|sfzj|0|1|1Fでも体力や得点表示に差が出るため表示の正確さを優先。|
|sfz2j|1|1|2Fでゲージ表示に差が出たため1Fを推奨。|
|sfz3j|1|1|2Fで被弾時の点滅に差が出たため1Fを推奨。|
|vampj|1|2|2Fで5114組の予測画像が一致。|
|vhuntj|1|1|2Fで予測画像に1件の差。1Fでは5547組が一致。|
|vsavj|1|1|2Fで輪郭色やゲージに差があり、1Fでは予測画像が一致。|
|vsav2|1|1|2Fで発動演出と点滅表示に差が出たため1Fを推奨。|
|vhunt2|1|1|2Fで発動演出と点滅表示に差が出たため1Fを推奨。|
|sfiiij|0|1|連続試験で1Fは床や背景の差が8件。2Fでは20件に増加。|
|sfiii2j|0|1|2Fでスーパーアーツゲージに1枚の差。1Fは一致。|
|sfiii3nr1|0|1|2Fで被弾時の体力・得点・ゲージに差があり、防御試験でも2件の差。|

CPS3は状態サイズ約10MB。1Fは処理時間に余裕がある場合の実験用。初代ZEROは1Fでゲージ等に差があったため0F推奨。他の2F選択可能な作品も、ハイパーストII以外は訂正を抑えるため1Fから。初期値は対戦中に自動変更しません。

## Reading the table

The second table lists recommended local run-ahead and the selectable maximum in frames, in that order. HSF2J starts at 2, SFZJ and CPS3 at 0, all others at 1. CPS3 at 1 is experimental. The historical offline observations in the last column do not measure online error rates. Use 0 to minimize extra speculative rendering. Rollback still predicts remote inputs at 0. Settings are independent per player.

### alpha.4 RC
3作品とも自動追跡を標準化。別PC間での1Fは未検証のため、一般推奨0F、1Fは実戦比較候補。保存方式は相手と異なっても構いません。CPS3 defaults to automatic tracking with full copy fallback. Test 1F independently on each PC.
