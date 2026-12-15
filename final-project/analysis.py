import pandas as pd, numpy as np, sys, json
import statsmodels.formula.api as smf, statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor as vif
from scipy import stats
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

def load(p):
    d=pd.read_csv(p); d.columns=[c.replace('.','_') for c in d.columns]
    d['RentSqft']=d.RentTotal/d.SqftLease; d['InvSqft']=1/d.SqftLease; d['ParkSqft']=d.Parking/d.SqftLease
    d['LogReno']=np.log(1+d.Renovation); return d
raw=load(sys.argv[1]); raw['id']=np.arange(1,len(raw)+1)
d=raw[(raw.RentSqft>0)&(raw.RentSqft<200)&(raw.id!=158)].copy()
F="RentSqft ~ InvSqft + ParkSqft + LeaseLen + LogReno + Wiring + Wiring:LogReno + C(Location) + Occupancy + Restaurant + Exercise"
m=smf.ols(F,d).fit(); rob=m.get_robustcov_results('HC3')
out={'n':int(m.nobs),'r2':m.rsquared,'adjr2':m.rsquared_adj,'rmse':m.mse_resid**.5,'F':m.fvalue,'dfm':m.df_model,'dfr':m.df_resid}
ci=m.conf_int()
out['coef']=[dict(name=n,b=m.params[n],se=m.bse[n],t=m.tvalues[n],p=m.pvalues[n],lo=ci.loc[n,0],hi=ci.loc[n,1],prob=float(rob.pvalues[i]),serob=float(rob.bse[i])) for i,n in enumerate(m.params.index)]
X=m.model.exog; out['vif']={n:vif(X,i) for i,n in enumerate(m.model.exog_names) if i>0}
out['bp_p']=het_breuschpagan(m.resid,X)[1]; out['sw_p']=stats.shapiro(m.resid)[1]
inf=m.get_influence(); h=inf.hat_matrix_diag; cook=inf.cooks_distance[0]; rst=inf.resid_studentized_external
out['loocv']=float(np.sqrt(np.mean((m.resid/(1-h))**2))); out['maxcook']=float(cook.max()); out['maxlev']=float(h.max()); out['n_rst3']=int((abs(rst)>3).sum())
out['cov_wiring']=[m.params['Wiring[T.YES]'],m.params['Wiring[T.YES]:LogReno']]
FULL=F+' + Age + DistCity + DistAirp + DriveAirp + DistHosp + FloorsBldg + SqftFloor + Elevators + FloorLease + Renewable + C(FirmType)'
mf=smf.ols(FULL,d).fit(); a_=sm.stats.anova_lm(m,mf).iloc[1]; out['dropF']=[float(a_['F']),float(a_['df_diff']),float(mf.df_resid),float(a_['Pr(>F)']),float(mf.rsquared_adj)]
out['sd_loc']=(d.assign(r=m.resid).groupby('Location').r.std()).to_dict()
# joint test restaurant+exercise; exercise alone
out['amen_p']=float(m.f_test("Restaurant[T.YES]=0, Exercise[T.YES]=0").pvalue)
t=m.t_test("Restaurant[T.YES]+Exercise[T.YES]=0"); out['amen_both']=[float(t.effect[0]),*map(float,t.conf_int()[0])]
# wiring premium at reno 0,2,5,10
wp={}
for r in [0,2,5,10,20]:
    t=m.t_test(f"Wiring[T.YES] + {np.log(1+r)}*Wiring[T.YES]:LogReno = 0"); wp[r]=[float(t.effect[0]),*map(float,t.conf_int()[0])]
out['wiring_prem']=wp
# slope of logreno with wiring
t=m.t_test("LogReno + Wiring[T.YES]:LogReno=0"); out['reno_wired']=[float(t.effect[0]),*map(float,t.conf_int()[0])]
def pred(rows,alpha=.05):
    n=pd.DataFrame(rows); n['InvSqft']=1/n.SqftLease; n['ParkSqft']=n.Parking/n.SqftLease; n['LogReno']=np.log(1+n.Renovation)
    p=m.get_prediction(n).summary_frame(alpha=alpha); return n,p
base=dict(SqftLease=50000,Parking=0,LeaseLen=3,Renovation=5,Wiring='YES',Location='CITY',Occupancy=0.88,Restaurant='NO',Exercise='NO')
sc=[]
for loc in ['CITY','SUBNEW','SUBOLD']:
    for L in [3,5,10]:
        for am in ['NO','YES']:
            r=dict(base,Location=loc,LeaseLen=L,Restaurant=am,Exercise=am); n,p=pred([r])
            sc.append(dict(loc=loc,L=L,am=am,fit=float(p['mean'][0]),lo=float(p.obs_ci_lower[0]),hi=float(p.obs_ci_upper[0])))
