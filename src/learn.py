"""Nested validation. Only selected training indices enter fit or selection."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from .decision import NAMES, BLOCKS, extract


def partition(indices, groups, k, seed):
    unique=np.unique(groups[indices])
    np.random.default_rng(seed).shuffle(unique)
    mapping={g:i%k for i,g in enumerate(unique)}
    return np.array([mapping.get(g,-1) for g in groups])


def fit(X, delta, train, names, C):
    ix=train[delta[train]!=0]
    y=(delta[ix]>0).astype(int)
    model=dict(C=C,n=len(ix),positive=int(y.sum()),names=names)
    if len(set(y))<2:
        return dict(model,fallback='有效训练样本不足或仅一类，保留初答')
    scale=StandardScaler().fit(X[ix])
    clf=LogisticRegression(C=C,solver='lbfgs',max_iter=1000,tol=1e-8)
    clf.fit(scale.transform(X[ix]),y)
    return dict(model,mean=scale.mean_.tolist(),scale=scale.scale_.tolist(),
                coef=clf.coef_[0].tolist(),intercept=float(clf.intercept_[0]))


def prepare(data, labels, branch):
    pairs=[q[branch] for q in data]
    feats=[extract(x) for x in pairs]
    X=np.array([[f[k] for k in NAMES] if f else [0]*len(NAMES) for f in feats])
    old=np.array([x['old']['choice'] for x in pairs])
    new=np.array([(x['new'] or x['old'])['choice'] for x in pairs])
    key=np.array([q['gold'] for q in labels])
    return X,(new==key).astype(int)-(old==key).astype(int),old!=new


def select(method,pack,train,inner,cfg):
    matrix,delta,changed=pack
    names=[name for name in NAMES if name not in BLOCKS.get(method[2:],[])]
    X=matrix[:,[NAMES.index(k) for k in names]]
    records=[]
    best=None
    for C in ([0] if method=='B3' else cfg['C']):
        scores=np.full(len(X),-np.inf)
        if method=='B3':
            scores[train]=X[train,NAMES.index('delta')]
        else:
            for j in range(cfg['inner']):
                tr=train[inner[train]!=j]
                va=train[inner[train]==j]
                model=fit(X,delta,tr,names,C)
                if 'coef' in model:
                    z=(X[va]-model['mean'])/model['scale']@model['coef']+model['intercept']
                    scores[va]=1/(1+np.exp(-np.clip(z,-700,700)))
        for t in cfg['delta' if method=='B3' else 'thresholds']:
            mask=changed[train] & (scores[train]>=(t if t is not None else np.inf))
            d=delta[train[mask]]
            rank=(-int(d.sum()),int((d<0).sum()),len(d),C)
            records.append(dict(C=C,threshold=t,net=-rank[0],loss=rank[1],changed=len(d)))
            if best is None or rank<best[0]:
                best=(rank,t,C)
    _,t,C=best
    final={} if method=='B3' else fit(X,delta,train,names,C)
    return dict(final,threshold=t),records

