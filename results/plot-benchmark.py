"""Regenerate the manuscript plots from the adjacent CSV files using Matplotlib."""
from pathlib import Path
import argparse
import csv
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
from matplotlib.lines import Line2D
import numpy as np

ROOT = Path(__file__).resolve().parent
INK, RULE, GRID = '#102D46', '#536B82', '#B4C3D1'
STYLES = {
    'EidosSR': ('#083F87', 'o', '-'),
    'Operon': ('#00604D', 's', (0,(5,1.9))),
    'PySR': ('#9C243B', '^', (0,(3,1.4,1,1.4))),
    'DSR': ('#603C84', 'D', (0,(1,1.6))),
}
METHODS = list(STYLES)
BUDGETS = [900,600,300]
plt.rcParams.update({
    'font.family': 'serif', 'font.serif': ['Liberation Serif','Times New Roman','DejaVu Serif'],
    'mathtext.fontset':'stix', 'font.size':9, 'axes.titlesize':9.5, 'axes.titleweight':'bold',
    'axes.labelsize':9.2, 'axes.labelpad':2.3, 'xtick.labelsize':8.5, 'ytick.labelsize':8.5,
    'axes.spines.top':False, 'axes.spines.right':False, 'axes.linewidth':.64,
    'text.color':INK,'axes.labelcolor':INK, 'axes.edgecolor':RULE,'xtick.color':INK,'ytick.color':INK,
    'xtick.major.size':2.6,'ytick.major.size':2.6,'xtick.major.pad':2,'ytick.major.pad':2,
    'lines.solid_capstyle':'round', 'lines.dash_capstyle':'round',
    'legend.frameon':False, 'legend.handlelength':2, 'legend.handletextpad':.5,
    'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none', 'svg.hashsalt':'EidosSR-42',
    'savefig.transparent':True, 'pdf.use14corefonts':False,
})

def data(suffix):
    with (ROOT / f'benchmark-{suffix}.csv').open(newline='') as f:
        return list(csv.DictReader(f))

totals={(x['method'],int(x['seconds'])):x for x in data('totals')}
tasks=data('tasks')
errors=data('errors')
ref={x['task'] for x in tasks if x['family']!='srbench'}
assert len(ref)==310 and len({x['task'] for x in tasks})==324
def stat(m,b,key):
    return int(totals[m,b][key])
def recovered(m,b,k):
    return {x['task'] for x in tasks if x['method']==m and int(x['seconds'])==b
            and x['task'] in ref and int(x['recoveries'])>=k}
def style(m):
    col,mark,ls=STYLES[m]
    return dict(color=col,lw=1.48 if m=='EidosSR' else 1.02,ls=ls,marker=mark,ms=4.3,
                markerfacecolor='none',markeredgewidth=1.04)
def legend(fig, names=METHODS, y=1.01):
    h=[Line2D([],[],**style(m)) for m in names]
    leg=fig.legend(h,names,loc='upper center',bbox_to_anchor=(.51,y),ncol=len(names),
                   columnspacing=1.4,borderaxespad=.05)
    for label,m in zip(leg.get_texts(),names):
        label.set_color(STYLES[m][0])
        if m=='EidosSR':
            label.set_fontweight('bold')
def axes(ax,title):
    ax.set_axisbelow(True)
    ax.grid(axis='y',lw=.42,color=GRID,ls=(0,(1,2.2)))
    ax.set_title(title,loc='left',pad=5)
def label(ax,x,y,t,m,dy=0):
    ax.annotate(t,(x,y),xytext=(4,dy),textcoords='offset points',ha='left',va='center',
                color=STYLES[m][0],weight='bold' if m=='EidosSR' else 'normal',fontsize=8.6,
                annotation_clip=False)

