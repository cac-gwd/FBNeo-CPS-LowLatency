"""Rebuild the small preflight index from public FBNeo driver metadata only."""
import re,json,csv
from pathlib import Path
base=Path(__file__).resolve().parent
out={}
with (base/'cps-low-latency/ra-games.csv').open(encoding='utf-8-sig',newline='') as src:
 for row in csv.DictReader(src):
    key=row['Id']
    b=row['Board'].lower()
    srcdir='cps3' if b=='cps3' else 'capcom'
    cpp=(base/f'src/burn/drv/{srcdir}/d_{b}.cpp').read_text(encoding='utf8',errors='replace')
    flat=cpp.replace('\\\n',' ')
    block=re.search(r'(?i) '+key+r'RomDesc\[\]\s*=\s*\{(.*?)\};',cpp,re.S)[1]
    for macro in re.findall(r'^\s*(SFIII\w+_FLASH)\s*$',block,re.M):
        block=block.replace(macro,re.search('#define '+macro+r'\s+([^\n]+)',flat)[1])
    req=[]
    for name,size,crc,flags in re.findall(r'\{\s*"([^"]+)"\s*,\s*(0x\w+)\s*,\s*(0x\w+),([^}]+)\}',block):
        if 'BRF_OPT' not in flags and 'BRF_NODUMP' not in flags:
            req.append([name,int(size,16),int(crc,16)])
    assert len(req)>8,key
    out[key]=req
(base/'rom-index.json').write_text(json.dumps(out,sort_keys=True,indent=1)+'\n',encoding='ascii')
