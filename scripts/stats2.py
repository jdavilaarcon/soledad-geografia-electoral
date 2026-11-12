from common import *; setup()
import matplotlib.pyplot as plt, statsmodels.api as sm, statsmodels.formula.api as smf
B,C,P,Z=load(); key=['anio','municipio','zona','puesto']
out=pd.read_pickle('out_stats1.pkl')
B['pct_elect_18_25']=100*(B.e18_20+B.e21_25)/B.potencial; B['pct_elect_60mas']=100*B.e60mas/B.potencial
B['pct_elect_mujeres']=100*B.mujeres/B.potencial
B['log_dens']=np.log(B.densidad_hab_km2)
prof_vars={'ISE':'Índice socioeconómico (z)','estrato_promedio':'Estrato promedio','pct_estrato_1':'% viviendas estrato 1','pct_superior':'% educ. superior','pct_internet':'% internet',
 'pct_0_19':'% 0-19 años','pct_60_mas':'% 60+ años','pct_elect_18_25':'% electorado 18-25 (Registraduría)','pct_elect_mujeres':'% mujeres en el censo electoral','densidad_hab_km2':'Densidad hab/km²','pct_uso_mixto':'% uso mixto (negocio en casa)','particip_ALCALDE':'% participación del puesto'}
rows=[]
b0=B[~B.especial.fillna(False)&B.poblacion.notna()]
for (y,mun,corp),c in C[C.corp.isin(['ALCALDE','GOBERNADOR'])&C.tipo.isin(['candidato','blanco'])].groupby(['anio','municipio','corp']):
    tot=c.groupby('nombre').votos.sum(); keep=tot[tot/tot.sum()>=0.04].index
    bb=b0[(b0.anio==y)&(b0.municipio==mun)]
    base={k:(np.average(bb[k].dropna(),weights=bb.loc[bb[k].notna(),'potencial']) if bb[k].notna().any() else np.nan) for k in prof_vars}
    for n in keep:
        s=c[c.nombre==n].merge(bb,on=key)
        r={'anio':y,'municipio':mun,'corp':corp,'candidato':n,'votos':tot[n],'pct_municipal':100*tot[n]/tot.sum()}
        for k in prof_vars:
            ok=s[k].notna(); r[k]=np.average(s.loc[ok,k],weights=s.loc[ok,'votos']) if ok.any() else np.nan
            r['idx_'+k]=100*r[k]/base[k] if base[k] else np.nan
        # regression of share on ISE, age, density (weighted by potencial)
        d=s.dropna(subset=['ISE','pct_60_mas','log_dens','pct_validos'])
        if len(d)>12:
            X=sm.add_constant((d[['ISE','pct_60_mas','log_dens']]-d[['ISE','pct_60_mas','log_dens']].mean())/d[['ISE','pct_60_mas','log_dens']].std())
            m=sm.WLS(d.pct_validos,X,weights=d.potencial).fit(cov_type='HC1')
            for v in ['ISE','pct_60_mas','log_dens']: r['b_'+v]=m.params[v]; r['p_'+v]=m.pvalues[v]
            r['R2']=m.rsquared
        rows.append(r)
    base_r={'anio':y,'municipio':mun,'corp':corp,'candidato':'PROMEDIO ELECTORADO',**base}; rows.append(base_r)
