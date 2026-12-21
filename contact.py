from worker import *

def script(i,g):
    if i<2040:return controls(i+1)
    if i<2230:return 32|(16<<12)
    return (256 if 2240<=i<2244 else 0)|((32<<12) if g<=i<2265 else 0)
if __name__=='__main__':
 from PIL import Image,ImageDraw
 with Worker() as w:
    sheet=Image.new('RGB',(4*256,4*164))
    runs=[]
    for side,guard in enumerate((9999,2243)):
        if side:w.cmd(4)
        out=[]
        for i in range(2310):
            s=w.cmd(1,script(i,guard));out.append(s)
            if i in [2200,2239,2244,2246,2248,2250,2256,2270]:
                w.cmd(5)
                im=Image.frombytes('RGB',(384,224),w.buf[4096:],'raw','BGRX').resize((256,149))
                j=[2200,2239,2244,2246,2248,2250,2256,2270].index(i)+8*side
                x=j%4*256;y=j//4*164
                sheet.paste(im,(x,y));ImageDraw.Draw(sheet).text((x,y+149),str(i))
        runs.append(out)
    sheet.save(ROOT/'scratch/contact.jpg',quality=90)
    for col in [1,3,4]:print(col,[i for i,(a,b) in enumerate(zip(*runs)) if a[col]!=b[col]][:10])