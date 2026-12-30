"""The prediction path consumes only one unlabelled pair and frozen coefficients."""
import math
import re
from .archive import require

BLOCKS = {'S':['old_support','new_support','delta','contradiction_delta','contrastive_delta'],
          'R':['gap','kept','low','same_document'],
          'A':[f'{stage}_{kind}_{state}' for stage in ('old','new') for kind in ('letter','number')
               for state in ('match','conflict','unknown')]}
NAMES = sum(BLOCKS.values(), [])
NUM = re.compile(r'(?<!\w)\d+(?:[.,]\d+)*(?!\w)')
LETTER = re.compile(r'\b(?:option|choice|answer(?: is)?)\s*[:(]?\s*([a-d])\b',re.I)


def letter(claim, choice):
    text = re.sub(r'"[^"]*"|“[^”]*”', ' ',claim)
    found = {v.upper() for v in LETTER.findall(text)}
    if len(found)!=1 or re.search(r"\b(no|not|never|incorrect|wrong|except|false|rather than|unlike|isn't|other than)\b|(?:or|and|vs\.?)\s+[A-D]\b",text,re.I):
        return 'unknown'
    if not re.search(r'\b(?:(?:correct|best|right) (?:answer|choice|option) (?:is )?(?:option )?[A-D]|(?:choice|option) [A-D] is (?:the )?(?:correct|right|best)|answer is [A-D])\b',text,re.I):
        return 'unknown'
    return 'match' if choice in found else 'conflict'


def number(claim, text):
    nums = set(NUM.findall(claim))
    return 'unknown' if not nums else 'match' if nums<=set(NUM.findall(text)) else 'conflict'


def valid_number(v,lo=0,hi=1):
    return type(v) in (float,int) and lo<=v<=hi


def validate(x):
    require(isinstance(x,dict) and {'evidence','low','scores','old','new'}<=x.keys(),'缺少候选、分数或证据字段')
    docs=x['evidence']
    require(isinstance(docs,list) and 1<=len(docs)<=5 and all(isinstance(d,dict) and
            isinstance(d.get('text'),str) and d['text'].strip() and len(d['text'])<=12000 for d in docs),'证据文档无效')
    require(type(x['low']) is bool and isinstance(x['scores'],list) and 2<=len(x['scores'])<=5
            and all(valid_number(v,-10000,10000) for v in x['scores']),'检索分数或低置信度无效')
    for flag in ('old','new'):
        a=x[flag]
        if flag=='new' and a is None:
            continue
        require(isinstance(a,dict) and a.get('choice') in list('ABCD') and isinstance(a.get('claim'),str)
                and a['claim'].strip() and len(a['claim'])<=6000,'选项须为 A–D，解释须为 1–6000 字符')
        require(type(a.get('doc')) is int and 0<=a['doc']<len(docs),'核验文档不存在')
        for field in ('support_score','contradiction','contrastive'):
            require(valid_number(a.get(field)),field+' 须为 0 到 1 的数值')


def extract(x):
    validate(x)
    a,b=x['old'],x['new']
    if b is None:
        return {}
    vals=[a['support_score'],b['support_score']]+[b[k]-a[k] for k in ('support_score','contradiction','contrastive')]
    vals.extend([x['scores'][0]-x['scores'][1],len(x['evidence']),int(x['low']),int(a['doc']==b['doc'])])
    text=' '.join(d['text'] for d in x['evidence'])
    for c in (a,b):
        for clue in (letter(c['claim'],c['choice']),number(c['claim'],text)):
            vals.extend(int(clue==v) for v in ('match','conflict','unknown'))
    return dict(zip(NAMES,vals,strict=True))


def probability(f,model):
    z=model['intercept']+sum((f[k]-m)/s*w for k,m,s,w in zip(model['names'],model['mean'],model['scale'],model['coef'],strict=True))
    return 1/(1+math.exp(-max(-700,min(z,700))))


def decide(x,method='M',model=None):
    f=extract(x)
    a,b=x['old'],x['new']
    score=threshold=None
    adopt=False
    if not b:
        reason='未生成改写，保留初答'
    elif method=='B0':
        reason='固定保留初答'
    elif method=='B1':
        adopt=True
        reason='有改写即采纳'
    elif method=='B2':
        score,threshold=f['new_support'],.5
        adopt=score>=threshold and f['delta']>0
        reason='解除警告且支持分提高' if adopt else '仍有警告或支持分未严格提高'
    elif method=='B3':
        score,threshold=f['delta'],model['threshold']
        adopt=threshold is not None and score>=threshold
        reason='按支持分差判断' if threshold is not None else '验证选择全保留'
    elif b['choice']==a['choice']:
        reason='选项不变'
    elif not model or 'coef' not in model:
        reason=(model or {}).get('fallback','未加载模型，保留初答')
    else:
        score,threshold=probability(f,model),model['threshold']
        adopt=threshold is not None and score>=threshold
        reason='验证选择全保留' if threshold is None else '改选倾向达到阈值' if adopt else '改选倾向低于阈值'
    choice=(b if adopt else a)['choice']
    if b and b['choice']==a['choice'] and '不变' not in reason:
        reason+='，选项不变'
    review=x['low'] or (b if adopt else a)['support_score']<.5 or bool(b and b['choice']!=a['choice'] and score is not None and threshold is not None and abs(score-threshold)<.05)
    return dict(choice=choice,adopt=adopt,changed=choice!=a['choice'],score=score,threshold=threshold,
                reason=reason,review=review)

