"""STAT 6130 final project, dataset 402: regression of office rent per square foot.

Usage: python3 analysis.py data_402.txt <outdir> available_402.txt
Writes <outdir>/res.json (every number quoted in the report) and <outdir>/diag.png.
Methods are limited to those used in the course: least squares, dummy variables, interactions,
reciprocal and log transformations, t-ratios and p-values, estimate +/- 2 SE confidence intervals,
predicted +/- 2 RMSE prediction intervals, residual plots and stepwise regression.
"""
import json, sys
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

SQ = 50000


def load(p):
    d = pd.read_csv(p); d.columns = [c.replace('.', '_').replace('/', '_') for c in d.columns]
    d['RentSqft'] = d.RentTotal / d.SqftLease; d['InvSqft'] = 1 / d.SqftLease; d['ParkSqft'] = d.Parking / d.SqftLease
    d['LogReno'] = np.log(1 + d.Renovation); return d


raw = load(sys.argv[1]); raw['id'] = np.arange(1, len(raw) + 1)
ok = raw[(raw.RentSqft > 0) & (raw.RentSqft < 200)].copy()      # drops rows 54 and 197 (recording errors)
d = ok[ok.id != 158].copy()                                      # drops the 185 sq ft lease
avail = load(sys.argv[3]) if len(sys.argv) > 3 else None

TERMS = ['InvSqft', 'C(Location)', 'InvSqft:C(Location)', 'ParkSqft', 'LeaseLen', 'LogReno', 'Wiring', 'Wiring:LogReno',
         'Occupancy', 'Restaurant']
EXTRA = ['Exercise', 'Age', 'DistCity', 'DistAirp', 'DriveAirp', 'DistHosp', 'FloorsBldg', 'SqftFloor', 'Elevators',
         'FloorLease', 'Renewable', 'C(FirmType)']
form = lambda terms, y='RentSqft': y + ' ~ ' + ' + '.join(terms)
fit = lambda terms, data=d, y='RentSqft': smf.ols(form(terms, y), data).fit()
m = fit(TERMS); rmse = m.mse_resid ** .5
P = lambda mod: float(mod.predict(avail)[0]) if avail is not None else None


def coef2(mod, name):
    """Estimate, estimate - 2 SE, estimate + 2 SE and SE of one coefficient, read from the regression output."""
    e, s = float(mod.params[name]), float(mod.bse[name]); return [e, e - 2 * s, e + 2 * s, s]


def added_p(mod, base_names):
    """t-ratio p-values of the coefficients a larger model adds to a smaller one."""
    return {k: float(mod.pvalues[k]) for k in mod.params.index if k not in base_names}


def term_p(big, terms, t):
    """p-value used to judge a term: the smallest t-ratio p-value among the coefficients it contributes."""
    small = fit([x for x in terms if x != t]); return min(added_p(big, set(small.params.index)).values())


out = dict(n=int(m.nobs), r2=m.rsquared, adjr2=m.rsquared_adj, rmse=rmse, F=m.fvalue, Fp=m.f_pvalue, dfm=m.df_model, dfr=m.df_resid)
out['coef'] = [dict(name=k, b=m.params[k], se=m.bse[k], t=m.tvalues[k], p=m.pvalues[k], lo=m.params[k] - 2 * m.bse[k],
                    hi=m.params[k] + 2 * m.bse[k]) for k in m.params.index]

# fit on the original (total rent) scale, after reversing the per-square-foot transformation
pt = m.fittedvalues * d.SqftLease
out['r2_total'] = float(1 - ((d.RentTotal - pt) ** 2).sum() / ((d.RentTotal - d.RentTotal.mean()) ** 2).sum())
out['r2_total_corr'] = float(np.corrcoef(pt, d.RentTotal)[0, 1] ** 2)

# residual checks
z = m.resid / rmse
out['within1'] = float((abs(z) <= 1).mean()); out['within2'] = float((abs(z) <= 2).mean())
out['n_gt3'] = int((abs(z) > 3).sum()); out['n_gt4'] = int((abs(z) > 4).sum()); out['max_abs_z'] = float(abs(z).max())
out['sd_loc'] = d.assign(r=m.resid).groupby('Location').r.std().to_dict()
out['n_loc'] = d.Location.value_counts().to_dict()

# quantities read off the same model refitted with a different baseline (identical fit, different reference point)
SN, SO = 'C(Location)[T.SUBNEW]', 'C(Location)[T.SUBOLD]'
out['fixed'] = {loc: coef2(fit([t.replace('C(Location)', f"C(Location, Treatment('{loc}'))") for t in TERMS]), 'InvSqft')
                for loc in ['CITY', 'SUBNEW', 'SUBOLD']}                                   # fixed cost in each location
m50 = fit(TERMS, d.assign(InvSqft=d.InvSqft - 1 / SQ))                                    # size measured from 50,000 sq ft
out['loc50'] = dict(SUBNEW=coef2(m50, SN), SUBOLD=coef2(m50, SO))                         # location difference at 50,000 sq ft
out['wiring_prem'] = {r: coef2(fit(TERMS, d.assign(LogReno=d.LogReno - np.log(1 + r))), 'Wiring[T.YES]')
                      for r in [0, 2, 5, 10, 20]}                                         # wiring premium r years after renovation