out['scen']=sc
out['med']={k:float(d[k].median()) for k in ['Occupancy','Renovation','SqftLease','RentSqft','Parking']}
out['range_sqft']=[float(d.SqftLease.min()),float(d.SqftLease.max())]
if len(sys.argv)>3:
    a=load(sys.argv[3]); n,p=pred(a.to_dict('records')); n5,p5=pred(a.to_dict('records'),alpha=.5)
    r=a.iloc[0]
    out['avail']=dict(row={k:(v if isinstance(v,str) else float(v)) for k,v in r.items() if k in ['RentTotal','SqftLease','Renovation','LeaseLen','Age','Location','Occupancy','Restaurant','Wiring','Exercise','Parking','RentSqft','DistCity','FirmType','Renewable']},
        fit=float(p['mean'][0]),lo=float(p.obs_ci_lower[0]),hi=float(p.obs_ci_upper[0]),lo50=float(p5.obs_ci_lower[0]),hi50=float(p5.obs_ci_upper[0]),se_pred=float(np.sqrt(p.mean_se[0]**2+m.mse_resid)))
    out['avail']['lev']=float(p.mean_se[0]**2/m.mse_resid)
    for k in ['SqftLease','Renovation','LeaseLen','Occupancy','Parking','ParkSqft']: out['avail'][k+'_rng']=[float(d[k].min()),float(d[k].max())]
json.dump(out,open(sys.argv[2]+'/res.json','w'),indent=1,default=float)
# figure
C='#000000'; ink='#000000'; sec='#000000'
plt.rcParams.update({'font.family':'Liberation Serif','font.size':12,'axes.edgecolor':'#000000','axes.labelcolor':ink,'xtick.color':sec,'ytick.color':sec,'axes.spines.top':False,'axes.spines.right':False,'axes.titlesize':12,'axes.titleweight':'bold','axes.titlelocation':'left'})
fig,ax=plt.subplots(2,2,figsize=(6.8,4.0),dpi=300); ax=ax.ravel()
kw=dict(s=9,color=C,alpha=.55,linewidths=0)
ax[0].scatter(m.fittedvalues,d.RentSqft,**kw); lim=[14,58]; ax[0].plot(lim,lim,color=sec,lw=.8); ax[0].set(title='A. Actual vs. predicted',xlabel='Predicted rent ($/sq ft)',ylabel='Actual rent ($/sq ft)')
ax[1].scatter(m.fittedvalues,rst,**kw); ax[1].axhline(0,color=sec,lw=.8); ax[1].set(title='B. Residuals vs. fitted',xlabel='Predicted rent ($/sq ft)',ylabel='Studentized residual')
(osm,osr),(sl,ic,_)=stats.probplot(rst,dist='norm'); ax[2].scatter(osm,osr,**kw); ax[2].plot(osm,sl*osm+ic,color=sec,lw=.8); ax[2].set(title='C. Normal quantile plot',xlabel='Normal quantile',ylabel='Studentized residual')
# renovation partial-residual by wiring
pr=m.resid+m.params['LogReno']*d.LogReno+(d.Wiring=='YES')*(m.params['Wiring[T.YES]']+m.params['Wiring[T.YES]:LogReno']*d.LogReno)
C2='#000000'; CO='#8c8c8c'
for w,c,lab,mk,ls in [('NO',CO,'Old wiring','o','-'),('YES',C2,'New wiring','s','--')]:
    s=d.Wiring==w; ax[3].scatter(d.Renovation[s],pr[s],s=9,color=c,alpha=.8,linewidths=0,marker=mk,zorder=3 if w=='YES' else 2)
    g=np.linspace(0,82 if w=='NO' else 45,100); ax[3].plot(g,m.params['LogReno']*np.log(1+g)+(w=='YES')*(m.params['Wiring[T.YES]']+m.params['Wiring[T.YES]:LogReno']*np.log(1+g)),color='#000000',lw=1.4,ls=ls,zorder=4)
ax[3].legend(handles=[plt.Line2D([],[],color='#000000',marker='o',mfc=CO,mec=CO,ms=4,lw=1.4,label='Old wiring'),plt.Line2D([],[],color='#000000',marker='s',mfc=C2,mec=C2,ms=4,lw=1.4,ls='--',label='New wiring')],frameon=False,fontsize=12,handlelength=2.2,borderaxespad=0,loc='upper right',labelcolor=ink)
ax[3].set(title='D. Renovation effect',xlabel='Years since renovation',ylabel='Partial residual ($/sq ft)')
for a in ax: a.grid(color='#dddddd',lw=.5); a.set_axisbelow(True)
fig.tight_layout(w_pad=1.0,h_pad=0.6); fig.savefig(sys.argv[2]+'/diag.png')
print(json.dumps(out,indent=1,default=float))