def historical():
    fig,(a,b)=plt.subplots(1,2,figsize=(5.10,2.14))
    fig.subplots_adjust(left=.077,right=.98,bottom=.196,top=.728,wspace=.34)
    legend(fig, y=.986)
    axes(a,'(a)  Tasks recovered')
    axes(b,'(b)  Test error distribution')
    a.set_xlim(.65,11.6)
    a.set_ylim(38,263)
    a.set_yticks([50,100,150,200,250])
    a.set_xticks([1,2,4,6,8,10])
    a.set_xlabel('Minimum successful seeds')
    b.set_xscale('log')
    b.set_xlim(1e-12,1e3)
    b.set_xticks([1e-12,1e-9,1e-6,1e-3,1,1e3])
    b.xaxis.set_minor_locator(mt.NullLocator())
    b.set_ylim(0,1.035)
    b.set_yticks([0,.25,.50,.75,1])
    b.yaxis.set_major_formatter(mt.PercentFormatter(1,decimals=0))
    b.set_xlabel('Test NRMSE threshold')
    b.axvline(.1, color=RULE,ls=(0,(2,2)),lw=.7)
    b.annotate('0.1',(.1,.025),xytext=(-3,1),textcoords='offset points',ha='right',
               va='bottom',color=RULE,fontsize=8.4)
    for m in METHODS:
        col,mark,ls=STYLES[m]
        y=[len(recovered(m,900,k)) for k in range(1,11)]
        assert y[0]==stat(m,900,'any') and y[-1]==stat(m,900,'all')
        a.plot(range(1,11),y,markevery=[0,4,9],**style(m))
        label(a,10,y[-1],str(y[-1]),m,{'Operon':2.5,'PySR':-2}.get(m,0))
        err=np.sort([float(row[f'error{k}']) for row in errors if row['method']==m for k in range(1,11)])
        assert err.size==3240 and np.count_nonzero(err<=.1)==stat(m,900,'passes')
        x=np.unique(np.r_[1e-12,err[(err>1e-12)&(err<1e3)],.1,1e3])
        b.step(x,np.searchsorted(err,x,side='right')/err.size,where='post',color=col,
               ls=ls,lw=1.3 if m=='EidosSR' else .96)
    return fig

def budget():
    fig,plots=plt.subplots(1,2,figsize=(5.1,1.9))
    fig.subplots_adjust(left=.08,right=.993,bottom=.144,top=.72,wspace=.28)
    legend(fig,y=.99)
    for j,(ax,key,n,title) in enumerate(zip(plots,['recoveries','passes'],[3100,3240],
                                          ['(a)  Numerical recovery','(b)  Prediction pass rate'])):
        axes(ax,title)
        ax.set_xlim(-.34,2.78)
        ax.set_ylim(19,84) if j==0 else ax.set_ylim(30,94)
        ax.set_yticks([20,40,60,80] if j==0 else [40,55,70,85])
        ax.yaxis.set_major_formatter(mt.PercentFormatter(100,decimals=0))
        ax.set_xticks([0,1,2],['900 s*','600 s','300 s'])
        for grid in ax.get_ygridlines():
            grid.set_xdata([0,.77])
        ax.axvline(.47,color=RULE,ls=(0,(2.4,2.4)),lw=.64)
        for i,m in enumerate(METHODS):
            y=[stat(m,s,key)*100/n for s in BUDGETS]
            x=np.arange(3,dtype=float)
            if j==0 and m in ('PySR','Operon'):
                x += .046 if m=='Operon' else -.046
            elif j==1 and m in ('DSR','Operon'):
                x[0] += .046 if m=='Operon' else -.046
            col,_,ls=STYLES[m]
            ax.annotate('',(x[2],y[2]),xytext=(x[1],y[1]),
                        arrowprops=dict(arrowstyle='-',shrinkA=2.8,shrinkB=2.8,lw=style(m)['lw'],color=col,ls=ls))
            ax.plot(x,y,**dict(style(m),ls='none'))
            dy=({'PySR':-3.3,'Operon':3.1,'EidosSR':.8} if j==0 else {'PySR':-1.7,'EidosSR':1.7})
            label(ax,2.08,y[2],f'{y[2]:.1f}%',m,dy.get(m,0))
    return fig

def stability():
    fig=plt.figure(figsize=(5.10,1.37))
    ax=fig.add_axes((.453,.23,.514,.54))
    ax.set_ylim(-.5,3.5); ax.set_xlim(0,310)
    ax.set_yticks([]); ax.spines['left'].set_visible(False)
    ax.set_xticks([0,77.5,155,232.5,310],['0','25%','50%','75%','100%'])
    ax.tick_params(axis='x',labelsize=8)
    ax.grid(axis='x',lw=.42,ls=(0,(1,2.2)),color=GRID)
    xx=[.005,.192,.283,.38]
    for x,v in zip(xx,['Method','600 s','300 s','Both']):
        fig.text(x,.863,v,size=8.8,weight='bold',ha='left' if x==xx[0] else 'center',va='center')
    fig.text(.708,.863,'Recovered in all 20 runs',size=9.1,weight='bold',ha='center',va='center')
    for l,r in [(0,.428),(.448,.988)]:
        fig.add_artist(Line2D([l,r],[.77,.77],transform=fig.transFigure,lw=.7,color=RULE))
    joint=[]
    for i,m in enumerate(METHODS):
        col,mark,ls=STYLES[m]
        a,b=(recovered(m,t,10) for t in (600,300))
        n=len(a & b)
        share=100*n/len(ref)
        joint.append(n)
        y=3-i
        for j,(x,value) in enumerate(zip(xx,[m,len(a),len(b),n])):
            fig.text(x,.23+.54*(y+.5)/4,str(value),size=9,ha='left' if j==0 else 'center',va='center',
                     weight='bold' if m=='EidosSR' or j==3 else 'normal',color=col if j in (0,3) else INK)
        ax.plot([0,n-4.4],[y,y],lw=1.3 if i==0 else 1,color=col,ls=ls)
        ax.plot(n,y,marker=mark,ms=4.6,markeredgewidth=1.05,markerfacecolor='none',color=col)
        label(ax,n+2,y,f'{share:.1f}%',m)
    table={r['method']:int(r['both'])for r in data('stability')}
    assert joint==[table[m]for m in METHODS]
    fig.add_artist(Line2D([0,.428],[.23,.23],transform=fig.transFigure,lw=.7,color=RULE))
    return fig

