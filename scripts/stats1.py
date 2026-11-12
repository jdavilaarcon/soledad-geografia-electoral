from common import *; setup()
import matplotlib.pyplot as plt, statsmodels.api as sm
from libpysal.weights import KNN
from esda.moran import Moran
B,C,P,Z=load(); key=['anio','municipio','zona','puesto']
out={}
# ---------- municipal summary
rows=[]
for (y,mun),b in B.groupby(['anio','municipio']):
    r={'anio':y,'municipio':mun,'puestos':len(b),'potencial':b.potencial.sum()}
    for k in ['ALCALDE','GOBERNADOR','CONCEJO','ASAMBLEA']: r['particip_'+k]=100*b['votos_'+k].sum()/b.potencial.sum()
    rows.append(r)
S=pd.DataFrame(rows); out['resumen_municipal']=S; print(S.round(1).to_string())
# ---------- zona level
cz=C.groupby(['anio','municipio','zona','corp','tipo','nombre']).votos.sum().reset_index()
bz=B.groupby(['anio','municipio','zona'])[['potencial','votos_ALCALDE','votos_GOBERNADOR','votos_CONCEJO','votos_ASAMBLEA','hombres','mujeres']].sum().reset_index()
for k in ['ALCALDE','GOBERNADOR','CONCEJO','ASAMBLEA']: bz['particip_'+k]=100*bz['votos_'+k]/bz.potencial
bz['dropoff_concejo_vs_alcalde']=100*(bz.votos_CONCEJO-bz.votos_ALCALDE)/bz.votos_ALCALDE
# winner per zona and shares
for corp in ['ALCALDE','GOBERNADOR']:
    v=cz[(cz.corp==corp)&cz.tipo.isin(['candidato','blanco'])]
    v['pct']=100*v.votos/v.groupby(['anio','municipio','zona']).votos.transform('sum')
    w=v[v.tipo=='candidato'].sort_values('pct',ascending=False).groupby(['anio','municipio','zona']).head(2)
    w1=w.groupby(['anio','municipio','zona']).nth(0)[['anio','municipio','zona','nombre','pct']].rename(columns={'nombre':f'ganador_{corp}','pct':f'pct_ganador_{corp}'})
    w2=w.groupby(['anio','municipio','zona']).nth(1)[['anio','municipio','zona','nombre','pct']].rename(columns={'nombre':f'segundo_{corp}','pct':f'pct_segundo_{corp}'})
    bz=bz.merge(w1,on=['anio','municipio','zona'],how='left').merge(w2,on=['anio','municipio','zona'],how='left')
    bz[f'margen_{corp}']=bz[f'pct_ganador_{corp}']-bz[f'pct_segundo_{corp}']
    nm=cz[(cz.corp==corp)&(cz.tipo=='no_marcado')].groupby(['anio','municipio','zona']).votos.sum().rename(f'pct_no_marcados_{corp}')
    bz=bz.merge(nm.reset_index(),on=['anio','municipio','zona'],how='left'); bz[f'pct_no_marcados_{corp}']=100*bz[f'pct_no_marcados_{corp}']/bz[f'votos_{corp}']
    bl=cz[(cz.corp==corp)&(cz.tipo=='blanco')].groupby(['anio','municipio','zona']).votos.sum().rename(f'pct_blanco_{corp}')
    bz=bz.merge(bl.reset_index(),on=['anio','municipio','zona'],how='left'); bz[f'pct_blanco_{corp}']=100*bz[f'pct_blanco_{corp}']/bz[f'votos_{corp}']
Zc=pd.read_parquet('censo_zona_influencia.parquet'); bz=bz.merge(Zc,on=['anio','municipio','zona'],how='left')
bz['peso_electoral_pct']=100*bz.potencial/bz.groupby(['anio','municipio']).potencial.transform('sum')
bz['peso_votos_alcalde_pct']=100*bz.votos_ALCALDE/bz.groupby(['anio','municipio']).votos_ALCALDE.transform('sum')
out['zonas']=bz
print(bz[bz.municipio=='SOLEDAD'][['anio','zona','potencial','particip_ALCALDE','particip_CONCEJO','ganador_ALCALDE','pct_ganador_ALCALDE','margen_ALCALDE','ganador_GOBERNADOR','pct_ganador_GOBERNADOR','estrato_promedio','pct_superior']].round(1).to_string())
# heatmap participation zona x year
for mun in ['SOLEDAD','BARRANQUILLA']:
    fig,axs=plt.subplots(1,2,figsize=(12,7 if mun=='SOLEDAD' else 13),sharey=True)
    for ax,k,t in zip(axs,['particip_ALCALDE','particip_CONCEJO'],['Alcaldía','Concejo']):
        h=bz[bz.municipio==mun].pivot(index='zona',columns='anio',values=k)
        im=ax.imshow(h.values,cmap=cmap_seq,vmin=35,vmax=85,aspect='auto'); ax.grid(False)
        ax.set_xticks(range(h.shape[1]),h.columns); ax.set_yticks(range(h.shape[0]),[f'Zona {z}' for z in h.index])
        for i in range(h.shape[0]):
            for j in range(h.shape[1]):
                vv=h.values[i,j]
                if not np.isnan(vv): ax.text(j,i,f'{vv:.0f}',ha='center',va='center',fontsize=8,color='white' if vv>62 else INK)
        ax.set_title(f'% participación — {t}',loc='left')
    fig.suptitle(f'{mun.title()} — participación por zona y año (zonas 90/98/99: censo, cárceles y rural)',x=0.02,ha='left',fontweight='bold'); save(fig,f'heat_participacion_zona_{mun.lower()}')
# ---------- uniformity
U=[]
for (y,mun,corp),c in C[C.corp.isin(['ALCALDE','GOBERNADOR'])].groupby(['anio','municipio','corp']):
    tot=c[c.tipo=='candidato'].groupby('nombre').votos.sum().sort_values(ascending=False); wn=tot.index[0]; sn=tot.index[1]
    s=c[c.nombre==wn].merge(B[key+['x','y','potencial','ISE','especial']],on=key); s=s[~s.especial&s.x.notna()]
    wp=c[c.tipo=='candidato'].sort_values('votos',ascending=False).groupby(key).head(1)
    w=KNN.from_array(s[['x','y']].values,k=6); w.transform='r'; mi=Moran(s.pct_validos.values,w,permutations=999)
    U.append({'anio':y,'municipio':mun,'corp':corp,'ganador':wn,'segundo':sn,'pct_ganador_municipal':100*tot.iloc[0]/c[c.tipo.isin(['candidato','blanco'])].votos.sum(),
      'pct_puestos_ganados':100*(wp.nombre==wn).mean(),'p10_pct_puesto':s.pct_validos.quantile(.1),'p90_pct_puesto':s.pct_validos.quantile(.9),
      'desv_est':s.pct_validos.std(),'coef_variacion':s.pct_validos.std()/s.pct_validos.mean(),'moran_I':mi.I,'moran_p':mi.p_sim,
      'corr_con_ISE':s[['pct_validos','ISE']].corr().iloc[0,1]})
U=pd.DataFrame(U); out['uniformidad']=U; print(U.round(2).to_string())
pd.to_pickle(out,'out_stats1.pkl')
