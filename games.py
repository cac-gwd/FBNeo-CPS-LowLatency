"""The verified Japanese revisions are the only permitted game IDs."""
import json, csv, os, struct, zipfile, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
with (ROOT/'cps-low-latency/ra-games.csv').open(encoding='utf-8-sig',newline='') as src:
    _rows={r['Id']:r for r in csv.DictReader(src)}
GAMES={i:_rows[i] for i in 'hsf2j ssf2xj sfz3j sfiii3nr1 vsavj sf2hfj sf2j sf2cejc ssf2j sfzj sfz2j vampj vhuntj vsav2 vhunt2 sfiiij sfiii2j'.split()}
with (ROOT/'cps-low-latency/ra-versions.csv').open(encoding='utf-8-sig',newline='') as src:
    EN={r['Id']:r['TitleEN'] for r in csv.DictReader(src) if r['Id'] in GAMES}
INDEX=json.loads((ROOT/'rom-index.json').read_text(encoding='ascii'))
STATUS={i:'local' for i in GAMES}
STATUS['hsf2j']=STATUS['sfiiij']=STATUS['sfiii2j']=STATUS['sfiii3nr1']='internet'

def allowed(game):
    if game not in GAMES or STATUS[game] in ('blocked','untested'):
        raise ValueError('game')
    return game

def archives(game):
    return tuple(dict.fromkeys([game+'.zip',GAMES[allowed(game)]['Parent']+'.zip']))

def missing(folder,game):
    # Merged sets can contain clones inside the parent archive.
    if any((folder/x).is_file() for x in archives(game)):return []
    return list(archives(game))

def missing_parts(folder,game):
    found=set()
    for name in archives(game):
        if (folder/name).is_file():
            with zipfile.ZipFile(folder/name) as z:
                found.update((f.file_size,f.CRC) for f in z.infolist())
    return [f for f,size,crc in INDEX[game] if (size,crc) not in found]

def fingerprint(w):
    game=w.game
    count=struct.unpack_from('<I',w.buf,200)[0]
    if not 1<=count<=240:raise ValueError('rom')
    wanted=list(struct.iter_unpack('<II',w.buf[208:208+8*count]))
    if sorted(wanted)!=sorted((s,c) for _,s,c in INDEX[game]):raise ValueError('rom')
    ids={}
    for name in archives(game):
        path=w.rom/name
        if not path.is_file():continue
        with zipfile.ZipFile(path) as z:
            for item in z.infolist():
                k=item.file_size,item.CRC
                if k in wanted:
                    digest=hashlib.sha256(z.read(item)).digest()
                    if ids.setdefault(k,digest)!=digest:raise ValueError('rom')
    h=hashlib.sha256((game+':'+GAMES[game]['Revision']).encode())
    for k in wanted:h.update(ids[k])
    return h.digest()