PR=pd.DataFrame(rows); out['perfil_votante']=PR
pd.set_option('display.width',260)
print(PR[['anio','municipio','corp','candidato','pct_municipal','ISE','estrato_promedio','pct_superior','pct_60_mas','pct_elect_18_25','b_ISE','p_ISE','b_pct_60_mas','b_log_dens','R2']].round(2).to_string())
# heatmap of profile index per municipio
for mun in ['SOLEDAD','BARRANQUILLA']:
    pr=PR[(PR.municipio==mun)&(PR.candidato!='PROMEDIO ELECTORADO')&(PR.candidato!='Voto en blanco')].copy()
    pr['lab']=pr.anio.astype(str)+' '+pr.corp.str[:3].replace({'ALC':'Alc','GOB':'Gob'})+' · '+pr.candidato+' ('+pr.pct_municipal.round(0).astype(int).astype(str)+'%)'
    pr=pr.sort_values(['corp','anio','pct_municipal'],ascending=[True,True,False])
    vs=['ISE','pct_estrato_1','pct_superior','pct_internet','pct_0_19','pct_60_mas','pct_elect_18_25','pct_elect_mujeres','densidad_hab_km2','pct_uso_mixto','particip_ALCALDE']
    base=PR[(PR.municipio==mun)&(PR.candidato=='PROMEDIO ELECTORADO')].set_index(['anio','corp'])
    H=np.array([[ (r[v]-base.loc[(r.anio,r.corp),v]) for v in vs] for _,r in pr.iterrows()])
    Hs=H/np.nanstd(H,axis=0)
    fig,ax=plt.subplots(figsize=(14,0.42*len(pr)+2.5))
    ax.imshow(np.clip(Hs,-2.2,2.2),cmap=cmap_div,vmin=-2.2,vmax=2.2,aspect='auto'); ax.grid(False)
    ax.set_yticks(range(len(pr)),pr.lab); ax.set_xticks(range(len(vs)),[prof_vars[v] for v in vs],rotation=35,ha='right')
    for i in range(H.shape[0]):
        for j in range(H.shape[1]):
            vv=H[i,j]
            if np.isnan(vv): continue
            t=f'{vv:+.2f}' if vs[j]=='ISE' else (f'{vv:+,.0f}' if vs[j]=='densidad_hab_km2' else f'{vv:+.1f}')
            ax.text(j,i,t,ha='center',va='center',fontsize=7.5,color='white' if abs(Hs[i,j])>1.4 else INK)
    ax.set_title(f'{mun.title()} — perfil del votante de cada candidato: diferencia frente al electorado promedio\n(promedio ponderado por votos del área de influencia de cada puesto; rojo = por encima, azul = por debajo)',loc='left',fontsize=11)
    save(fig,f'perfil_votante_{mun.lower()}')
# scatter: candidate share vs ISE (Soledad and BQ, alcaldía per year)
for mun in ['SOLEDAD','BARRANQUILLA']:
    fig,axs=plt.subplots(2,3,figsize=(17,10),sharex=True)
    for i,corp in enumerate(['ALCALDE','GOBERNADOR']):
        for j,y in enumerate([2015,2019,2023]):
            ax=axs[i,j]; c=C[(C.corp==corp)&(C.anio==y)&(C.municipio==mun)&(C.tipo=='candidato')]
            top=c.groupby('nombre').votos.sum().sort_values(ascending=False).index[:3]
            for n in top:
                s=c[c.nombre==n].merge(b0,on=key).dropna(subset=['ISE'])
                col=COL.get(n,'#c3c2b7')
                if list(top).count(n) and sum(COL.get(t)==col for t in top)>1 and n!=top[0]: col=CAT[3]
                ax.scatter(s.ISE,s.pct_validos,s=s.potencial/250,color=col,alpha=.55,edgecolor=SURF,linewidth=.8,label=n)
                if len(s)>5:
                    z=np.polyfit(s.ISE,s.pct_validos,1,w=np.sqrt(s.potencial)); xx=np.linspace(s.ISE.min(),s.ISE.max(),10); ax.plot(xx,np.polyval(z,xx),color=col,lw=2)
            ax.set_title(f'{"Alcaldía" if corp=="ALCALDE" else "Gobernación"} {y}',loc='left'); ax.legend(fontsize=8,loc='upper left')
            if i==1: ax.set_xlabel('Índice socioeconómico del área del puesto (z)')
            if j==0: ax.set_ylabel('% votos válidos en el puesto')
    fig.suptitle(f'{mun.title()} — ¿cómo vota cada nivel socioeconómico? (cada punto = puesto; tamaño = potencial)',x=0.02,ha='left',fontweight='bold',fontsize=14)
    save(fig,f'scatter_ise_{mun.lower()}')
B.to_parquet('master_puesto.parquet'); pd.to_pickle(out,'out_stats2.pkl')
