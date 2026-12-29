# Loopback studies only. Aggregate after the final handshake.
from engine import pct
def aggregate(rows,gaps,depths,costs,roll,images,history,ra,budget,large):
    totals=[r[-1]+(r[5] if large else 0) for r in rows]
    result={}
    for d in range(5):
        ix=[i for i in range(120,len(rows)-ra) if min(4,depths[i])==d]
        if not ix:continue
        g=[gaps[i-1] for i in ix]
        result[d]=dict(n=len(ix),present=pct([rows[i][-2] for i in ix]),charged=pct([totals[i] for i in ix]),
            gap=pct(g),over=[sum(v>x for v in g) for x in (25,33,40,50)],
            delta=pct([totals[i]-totals[i-1] for i in ix]),late=sum(totals[i]>budget for i in ix),
            rebound=sum(gaps[i-1]>25 and gaps[i]<10 for i in ix if i<len(gaps)),
            wrong=sum(images[i]!=history[i+ra][2] for i in ix),
            replay=pct([v for v,k in zip(costs,roll) if min(4,k)==d]))
    return result
