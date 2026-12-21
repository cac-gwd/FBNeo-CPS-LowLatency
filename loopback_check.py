"""Two actual HSF2J fights over loopback. No game data is saved."""
from pathlib import Path
import os, sys, multiprocessing as mp, json
from loopback_pair import start

FRAMES = 4300
# HSF2J, controls(1..), one neutral frame for D1. These are framebuffer
# CRC32 values from the independent, unpredicted run, indexed from 1.
SCENES = {
    1800: (1184024107, 'リュウとケンの選択'),
    2000: (2719150666, '対戦前の VS 画面'),
    2200: (2931420105, 'ケンのパンチ'),
    2400: (1804076692, 'リュウの被弾後'),
    3000: (2319960650, '両者の体力減少'),
    3800: (1658091671, 'ケンの勝利・ボーナス'),
    4200: (1362897421, '次ラウンドの攻防'),
}

def verify(row):
    if row['frames'] != FRAMES or row['paint'] != FRAMES or row['fail']:
        raise RuntimeError('描画フレームの不足または Present 失敗')
    if not row['checks'] or not row['rollbacks'] or min(row['inputs']) <= 0:
        raise RuntimeError('入力・ロールバック・同期の記録不足')
    images={int(k):v for k,v in row['images'].items()}
    differences=[]
    for f,(crc,scene) in SCENES.items():
        displayed,final = images[f]
        if final != crc:
            raise RuntimeError(f'{f}F 確定画像が基準と異なります {scene}')
        if displayed != crc:
            differences.append(f)
    # A one-frame speculative display change is not a desync. Require
    # actual attack, post-KO and next-round frames on both render paths.
    row['display_differences']=differences
    if len(set((2200,2400,3000)).difference(differences))<2 or 3800 in differences or 4200 in differences:
        raise RuntimeError('対戦中の表示画像を十分に確認できませんでした')
    if differences:
        print(f"P{row['role']+1} 表示予測に一時差あり {differences}F（確定後は一致）",flush=True)

def main():
    root=Path(__file__).resolve().parent
    if not os.environ.get('RB_ROM_DIR'):os.environ['RB_ROM_DIR']=str(root/'roms')
    if not all((Path(os.environ['RB_ROM_DIR'])/f).is_file() for f in ['hsf2.zip','hsf2j.zip']):
        sys.exit('ROMフォルダーに hsf2.zip と hsf2j.zip が必要です。')
    results=[]
    (root/'scratch').mkdir(exist_ok=True)
    dest=root/'scratch'/'loopback-check.json'
    print('ハイパーストII 自動対戦  リュウ vs ケン（操作不要）',flush=True)
    print('IPv4 と IPv6 の順に2回実行します。全体で約3分です。',flush=True)
    print('各回、起動・通信確認の後、約30秒でキャラ選択、約37秒で攻防に入ります。',flush=True)
    for seat,addr in enumerate(('127.0.0.1','::1')):
        family = 6 if seat else 4
        print(f'\n[{seat+1}/2] IPv{family}  自動対戦中 …  {FRAMES}F（約72秒）',flush=True)
        record=dict(family=family,hostSeat=seat+1,frames=FRAMES,match=False)
        results.append(record)
        try:
            x=start(addr,seat,1,FRAMES,dict(rtt=100,loss=1,jitter=8,check_images=list(SCENES)))
            if not x['match'] or len(x['results'])!=2:raise RuntimeError('確定履歴が一致しません')
            record['peers']=[{k:r[k] for k in ('role','frames','checks','maximum','rollbacks','fps','interval','fail','paint','audio','preflight','inputs','images','digest','diagnostic')} for r in x['results']]
            for row in record['peers']:verify(row)
            record['match']=True
            print(f'IPv{family} OK   両画面で攻防、KO後、次ラウンドと確定履歴を確認しました。',flush=True)
        except Exception as ex:
            record['error']=type(ex).__name__
            print(f'IPv{family} で試験が完了しませんでした。下のエラーを確認してください。',flush=True)
            raise
        finally:
            dest.write_text(json.dumps(results,indent=2),encoding='utf8')
    print('自動対戦完了  記録は scratch/loopback-check.json にあります。',flush=True)

if __name__=='__main__':
    mp.freeze_support()
    main()
