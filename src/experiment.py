from datetime import datetime
from time import perf_counter_ns
import platform
import numpy as np
from .archive import APP,DATA,RUNS,BRANCH,read,write,digest,require
from .decision import decide,extract
from .learn import prepare,select,partition
from .report import paired,summarize,table


def run():
    protocol=APP/'configs/protocol.json'
    cfg=read(protocol)
    audit=read(DATA/'audit.json')
    for name,h in audit['derived'].items():
        require(digest((DATA/name).read_bytes())==h,name)
    x,y=[read(DATA/name) for name in ('candidates.json','labels.json')]
    now=datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out=RUNS/now
    out.mkdir(parents=True)
    (out/'figures').mkdir()
    def log(*args):
        print(*args,flush=True)
        with (out/'run.log').open('a',encoding='utf8') as f:
            print(datetime.now().isoformat(),*args,file=f)
    log('start',now,platform.python_version(),np.__version__)
    write(out/'config.json',dict(cfg,sha256=digest(protocol.read_bytes()),audit=audit,
                                 sources={p.name:digest(p.read_bytes()) for p in (APP/'src').glob('*.py')}))
    groups=np.array([v['group'] for v in y])
    ix=np.arange(len(y))
    outer=partition(ix,groups,cfg['outer'],cfg['seed'])
    inner=[partition(ix[outer!=i],groups,cfg['inner'],cfg['seed']) for i in range(cfg['outer'])]
    table(out/'splits.csv',[dict(n=i+1,id=y[i]['id'],group=groups[i],outer=outer[i],
                                 **{f'inner{j}':fold[i] for j,fold in enumerate(inner)}) for i in ix])
    rows,results,models,grid,ablation,cases=[],{},{},{},[],[]
    for b in BRANCH:
        pack=prepare(x,y,b)
        models[b],grid[b]={},{}
        write(out/(b+'_features.json'),[extract(q[b]) for q in x])
        for fold in range(cfg['outer']+1):
            demo=fold==cfg['outer']
            key='demo' if demo else str(fold)
            tr=ix if demo else ix[outer!=fold]
            sub=partition(tr,groups,cfg['inner'],cfg['seed']) if demo else inner[fold]
            models[b][key],grid[b][key]={},{}
            for method in (['M'] if demo else cfg['methods']):
                model={}
                if method not in ('B0','B1','B2'):
                    model,scores=select(method,pack,tr,sub,cfg)
                    models[b][key][method]=model
                    grid[b][key][method]=scores
                if demo:
                    continue
                for i in ix[outer==fold]:
                    q=x[i][b]
                    a=q['old']['choice']
                    alt=(q['new'] or q['old'])['choice']
                    t=perf_counter_ns()
                    res=decide(q,method,model)
                    us=(perf_counter_ns()-t)/1000
                    gold=y[i]['gold']
                    kind=('same' if not res['changed'] else 'gain' if res['choice']==gold
                          else 'loss' if a==gold else 'other')
                    rows.append(dict(branch=b,method=method,n=i+1,group=groups[i],fold=fold,old=a,
                                     alt=alt,gold=gold,outcome=kind,us=us,**res))
            m=models[b][key]['M']
            log(b,key,'M',m['n'],m['positive'],m['C'],m['threshold'])
        part=[r for r in rows if r['branch']==b]
        stats=results[b]=dict(paired=paired(part,cfg['seed'],cfg['bootstrap']),methods={},sensitivity={},cases={})
        for method in cfg['methods']:
            group=[r for r in part if r['method']==method]
            m=summarize(group)
            m['median_us']=float(np.median([r['us'] for r in group]))
            m['p95_us']=float(np.percentile([r['us'] for r in group],95))
            stats['methods'][method]=m
            stats['sensitivity'][method]=summarize([r for r in group if not y[r['n']-1]['duplicate']])
            ablation.append(dict(branch=b,method=method,**m))
            log(b,method,m['correct'],m['gain'],m['loss'])
        log(b,stats['paired'])
        lookup={(r['method'],r['n']):r for r in part}
        cases.append('# '+b)
        for title in ['改对','改错','避免原规则误改','漏改']:
            stats['cases'][title]=None
            for n in range(1,len(x)+1):
                m,base=lookup['M',n],lookup['B2',n]
                ok=[m['outcome']=='gain',m['outcome']=='loss',base['outcome']=='loss' and not m['changed'],
                    m['old']!=m['gold']==m['alt'] and not m['changed']]
                if not ok[['改对','改错','避免原规则误改','漏改'].index(title)]:
                    continue
                stats['cases'][title]=n
                cases.append(f"## {title} · {n}\n{x[n-1]['question']}\n\n{y[n-1]['english']}\n\n初答 {m['old']} → 改写 {m['alt']}，B2 {base['choice']}，M {m['choice']}，参考 {m['gold']}。分数 {m['score']}，阈值 {m['threshold']}。{m['reason']}。")
                break
            else:
                cases.append(title+'：无')
    table(out/'predictions.csv',rows)
    table(out/'ablation.csv',ablation)
    for name,obj in [('models',models),('grid',grid),('metrics',results)]:
        write(out/(name+'.json'),obj)
    (out/'cases.md').write_text('\n\n'.join(cases),'utf8')
    from .plots import plot
    plot(results,out/'figures')
    log('complete')
    write(RUNS/'latest.json',now)

