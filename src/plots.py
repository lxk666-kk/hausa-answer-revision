def plot(stats,directory):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    from pathlib import Path
    plt.rcParams.update({'font.family':'Microsoft YaHei' if Path('C:/Windows/Fonts/msyh.ttc').exists() else 'DejaVu Sans',
                         'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,
                         'font.size':12,'text.color':'#16344a'})
    names=['B0','B1','B2','B3','M']
    s=stats['assisted']
    data=[s['methods'][m] for m in names]
    fig,axs=plt.subplots(1,2,figsize=(10,3.25),layout='constrained')
    y=np.arange(5)
    for a in axs:
        a.set_yticks(y,names)
        a.invert_yaxis()
        a.grid(axis='x',alpha=.2)
        a.set_axisbelow(True)
    a,b=axs
    bars=a.barh(y,[100*m['accuracy'] for m in data],height=.6,color=['#9bb5c4','#9bb5c4','#294963','#9bb5c4','#007c74'])
    a.bar_label(bars,fmt='%.2f',padding=4)
    a.set(xlim=(0,49),xlabel='全题准确率（%）')
    for field,sign,color in [('gain',1,'#007c74'),('loss',-1,'#bc5138')]:
        v=[m[field]*sign for m in data]
        bars=b.barh(y,v,height=.6,color=color)
        b.bar_label(bars,labels=[str(abs(n)) if n else '' for n in v],padding=4)
    b.axvline(0,color='#456',lw=.7)
    b.set(xlim=(-220,180),xlabel='改错（左）与改对（右）题数')
    b.set_xticks([-200,-100,0,100],['200','100','0','100'])
    fig.savefig(directory/'comparison.png',dpi=240)
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,2.2),layout='constrained')
    for i,k in enumerate(['filtered','assisted']):
        p=stats[k]['paired']
        lo,hi=p['ci']
        ax.plot([lo,hi],[i,i],lw=3,color='#177b78')
        ax.scatter(p['pp'],i,s=70,color='#17344c',zorder=3)
        ax.text(hi+.12,i,f"{p['pp']:+.2f}  [{lo:.2f}, {hi:.2f}]",va='center')
    ax.set_yticks([0,1],['无翻译','翻译辅助'])
    ax.axvline(0,color='#bc5138',ls='--')
    ax.set_ylim(-.5,1.5)
    ax.set_xlim(right=ax.get_xlim()[1]+3.5)
    ax.set_xlabel('M 相对 B2 的准确率差（百分点）')
    fig.savefig(directory/'interval.png',dpi=240)
    plt.close(fig)
