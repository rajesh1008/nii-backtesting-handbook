"""Independent integer revaluation. Expected values precede calls to subject."""
import sys,json
sys.path.insert(0,'.')
from fractions import Fraction as F
from itertools import product,permutations
from pathlib import Path
import attribution as at
from draw_days import draw
from variance_lab import bridge
stats={}
def check():
    points=list(product((0,100,110),(-50,0,400,500),(0,30,32,360)))
    tests=0
    shortened=0
    for a,b in product(points,repeat=2):
        def cost(mask):
            g,r,n=[(b if mask & 2**i else a)[i] for i in range(3)]
            return F(g*r*n,36000)
        levels=[cost(m) for m in range(8)]
        expected={}
        for order in permutations(range(3)):
            current=0
            step={}
            for i in order:
                dest=current+2**i
                step['BRT'[i]]=levels[dest]-levels[current]
                current=dest
            expected[''.join('BRT'[i] for i in order)]=step
        for s in (1,-1):
            p=at.expand(at.quote(*a,360),at.quote(*b,360),s)
            got=at.routes(p)
            for key,d in expected.items():
                assert got[key]=={k:s*x for k,x in d.items()}
                tests+=1
            means=at.mean(p)
            for k in 'BRT':
                assert means[k]==sum(z/len(f) for f,z in p.items() if k in f)
            assert sum(means.values())==s*(levels[-1]-levels[0])
            reverse={k:(got['BRT'][k]+got['TRB'][k])/2 for k in 'BRT'}
            if reverse!=means:shortened+=1
            assert (reverse!=means)==bool(p['BRT'])
    stats.update(points=len(points),ordered_signed_comparisons=tests,shortcut_differences=shortened)
    loan=bridge(400,440,500,550,550)
    fund=bridge(-200,-280,-250,-350,-350)
    for k,x in zip('LD',(loan,fund)):
        y=at.branch()[k]
        assert y['terms']['BR']==x['interaction']
        for order,field in [('BR','volume_first'),('RB','rate_first')]:
            assert [y[order][i] for i in order]+[y['unexplained']]==x[field]
    stats['legacy']=[loan,fund]
    weights=[i for i in range(101) if at.portion(40,100,10,F(i,100))[0]>=48]
    assert weights==list(range(80,101))
    stats['weight_hits']=len(weights)
    q=draw()
    assert [sum(z[k] for z in q['orders'].values()) for k in 'BRT']==[838,1954,568]
    assert [sum([55]*32)-sum([40]*30),sum(q['terms'].values())]==[560,560]
    stats['daily']=560
    from path_prices import compare
    from tariff import earn,explain
    counts=[0,0,0]
    for x,y in product((360000,540000,720000),repeat=2):
        for r,t in product((200,400,600),repeat=2):
            ob=compare((540000,)*2,(400,)*2,(x,y),(r,t))
            delta=F(540000*(x-y)*(r-t),(x+y)*3600000)
            assert ob['weighted'][2]-ob['daily'][2]==delta
            counts[1+(delta>0)-(delta<0)]+=1
    assert counts==[18,45,18]
    stats['low_equal_high']=counts
    for n in range(201):
        for add in [0,50]:
            extra=F(n*add,100)
            full=4*n-(n if n>100 else 0)+extra
            lower=4*n-max(n-100,0)+extra
            assert earn(n,add)==full and earn(n,add,'excess')==lower
            d=explain(n,add)
            assert d['schedule']['joint']==F((n-100)*add,100)
            for method in d.values():
                for path in ['balance_first','price_first']:
                    assert sum(method[path])==full-400
    stats['gate_schedules']=402
if __name__=='__main__':
    check()
    print(stats)
    Path('evidence/decomposition_check.json').write_text(json.dumps(stats,indent=2))