out['n_wired_old'] = int(((d.Wiring == 'YES') & (d.Renovation > 10)).sum())

# how the model was built: adjusted R-squared at each step
lin = [t for t in TERMS if t not in ('LogReno', 'Wiring:LogReno')] + ['Renovation']
steps = {'linear_reno': fit(lin), 'log_reno': fit([t for t in TERMS if t != 'Wiring:LogReno']),
         'no_fixed_by_loc': fit([t for t in TERMS if t != 'InvSqft:C(Location)']), 'final': m}
out['steps'] = {k: dict(adjr2=v.rsquared_adj, rmse=v.mse_resid ** .5, pred=P(v)) for k, v in steps.items()}
out['p_inter'] = {t: term_p(m, TERMS, t) for t in ['InvSqft:C(Location)', 'Wiring:LogReno']}

# predictors left out: p-value when each is added to the final model, and the fit with all of them
out['add_one'] = {t: term_p(fit(TERMS + [t]), TERMS + [t], t) for t in EXTRA}
full = fit(TERMS + EXTRA); out['full_adjr2'] = full.rsquared_adj

# backward stepwise at 0.05 from all candidate terms, keeping main effects that appear in an interaction
cur, removed = TERMS + EXTRA, []
while True:
    big = fit(cur)
    locked = {x for t in cur if ':' in t for x in t.split(':')}
    ps = {t: term_p(big, cur, t) for t in cur if t not in locked}
    worst = max(ps, key=ps.get)
    if ps[worst] <= 0.05: break
    removed.append([worst, ps[worst]]); cur = [t for t in cur if t != worst]
out['stepwise'] = dict(kept=cur, removed=removed)

# other terms screened (described in words only in the report)
scr = {}
for nm, add in [('Loc_x_Lease', ['C(Location):LeaseLen']), ('Wiring_x_Loc', ['Wiring:C(Location)']), ('Park_x_Loc', ['ParkSqft:C(Location)']),
                ('LogReno_sq', ['I(LogReno**2)']), ('Lease_sq', ['I(LeaseLen**2)'])]:
    mm_ = fit(TERMS + add); scr[nm] = dict(adjr2=mm_.rsquared_adj, p=sorted(added_p(mm_, set(m.params.index)).values()), pred=P(mm_))
out['screen'] = scr
ml = fit(TERMS, y='np.log(RentSqft)')
out['log_y'] = dict(adjr2=ml.rsquared_adj, r2_back=float(np.corrcoef(np.exp(ml.fittedvalues), d.RentSqft)[0, 1] ** 2),
                    r2_final_corr=float(np.corrcoef(m.fittedvalues, d.RentSqft)[0, 1] ** 2))

# sensitivity: row 158 retained; three largest residuals removed
m158 = fit(TERMS, ok); r158 = raw[raw.id == 158].iloc[0]
out['row158'] = dict(sqft=float(r158.SqftLease), loc=r158.Location, inv=float(r158.InvSqft), max_inv_other=float(d.InvSqft.max()),
                     min_sqft_other=float(d.SqftLease.min()), b={k: float(m158.params[k]) for k in m158.params.index}, pred=P(m158),
                     adjr2=m158.rsquared_adj)
big3 = abs(m.resid).sort_values().index[-3:]; m3 = fit(TERMS, d.drop(big3))
out['no_big3'] = dict(pred=P(m3), max_p=float(m3.pvalues.drop('ParkSqft').max()), park_p=float(m3.pvalues['ParkSqft']))

# correlations between predictors
num = d.assign(Rest=(d.Restaurant == 'YES') * 1, Exer=(d.Exercise == 'YES') * 1, Wire=(d.Wiring == 'YES') * 1,
               City=(d.Location == 'CITY') * 1, SubNew=(d.Location == 'SUBNEW') * 1, SubOld=(d.Location == 'SUBOLD') * 1)
cols = ['InvSqft', 'ParkSqft', 'LeaseLen', 'LogReno', 'Occupancy', 'Rest', 'Wire', 'City', 'SubNew', 'SubOld']
c = num[cols].corr(); pairs = [(abs(c.loc[a, b]), a, b, c.loc[a, b]) for i, a in enumerate(cols) for b in cols[i + 1:]
                               if not {a, b} <= {'City', 'SubNew', 'SubOld'}]
out['top_corr'] = [[a, b, float(r)] for _, a, b, r in sorted(pairs, reverse=True)[:4]]
out['corr_misc'] = dict(Rest_Exer=float(num.Rest.corr(num.Exer)), Age_Reno=float(d.Age.corr(d.Renovation)),
                        DistAirp_DriveAirp=float(d.DistAirp.corr(d.DriveAirp)),
                        exer_n=int(num.Exer.sum()), exer_with_rest=int((num.Exer * num.Rest).sum()))

# scenarios for the client's space
def pred(rows, mod=m):
    nw = pd.DataFrame(rows); nw['InvSqft'] = 1 / nw.SqftLease; nw['ParkSqft'] = nw.Parking / nw.SqftLease
    nw['LogReno'] = np.log(1 + nw.Renovation); return mod.predict(nw)
