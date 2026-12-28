"""Deterministic local exercise. Only frame number and own seat are used."""
from worker import controls
def exercise(i,side):
    if i<2040:return (controls(i+1)>>(12*side))&4095
    f,b=(16,32) if side else (32,16)
    if i<2230:return f
    if i<2280:
        if side:return b if 2243<=i<2265 else 0
        return 256 if 2240<=i<2244 else 0
    # Vary guard timing, throw / jump attempts and motion inputs on a fixed cycle.
    k=i-2280
    if k>=2100 and k%600<48:
        t=k%600
        return 1 if t<4 else 2 if t in range(10,15) else 64 if t%8<3 else 0
    t=(k+side*17)%210
    if t<21:return f
    if t<51:return (b,b|8,f,b|8,64,8|512)[(t-21)//5]
    if t<58:return f|256
    if t<75:return (8,f|8,f|64,0)[(t-58)//5]
    if t<79:return f|4
    if t<93:return 0
    if t<100:return 2048
    if t<116:return b if (k//210+side)%2 else f
    if t<146:return (8|64,8|512,8|128,8,8|f,f|256)[(t-116)//5]
    if t<165:return (b|8) if (t//3)%2 else b
    if t<195:return (f,8,8|f|128,b,f|128)[(t-165)//6]
    return (f,b,64)[(t-195)//5]
