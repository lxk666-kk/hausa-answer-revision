import csv
from collections import Counter
from .archive import read, require, BRANCH, DATA


def table(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def load(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def ratio(a,b):
    return a/b if b else None


def summarize(rows):
    count=Counter(x['outcome'] for x in rows)
    n=len(rows)
    good=sum(x['choice']==x['gold'] for x in rows)
    base=sum(x['old']==x['gold'] for x in rows)
    gain,loss,other=[count[k] for k in ('gain','loss','other')]
    changed=gain+loss+other
    require(good==base+gain-loss,'净收益恒等式')
    return dict(n=n,correct=good,accuracy=ratio(good,n),changed=changed,gain=gain,loss=loss,other=other,
                net=good-base,precision=ratio(gain,changed),damage=ratio(loss,base))


def paired(rows,seed,draws):
    import numpy as np
    groups=sorted({x['group'] for x in rows})
    stats=Counter()
    size=Counter()
    for r in rows:
        if r['method'] in ('M','B2'):
            size[r['group']]+=int(r['method']=='M')
            stats[r['group']]+=(1 if r['method']=='M' else -1)*int(r['choice']==r['gold'])
    idx=np.random.default_rng(seed).integers(len(groups),size=(draws,len(groups)))
    d=np.array([stats[g] for g in groups])[idx].sum(1)
    n=np.array([size[g] for g in groups])[idx].sum(1)
    return dict(pp=sum(stats.values())*100/sum(size.values()),ci=np.percentile(100*d/n,[2.5,97.5]).tolist())


def verify(run):
    cfg=read(run/'config.json')
    met=read(run/'metrics.json')
    splits=load(run/'splits.csv')
    pred=load(run/'predictions.csv')
    labels=read(DATA/'labels.json')
    cases=read(DATA/'candidates.json')
    require(len(splits)==len(labels)==900 and len(pred)==900*len(BRANCH)*len(cfg['methods']),'规模')
    for col in ['outer']+[f'inner{i}' for i in range(5)]:
        require(len({(s['group'],s[col]) for s in splits})==len({s['group'] for s in splits}),col)
    for s,y in zip(splits,labels):
        require(s['group']==y['group'] and int(s['n'])==y['n'] and
                all((int(s['outer'])==i)==(s[f'inner{i}']=='-1') for i in range(5)),s)
    for b in BRANCH:
        part=[x for x in pred if x['branch']==b]
        for method in cfg['methods']:
            subset=[x for x in part if x['method']==method]
            require(sorted(int(x['n']) for x in subset)==list(range(1,901)),method)
            orig=correct=changes=won=lost=0
            for x in subset:
                i=int(x['n'])-1
                y=labels[i]
                a=cases[i][b]
                old,gold,choice=a['old']['choice'],y['gold'],x['choice']
                require((x['old'],x['gold'],x['group'],x['fold'])==(old,gold,y['group'],splits[i]['outer'])
                        and choice in (old,(a['new'] or a['old'])['choice']),i)
                if method=='B2':
                    require(choice==y[b]['final'] and str(y[b]['adopted'])==x['adopt'],i)
                orig+=old==gold
                correct+=choice==gold
                changes+=choice!=old
                won+=choice==gold!=old
                lost+=old==gold!=choice
            m=met[b]['methods'][method]
            require(orig+won-lost==correct and [correct,changes,won,lost,changes-won-lost]==
                    [m[k] for k in ('correct','changed','gain','loss','other')],method)
        require(paired(part,cfg['seed'],cfg['bootstrap'])==met[b]['paired'],b)
    print('PASS: unique OOF, groups, B2, counts, paired CI',run.name)

