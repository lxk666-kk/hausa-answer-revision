import gzip, hashlib, json, math
from collections import Counter
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
P = APP.parent
DATA, RUNS = P / 'data', P / 'runs'
BRANCH = {'assisted': 'assisted_full', 'filtered': 'full'}
LETTERS = 'ABCD'


def read(path):
    return json.loads(path.read_text('utf8'))


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), 'utf8')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def key(s):
    return digest(s.encode())[:16]


def require(test, msg):
    if not test:
        raise ValueError(msg)


def audit(source):
    raw = source / 'data/raw/low_resource'
    root = source / 'results/deliverables/low_resource/hausa'
    hashes = {}

    def check(file, expected):
        h = digest(file.read_bytes())
        require(h == expected, f'摘要不符 {file}: {h}')
        hashes[file.name] = h

    manifest = root / 'manifest.json'
    check(manifest, '03c538774ac54c5000dd2018a23c2b578c6805b3729b012c8c5a671e41264782')
    meta = read(manifest)
    for name, h in meta['artifacts'].items():
        check(root / name, h)
    inputs = {}
    for item in meta['data']['downloads']:
        path = raw / item['file']
        check(path, item['sha256'])
        inputs[path.stem] = [json.loads(s) for s in path.read_text('utf8').splitlines() if s]
    for part in ('train', 'dev'):
        require(len(inputs['afriqa_hau_' + part]) == 225, part)
    summary = read(root / 'summary.json')
    with gzip.open(root / 'predictions.jsonl.gz') as f:
        records = list(map(json.loads, f))
    docs, rows, seen, parent, dup = {}, {}, {}, {}, []
    labels, candidates = [], []
    counts, flow = Counter(), {b: Counter() for b in BRANCH}

    def find(g):
        while parent[g] != g:
            g = parent[g]
        return g

    for ha, en in zip(inputs['belebele_hau_Latn'], inputs['belebele_eng_Latn'], strict=True):
        require(all(ha[k] == en[k] for k in ('link','correct_answer_num','question_number')), '双语错位')
        group = key(ha['link'])
        parent.setdefault(group, group)
        qid = group + '-' + str(ha['question_number'])
        require(qid not in rows, qid)
        ids = []
        for row, lang in zip([ha, en], ['hau_Latn','eng_Latn']):
            t = row['flores_passage'].strip()
            require(t and row['dialect'] == lang, qid)
            doc = lang + '-' + key(t)
            docs[doc] = dict(text=t, link=row['link'])
            ids.append(doc)
            prev = seen.setdefault(' '.join(t.casefold().split()), group)
            parent[find(group)] = find(prev)
        rows[qid] = ha, en, ids
    used = set()
    for n, rec in enumerate(records, 1):
        qid = rec['id']
        ha, en, ids = rows[qid]
        g = key(ha['link'])
        gold = rec['gold_choice']
        require(qid not in used and rec['group'] == g and int(ha['correct_answer_num']) in range(1,5)
                and LETTERS[int(ha['correct_answer_num'])-1] == gold
                and rec['gold_docs'] == dict(zip(('hausa','english'),ids)), qid)
        used.add(qid)
        options = [ha[f'mc_answer{i}'].strip() for i in range(1,5)]
        require(all(options) and ha['question'].strip(), qid)
        if len(set(options)) < 4:
            dup.append(n)
        x = dict(n=n, question=ha['question'], options=options)
        y = dict(n=n, id=qid, group=find(g), source=g, gold=gold, docs=ids,
                 link=ha['link'], judges={}, english=en['question'], duplicate=n in dup)
        for k, ans in rec['answers'].items():
            j = ans['judge']
            require(ans['choice'] in list(LETTERS) and ans['claim'].strip() and len(j)==3
                    and all(0<=v<=1 for v in j) and abs(sum(j)-1)<1e-5, qid)
            counts[k] += int(ans['choice'] == gold)
            y['judges'][k] = j
        for b, final in BRANCH.items():
            a, r, c = rec['answers'][b], rec['retrieval'][b], rec['checks'][final]
            old, new, rev = c['review'], c['recheck'], c['revision']
            ctx = r['context']
            require(len(r['top5'])==len(r['scores'])==5 and all(math.isfinite(v) for v in r['scores'])
                    and all(d in docs for d in r['top5']) and ctx and set(ctx)<=set(r['top5'])
                    and type(r['low_confidence']) is bool, qid)
            require(bool(rev)==bool(new)==bool(old['warning']), qid)
            for review in [old]+([new] if new else []):
                require(review['document'] in ctx and bool(review['warning'])==(review['support_score']<.5)
                        and all(0<=review[k]<=1 for k in ['entailment','neutral','contradiction','contrastive','support_score'])
                        and abs(sum(review[k] for k in ('entailment','neutral','contradiction'))-1)<1e-5
                        and abs(review['entailment']*(.8+.2*review['contrastive'])-review['support_score'])<1e-6,qid)
            adopt = bool(new and new['support_score']>=.5 and new['support_score']>old['support_score'])
            require(adopt==c['adopted'] and all((rev if adopt else a)[k]==rec['answers'][final][k]
                                                for k in ('choice','claim')),qid)
            if rev:
                require(rev['choice'] in list(LETTERS) and rev['claim'].strip(),qid)
                outcome = ('same' if a['choice']==rev['choice'] else 'gain' if rev['choice']==gold
                           else 'loss' if a['choice']==gold else 'other')
                flow[b][('yes_' if adopt else 'no_')+outcome]+=1
            def candidate(ans, review):
                if ans:
                    return dict(choice=ans['choice'], claim=ans['claim'], doc=ctx.index(review['document']),
                                **{k:review[k] for k in ('support_score','contradiction','contrastive','entailment','neutral')})
            x[b] = dict(old=candidate(a,old), new=candidate(rev,new), scores=r['scores'],
                        low=r['low_confidence'], evidence=[docs[d] for d in ctx])
            y[b] = dict(adopted=adopt, final=rec['answers'][final]['choice'])
        candidates.append(x)
        labels.append(y)
    stats = flow['assisted']
    expect = [226,235,223,218,212,221,351,350]
    require(len(rows)==len(used)==summary['questions']==900 and len(parent)==summary['groups']==488
            and sum(len(r['answers']) for r in records)==7200 and
            [counts[s['method']] for s in summary['answers']]==[s['correct'] for s in summary['answers']]==expect
            and [stats[t+'_'+k] for t in ('yes','no') for k in ('gain','loss','other','same')]==[18,19,19,6,113,156,202,171],
            str((counts,flow)))
    info = dict(hashes=hashes, commit=meta['source_commit'], questions=len(rows), sources=len(parent),
                groups=len(set(map(find,parent))), answers=sum(len(r['answers']) for r in records),
                duplicate_options=dup, correct=counts, flow=flow, revisions=sum(stats.values()),
                changed=sum(v for k,v in stats.items() if 'same' not in k),
                adopted=sum(v for k,v in stats.items() if 'yes' in k))
    DATA.mkdir(exist_ok=True)
    write(DATA/'candidates.json',candidates)
    write(DATA/'labels.json',labels)
    info['derived']={name:digest((DATA/name).read_bytes()) for name in ['candidates.json','labels.json']}
    write(DATA/'audit.json',info)
    print(json.dumps(info,indent=2))
