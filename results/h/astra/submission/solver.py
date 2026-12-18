"""Offline short-code solver. No control answers or manuscript-specific words.
Call solve(lines, model, seed, settings). Mode auto ranks free, hard,
single-glyph and nomenclator fits. Other modes are diagnostic experiments.
The score for choosing a fit is not independent evidence.
"""
from __future__ import annotations
import os
for var in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMBA_NUM_THREADS',
            'NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:
    os.environ[var]='1'
import math
from functools import lru_cache
from collections import Counter, defaultdict
import numpy as np
from scipy.optimize import linear_sum_assignment
import kit
from arena.judge.decode import _row
from arena.judge import rule


def pieces(lines,hard):
    return [w for x in lines for w in (x.words if hard else [''.join(x.words)])]

def infer(lines,hard=False,limit=62,iterations=25,debug=False):
    # Index all spans <=3 from the end boundary of a transition.
    parts=pieces(lines,hard)
    pool={'':0}
    spans=[(0,0,0)]
    for w in parts:
        for i in range(1,len(w)+1):
            spans.append(tuple(pool.setdefault(w[i-j:i],len(pool)) if i>=j else 0 for j in (1,2,3)))
    idx=np.asarray(spans,dtype=int)
    count=np.bincount(idx.ravel()).astype(float)
    length=np.array(list(map(len,pool)))
    count[0]=0
    prior=count.copy()
    # Tempered unigram EM. A known boundary prohibits all crossing spans.
    # Scale forward messages by their last ratio; backward occupancy sums to a unit at each compulsory boundary.
    n=len(idx)-1
    p=prior*np.choose(length,[0.,.24,.42,.34])
    p/=p.sum()
    for it in range(iterations):
        pc=p[idx].tolist()
        a,b,c=[0.]*(n+4),[0.]*(n+4),[0.]*(n+4)
        last=prev=1.
        for i in range(1,n+1):
            u,v,w=pc[i]
            z=v*last
            r=w*last*prev
            prev=last
            last=1./(u+z+r)
            a[i]=u*last
            b[i]=z*last
            c[i]=r*last
        back=[0.]*(n+4)
        back[n]=1.
        for i in range(n-1,-1,-1):
            back[i]=a[i+1]*back[i+1]+b[i+2]*back[i+2]+c[i+3]*back[i+3]
        mass=np.array([a[:n+1],b[:n+1],c[:n+1]]).T*np.asarray(back[:n+1])[:,None]
        count=np.bincount(idx.ravel(),mass.ravel(),minlength=len(pool))
        p=np.maximum(count-(.05 if it<6 else .6),0)+np.where(length==1,.025,1e-7)
        p[0]=0.
        p/=p.sum()
        if debug and it in (0,3,8,15,iterations-1):
            print(it,'tokens',int(count.sum()),'units>5',sum(count>5),'length',round(n/count.sum(),3),'top',[(list(pool)[i],round(count[i])) for i in p.argsort()[:-9:-1]])
    keep=set(np.argsort(-p,kind='stable')[:limit])
    costs={s:round(-math.log2(p[i]),6) for s,i in pool.items() if i and (len(s)==1 or (i in keep and count[i]>=2))}
    return costs

def tokenize(lines,hard,costs):
    table={s:(round(v*1e6),i) for i,(s,v) in enumerate(costs.items())}
    lengths=sorted(set(map(len,costs)))
    vocab=list(costs)
    out=[]
    for w in pieces(lines,hard):
        _,ix=_row(w,table,lengths)
        out.extend(vocab[i] if i!=-1 else '?' for i in ix)
    return out