out['med'] = {k: float(d[k].median()) for k in ['Occupancy', 'Renovation', 'SqftLease', 'RentSqft', 'Parking', 'LeaseLen']}
base = dict(SqftLease=SQ, Parking=0, LeaseLen=3, Renovation=5, Wiring='YES', Location='CITY', Occupancy=round(out['med']['Occupancy'], 2), Restaurant='NO')
out['base'] = base; sc = []
for loc in ['CITY', 'SUBNEW', 'SUBOLD']:
    for L in [3, 5, 10]:
        for am in ['NO', 'YES']:
            f_ = float(pred([dict(base, Location=loc, LeaseLen=L, Restaurant=am)])[0])
            sc.append(dict(loc=loc, L=L, am=am, fit=f_, lo=f_ - 2 * rmse, hi=f_ + 2 * rmse))
out['scen'] = sc

# the available property (never used in fitting)
if avail is not None:
    r = avail.iloc[0]; f_ = P(m)
    keep = ['RentTotal', 'SqftLease', 'Renovation', 'LeaseLen', 'Age', 'Location', 'Occupancy', 'Restaurant', 'Wiring', 'Exercise', 'Parking', 'RentSqft']
    out['avail'] = dict(row={k: (v if isinstance(v, str) else float(v)) for k, v in r.items() if k in keep},
                        fit=f_, lo=f_ - 2 * rmse, hi=f_ + 2 * rmse, lo1=f_ - rmse, hi1=f_ + rmse)
    for k in ['SqftLease', 'Renovation', 'LeaseLen', 'Occupancy', 'Parking']: out['avail'][k + '_rng'] = [float(d[k].min()), float(d[k].max())]
    alt = [out['steps'][k]['pred'] for k in ('linear_reno', 'log_reno', 'no_fixed_by_loc')] + [v['pred'] for v in scr.values()] + \
          [out['row158']['pred'], out['no_big3']['pred'], P(fit(TERMS + ['Exercise'])), P(fit([t for t in TERMS if t != 'ParkSqft']))]
    out['avail']['alt_rng'] = [min(alt), max(alt)]
json.dump(out, open(sys.argv[2] + '/res.json', 'w'), indent=1, default=float)

# ---------------------------------------------------------------- figure (text 12 pt serif to match the report)
C = '#257de0'; C2 = '#b3541e'; ink = '#000000'
plt.rcParams.update({'font.family': 'Liberation Serif', 'font.size': 12, 'axes.edgecolor': ink, 'axes.labelcolor': ink, 'xtick.color': ink,
                     'ytick.color': ink, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.titlesize': 12,
                     'axes.titleweight': 'bold', 'axes.titlelocation': 'left'})
fig, ax = plt.subplots(2, 2, figsize=(6.8, 4.0), dpi=300); ax = ax.ravel()
kw = dict(s=9, color=C, alpha=.65, linewidths=0)
ax[0].scatter(m.fittedvalues, d.RentSqft, **kw); lim = [14, 58]; ax[0].plot(lim, lim, color=ink, lw=.8)
ax[0].set(title='A. Actual vs. predicted', xlabel='Predicted rent ($/sq ft)', ylabel='Actual rent ($/sq ft)')
ax[1].scatter(m.fittedvalues, m.resid, **kw); ax[1].axhline(0, color=ink, lw=.8)
ax[1].set(title='B. Residuals vs. predicted', xlabel='Predicted rent ($/sq ft)', ylabel='Residual ($/sq ft)')
ax[2].hist(m.resid, bins=np.arange(-9, 10.5, 1.5), color=C, alpha=.75, edgecolor='white', linewidth=.8)
ax[2].set(title='C. Histogram of residuals', xlabel='Residual ($/sq ft)', ylabel='Number of leases')
for w, col, mk in [('NO', C, 'o'), ('YES', C2, 's')]:
    s = d.Wiring == w; ax[3].scatter(d.Renovation[s], m.resid[s], s=9, color=col, alpha=.65, linewidths=0, marker=mk)
ax[3].axhline(0, color=ink, lw=.8)
ax[3].legend(handles=[plt.Line2D([], [], color=C, marker='o', ms=4, lw=0, label='Old wiring'),
                      plt.Line2D([], [], color=C2, marker='s', ms=4, lw=0, label='New wiring')], frameon=False, fontsize=12,
             handletextpad=0.1, borderaxespad=0, loc='upper right', ncol=2, columnspacing=0.8, labelcolor=ink)
ax[3].set_ylim(-9, 15); ax[3].set(title='D. Residuals vs. renovation', xlabel='Years since renovation', ylabel='Residual ($/sq ft)')
for a_ in ax: a_.grid(color='#dddddd', lw=.5); a_.set_axisbelow(True)
fig.tight_layout(w_pad=1.0, h_pad=0.6); fig.savefig(sys.argv[2] + '/diag.png')
print(json.dumps({k: v for k, v in out.items() if k not in ('scen',)}, indent=1, default=float))