def endpoints():
    fig,(a,b)=plt.subplots(2,1,figsize=(6.65,3.52),sharex=True)
    fig.subplots_adjust(left=.111,right=.982,bottom=.14,top=.812,hspace=.56)
    legend(fig,METHODS[:3])
    axes(a,'(a)  Earliest recorded end of a successful run')
    axes(b,'(b)  Best test error without a recovery or reference')
    a.set_ylabel('Search end (s)'); b.set_ylabel('Test NRMSE')
    a.set_xlim(0,325)
    durations=[float(x['seconds']) for x in data('endpoints') if x['seconds']]
    assert all(0<d<1500 for d in durations)
    a.set_ylim(min(899.70,min(durations)-.12),max(902.47,max(durations)+.17))
    if min(durations)>899 and max(durations)<903:a.set_yticks([900,901,902])
    a.yaxis.set_major_formatter(mt.FormatStrFormatter('%d'))
    b.set_yscale('log'); b.set_ylim(1e-13,1e4)
    b.set_yticks([1e-12,1e-9,1e-6,1e-3,1,1e3])
    b.set_xticks([1,50,100,150,200,257,310,324])
    b.set_xlabel('Task index')
    for ax in (a,b):
        for x in [257.5,310.5]:
            ax.axvline(x,color=RULE,ls='--',lw=.64)
    for i,m in enumerate(METHODS[:3]):
        col,mark,_=STYLES[m]
        for r in data('endpoints'):
            if r['method']!=m:
                continue
            x=int(r['task'])+(i-1)*.28
            y=float(r['best'])
            if r['seconds']:
                a.plot(x,float(r['seconds']),marker='|' if int(r['nominal']) else mark,mfc='none',
                       ms=4.4 if int(r['nominal']) else 2.5,mew=.66,color=col)
            elif math.isfinite(y):
                b.plot(x,np.clip(y,1e-12,1e3),marker=mark,ms=2.7,mfc='none',mew=.64,color=col)
            else:
                b.plot(x,3e3,marker='x',ms=3,color=col)
    return fig

def votes():
    fig,axes_row=plt.subplots(1,3,figsize=(6.7,2.12),sharey=True)
    fig.subplots_adjust(left=.161,right=.966,bottom=.165,top=.729,wspace=.17)
    labels=['Operon','PySR','DSR']
    colors=[STYLES['EidosSR'][0],RULE,STYLES['PySR'][0]]
    params=list(zip(['wins','ties','losses'],['o','|','s'],colors))
    for ax,b in zip(axes_row,BUDGETS):
        axes(ax,'900 s*' if b==900 else f'{b} s')
        ax.set(xlim=(-8,332),ylim=(-.5,5.6),xticks=[0,100,200,324],yticks=range(6))
        ax.set_yticklabels([m+'   '+tag for tag in ['P','R'] for m in labels[::-1]])
        ax.tick_params(left=False)
        ax.axhline(2.5,lw=.62,color=RULE)
        for line in data('votes'):
            if int(line['seconds'])!=b or line['method'] not in labels:
                continue
            y=(5 if line['criterion']=='recovery_first' else 2)-labels.index(line['method'])
            for name,mark,col in params:
                ax.plot(int(line[name]),y,marker=mark,mfc='none',ms=5.2 if mark=='|' else 4.1,mew=1.1,color=col)
    fig.legend([Line2D([],[],ls='none',marker=mark,mfc='none',color=c) for _,mark,c in params],
               ['EidosSR wins','Ties','EidosSR losses'],loc='upper center',ncol=3,borderaxespad=.04)
    return fig

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT)
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    for name,draw in [('historical',historical),('budget',budget),('stability',stability),
                      ('endpoints',endpoints),('votes',votes)]:
        fig=draw()
        fig.savefig(args.out/f'fig-{name}.pdf',metadata={'CreationDate':None})
        if args.preview:
            fig.savefig(args.out/f'fig-{name}.png',dpi=180,transparent=False)
            fig.savefig(args.out/f'fig-{name}.svg')
        plt.close(fig)