def bigram(x,V,model,seed,starts=48,sweeps=75,roles=None):
    # Vectorized chains, categorical Gibbs updates.
    # Letter log likelihood plus entropy of proposed plaintext. Subtract a
    # weak KL penalty for implausible marginals. All scores are in bits.
    rng=np.random.default_rng(seed)
    a=len(model.alphabet)
    single=np.exp2(model.table()[-1,:a].astype(float))
    single/=single.sum()
    prob=np.exp2(model.table()[-a-1:-1,:a].astype(float))
    ll=np.log2(.94*prob+.06*single)
    c=np.bincount(x,minlength=V).astype(float)
    mat=np.bincount(x[:-1]*V+x[1:],minlength=V*V).reshape(V,V).astype(float)
    n=len(x)
    k=rng.choice(a,(starts,V),p=single)
    ix=np.arange(starts)
    if roles is None:roles=np.zeros(V,dtype=int)
    else:
        # With an alternating alphabet, a single histogram wrongly rewards
        # putting all vowels at odd positions and all consonants at even positions.
        for role in np.unique(roles):
            ids=np.nonzero(roles==role)[0]
            ids=ids[np.argsort(-c[ids])]
            for j in range(starts//3):
                modelrank=np.argsort(-single*np.exp(rng.normal(0,.20*j/(starts//3),a)))
                m=min(len(ids),a)
                k[j,ids[:m]]=modelrank[:m]
    hist=np.zeros((int(max(roles))+1,starts,a))
    np.add.at(hist,(roles[None,:],ix[:,None],k),c)
    m=np.arange(n+2)
    g=m*np.log2(np.maximum(m,1)/n)
    def objective():
        out=-1.18*g[hist.astype(int)].sum(axis=(0,2))+.18*(hist.sum(0)@np.log2(single))
        for i in range(V):
            out+=ll[k[:,i,None],k]@mat[i]
        return out
    best=objective()
    key=k.copy()
    for sweep in range(sweeps):
        frac=sweep/(sweeps-1)
        temp=.27*(1-frac)**2.1+.001
        for i in rng.permutation(V):
            B=hist[roles[i]]
            # remove the current symbol and evaluate all proposed assignments
            old=k[:,i].copy()
            B[ix,old]-=c[i]
            o=np.zeros((starts,a))
            r=np.zeros((starts,a))
            # each count is for another symbol and not for a self-pair
            np.add.at(o,(ix[:,None],k),mat[i])
            np.add.at(r,(ix[:,None],k),mat[:,i])
            o[ix,old]-=mat[i,i]; r[ix,old]-=mat[i,i]
            scores=o@ll.T+r@ll+mat[i,i]*ll.diagonal()
            scores-=1.18*(g[(B+c[i]).astype(int)]-g[B.astype(int)])
            scores+=.18*c[i]*np.log2(single)
            heat=(c[i]*temp+1.5*(1-frac))
            new=(scores+rng.gumbel(size=scores.shape)*heat).argmax(1)
            k[:,i]=new
            B[ix,new]+=c[i]
        if sweep%3==2 or sweep+1==sweeps:
            scores=objective()
            better=scores>best
            best[better]=scores[better]
            key[better]=k[better]
    order=best.argsort()[::-1]
    seen=set()
    for h in order:
        v=tuple(key[h,:min(14,V)])
        if v not in seen:
            seen.add(v)
            yield best[h]/n,key[h].copy()

def quickscore(x,k,model):
    a=len(model.alphabet)+1
    y=k[x]
    c=np.bincount(y)
    h=-np.dot(c,np.log2(np.maximum(1,c)/len(x)))/len(x)
    code=np.full(len(y),a**4-1,dtype=np.int64)
    for j in range(1,5):
        code[j:]+=(y[:-j]-(a-1))*a**(j-1)
    return h+model.table()[code,y].mean(dtype=float)

def refine(x,k,model,passes=4):
    # Coordinate maximization of the full 5-gram score + output entropy.
    # Limit each trial to those 5-grams which contain this symbol.
    a=len(model.alphabet)+1
    V=len(k)
    m=np.arange(len(x)+1)
    g=m*np.log2(np.maximum(m,1)/len(x))
    tbl=model.table().ravel()
    weights=a**np.arange(4,-1,-1)
    windows=np.lib.stride_tricks.sliding_window_view(np.r_[np.full(4,V),x],5)
    C=np.bincount(x,minlength=V)
    y=np.r_[k,a-1]
    code=y[windows]@weights
    B=np.bincount(y[x],minlength=a)
    adj=[]
    candidates=np.arange(a-1)
    for i in range(V):
        affected=(windows==i)@weights
        at=np.nonzero(affected)[0]
        adj.append((at,affected[at]))
    for passno in range(passes):
        changes=0
        for i in range(V):
            old=y[i]
            ii,w=adj[i]
            B[old]-=C[i]
            base=code[ii]-w*old
            val=tbl[base[:,None]+w[:,None]*candidates].sum(axis=0,dtype=float)
            val-=(g[B[:-1]+C[i]]-g[B[:-1]])
            new=int(val.argmax())
            if new!=old:
                y[i]=new
                code[ii]=base+w*new
                changes+=1
            B[new]+=C[i]
        if not changes: break
    return y[:-1]

def search(lines,model,seed,settings,costs=None):
    mode=settings.get('mode','free')
    hard=mode=='hard'
    if costs is None:
        if mode=='one': costs={s:1. for s in sorted(set(''.join(w for x in lines for w in x.words)))}
        else: costs=infer(lines,hard,settings.get('limit',62),settings.get('iterations',12))
    seq=tokenize(lines,hard,costs)
    freq=Counter(seq)
    vocab=sorted(freq,key=lambda s:(-freq[s],s))
    lookup={s:i for i,s in enumerate(vocab)}
    x=np.fromiter((lookup[t] for t in seq),int)
    trials=[]
    for h,(b,k) in enumerate(bigram(x,len(vocab),model,seed,settings.get('starts',48),settings.get('sweeps',75))):
        if h>=settings.get('keep',6): break
        s=quickscore(x,k,model)
        trials.append((s,b,k))
    trials.sort(key=lambda z:-z[0])
    result=[]
    for s,b,k in trials[:settings.get('refine',2)]:
        key=refine(x,k,model,settings.get('passes',4))
        result.append((quickscore(x,key,model),s,b,key))
    score,pre,bi,k=max(result,key=lambda z:z[0])
    key={'schema_version':2,'language':model.name,'space_mode':'hard' if hard else 'free','units':[
        dict(glyphs=t,out=model.alphabet[k[i]],cost=costs[t],pos='any') for i,t in enumerate(vocab)]}
    if settings.get('verbose'):
        print('fit',mode,'groups',len(vocab),'bigram %.3f pre %.3f post %.3f'%(bi,pre,score),'ntrials',len(trials),'sample',''.join(model.alphabet[j] for j in k[x[:112]]))
    return key

@lru_cache(maxsize=1)
def neighbors(name):
    model=kit.language(name)
    wlist={w:i for i,w in enumerate(model.words)}
    count=np.zeros(100)
    contexts=defaultdict(lambda:np.zeros(100))
    n=0
    for line in open('data/corpora/'+name+'/model_words.txt',encoding='utf-8'):
        text=line.split()
        n+=len(text)
        for t,w in enumerate(text[1:-1],1):
            if w not in wlist:continue
            j=wlist[w]
            count[j]+=1
            for k in [1,2,3]:
                contexts[-k,text[t-1][-k:]][j]+=1
                contexts[k,text[t+1][:k]][j]+=1
    table={}
    for feat,c in contexts.items():
        base=c.sum()/count.sum()
        table[feat]=np.log((c+25*base)/(count+25)/base).clip(-3,3)
    return count/n,table

def code_fit(lines,model,seed,settings):
    ws=[w for l in lines for w in l.words]
    f=Counter(ws)
    # Codes in this generator have length 2-4. Derive an alphabet on spellings that cannot be codes.
    reduced=[kit.Line(l.sheet,l.page,tuple(w for w in l.words if len(w)>=5)) for l in lines]
    k=search(reduced,model,seed,dict(mode='one',verbose=settings.get('verbose',False)))
    k['space_mode']='hard'
    code={u['glyphs']:u['out'] for u in k['units']}
    plain={w:''.join(code.get(g,'?') for g in w) for w in f}
    # Choose possible codes by frequency and poor lexical fit.
    known=Counter()
    for line in open('data/corpora/'+model.name+'/model_words.txt',encoding='utf-8'):
        known.update(w for w in line.split() if len(w)<=4)
    candidates=sorted((w for w in f if 2<=len(w)<=4 and f[w]>=2),
        key=lambda w:(-f[w]/(1+min(18,known[plain[w]])*.5),w))[:100]
    if not candidates:return k
    freq,table=neighbors(model.name)
    pos=defaultdict(list)
    for i,w in enumerate(ws):pos[w].append(i)
    base=-np.square(np.log((np.array([f[w] for w in candidates])[:,None]+.5)/(freq*len(ws)+.5)))/.95
    assignment={}
    for turn in range(4):
        sc=base.copy()
        for i,w in enumerate(candidates):
            for ix in pos[w]:
                for d in [-1,1]:
                    if 0<=ix+d<len(ws):
                        other=ws[ix+d]
                        if other in candidates and not assignment:continue
                        v=model.words[assignment[other]] if other in assignment else plain[other]
                        for size,weight in [(1,.25),(2,.35),(3,.4)]:
                            feat=(d*size,v[-size:] if d<0 else v[:size])
                            sc[i]+=weight*table.get(feat,0.)
            sc[i]=base[i]+(sc[i]-base[i])/(1+f[w]/35)
        ii,jj=linear_sum_assignment(-sc)
        assignment={candidates[i]:int(j) for i,j in zip(ii,jj)}
    k['codes']=[dict(word=w,entry=assignment[w]) for w in sorted(assignment)]
    return k

def learn(lines,settings):
    freq=Counter(w for l in lines for w in l.words)
    vocab=sorted(freq)
    pool={}
    events=[]
    for i,w in enumerate(vocab):
        for b in range(1,len(w)):
            a=pool.setdefault(('start',w[:b]),len(pool))
            c=pool.setdefault(('end',w[b:]),len(pool))
            events.append((i,a,c))
    i,left,right=np.array(events).T
    mass=np.array([freq[w] for w in vocab],float)
    lengths=np.array([len(w) for pos,w in pool])
    # Central split prior fades, then sparsify.
    if settings.get('fixed',False):
        p=np.where(lengths==2,.7,.01/lengths)
    else:p=np.exp(-.27*(lengths-2.3)**2)
    for it in range(settings.get('steps',24)):
        q=p[left]*p[right]
        adj=mass[i]*q/np.bincount(i,q)[i]
        c=np.bincount(left,adj,minlength=len(p))+np.bincount(right,adj,minlength=len(p))
        p=(np.maximum(0,c-.45)+.015)*np.exp(-.05*lengths)*(1-.025*(lengths>4))
    units=sorted(pool)
    freqglyph=Counter(g for w in freq for g in w)
    slots=450-len(freqglyph)
    # Place an equal cap on both tables. All other words use the single-sign fallback.
    costs={}
    for pos in ('start','end'):
        near=sorted([t for t in units if t[0]==pos],key=lambda t:(-p[pool[t]],t[1]))[:slots//2]
        for t in near:
            if p[pool[t]]>.2:costs[t]=round(math.log2(mass.sum()*3/p[pool[t]]),6)
    for g in sorted(freqglyph): costs['any',g]=100.
    return costs

def cut(w,costs):
    best=None
    for b in range(1,len(w)):
        l=('start',w[:b]);r=('end',w[b:])
        if l in costs and r in costs:
            choice=(round(costs[l]+costs[r],6),-b,l,r)
            if best is None or choice<best:best=choice
    return list(best[-2:]) if best else [('any',g) for g in w]

def fitseq(seq,model,seed,settings):
    freq=Counter(seq)
    vocab=sorted(freq,key=lambda s:(-freq[s],s))
    lookup={s:i for i,s in enumerate(vocab)}
    x=np.array([lookup[t] for t in seq])
    cutoff=min(settings.get('cap',95),len(vocab))
    truncated=np.minimum(x,cutoff-1)
    trials=[]
    roles=np.array([{'start':0,'end':1,'any':2}[t[0]] for t in vocab[:cutoff]])
    for h,(s,k) in enumerate(bigram(truncated,cutoff,model,seed,settings.get('starts',48),settings.get('sweeps',75),roles)):
        if h>=10:break
        init=k[np.minimum(np.arange(len(vocab)),cutoff-1)]
        trials.append((quickscore(x,init,model),s,init))
    trials.sort(key=lambda z:-z[0])
    result=[]
    for s,b,k in trials[:settings.get('refine',3)]:
        best=refine(x,k,model,settings.get('passes',5))
        result.append((quickscore(x,best,model),best))
    score,k=max(result,key=lambda z:z[0])
    return {w:model.alphabet[k[i]] for i,w in enumerate(vocab)},float(score)

def pair_fit(lines,model,seed,settings):
    costs=learn(lines,settings)
    ws=[w for l in lines for w in l.words]
    seq=[t for w in ws for t in cut(w,costs)]
    key,margin=fitseq(seq,model,seed,settings)
    result={'schema_version':2,'language':model.name,'space_mode':'hard','units':[
        dict(pos=t[0],glyphs=t[1],out=v,cost=costs[t]) for t,v in key.items()]}
    if settings.get('verbose'):
        print('keys',len(key),'paired',round(sum(cut(w,costs)[0][0]=='start' for w in ws)/len(ws),4),'train',round(margin,4),'sample',kit.decoded(result,lines)[:100])
    return result

def null_fit(lines,model,seed,settings):
    mode=settings.get('mode','one')
    base=search(lines,model,seed,dict(mode=mode))
    U=base['units']
    seq=tokenize(lines,base['space_mode']=='hard',{u['glyphs']:u['cost'] for u in U})
    idx={u['glyphs']:i for i,u in enumerate(U)}
    x=np.array([idx[s] for s in seq])
    k=np.array([model.alphabet.index(u['out']) for u in U])
    weight=np.bincount(x)*np.array([len(s) for s in idx])/sum(map(len,seq))
    live=np.ones(len(k),dtype=bool)
    base_score=float(quickscore(x,k,model))
    best=base_score
    dropped=[]
    for j in range(settings.get('rounds',5)):
        # Avoid dropping tiny exceptional symbols as a way of fitting noise.
        # Only proposals with a positive gain before reassignment get refined.
        cand=[]
        for i in np.flatnonzero(live):
            if weight[i]<.002 or weight[i]+weight[~live].sum()>.087:continue
            xp=x[(x!=i)&live[x]]
            sc=quickscore(xp,k,model)
            if sc>best+.0005:cand.append((sc,i))
        if not cand:break
        score,i=max(cand)
        live[i]=False
        xp=x[live[x]]
        k=refine(xp,k,model,3)
        best=quickscore(xp,k,model)
        dropped.append((U[i]['glyphs'],round(float(weight[i]),4)))
    for i,u in enumerate(U):u['out']=model.alphabet[k[i]] if live[i] else ''
    if settings.get('verbose'):
        print('raw',round(base_score,4),'after',round(float(best),4),'dropped',dropped)
    return base


@lru_cache(maxsize=4)
def cuts_cached(lines,hard,limit,iterations):
    return infer(lines,hard,limit,iterations)

def solve(lines,model,seed,settings):
    lines=tuple(lines)
    mode=settings.get("mode","auto")
    if mode=="paired":
        return pair_fit(lines,model,seed,settings)
    if mode=="nomenclator":
        return code_fit(lines,model,seed,settings)
    if mode in {"null_one","null_free"}:
        return null_fit(lines,model,seed,dict(settings,mode=mode[5:]))
    if mode not in {"one","free","hard","auto"}:
        raise ValueError("unknown mode")
    modes=["one","free","hard","nomenclator"] if mode=="auto" else [mode]
    best=None
    rank=-float("inf")
    for m in modes:
        if m=="nomenclator":
            if not any(len(w)>=5 for l in lines for w in l.words):continue
            candidate=code_fit(lines,model,seed,settings)
        else:
            costs=None if m=="one" else cuts_cached(lines,m=="hard",settings.get("limit",62),settings.get("iterations",12))
            candidate=search(lines,model,seed,dict(settings,mode=m),costs)
        if mode!="auto":return candidate
        v=rule.single(candidate,lines,model,rule.PROPOSED)
        sc=v.over if v.over is not None else -float("inf")
        if best is None or sc>rank:best,rank=candidate,sc
    return best
