from common import *; setup()
import matplotlib.pyplot as plt, re
from unidecode import unidecode
B,C,P,Z=load(); key=['anio','municipio','zona','puesto']
out=pd.read_pickle('out_stats2.pkl')
r=pd.read_parquet('resultados_mesa.parquet'); r['puesto']=r.puesto.astype(str).str.zfill(2)
def pnorm(s):
    s=unidecode(str(s)).upper().strip()
    for k,v in [('CAMBIO RADICAL','Cambio Radical'),('LIBERAL','Liberal'),('CONSERVADOR','Conservador'),('DE LA U','La U'),('SOCIAL DE UNIDAD NACIONAL','La U'),('CENTRO DEMOCRATICO','Centro Democrático'),
                ('ALIANZA VERDE','Alianza Verde'),('POLO','Polo'),('MAIS','MAIS'),('INDIGENA Y SOCIAL','MAIS'),('ALIANZA SOCIAL INDEPENDIENTE','ASI'),('AUTORIDADES INDIGENAS','AICO'),('COLOMBIA HUMANA','Colombia Humana'),
                ('PACTO HISTORICO','Pacto Histórico'),('COLOMBIA JUSTA','Colombia Justa Libres'),('UNION PATRIOTICA','Unión Patriótica'),('OPCION CIUDADANA','Opción Ciudadana'),('ECOLOGISTA','Ecologista'),
                ('NUEVO LIBERALISMO','Nuevo Liberalismo'),('FUERZA CIUDADANA','Fuerza Ciudadana'),('COMUNES','Comunes'),('DIGNIDAD','Dignidad'),('SALVACION NACIONAL','Salvación Nacional'),('LA FUERZA DE LA PAZ','La Fuerza de la Paz'),
                ('GENTE EN MOVIMIENTO','Gente en Movimiento'),('COLOMBIA RENACIENTE','Colombia Renaciente'),('EN MARCHA','En Marcha'),('LIGA','Liga Gobernantes Anticorrupción')]:
        if k in s: return v
    if s.startswith('VOTOS EN BLANCO') or s=='CANDIDATOS TOTALES': return None
    return s.title()[:40]
co=r[r.corp=='CONCEJO'].copy()
co['tipo']=np.select([co.cod_cand==996,co.cod_cand==997,co.cod_cand==998],['blanco','nulo','no_marcado'],'lista')
co.loc[co.tipo=='blanco','partido_n']='Voto en blanco'
co.loc[co.tipo=='lista','partido_n']=co.loc[co.tipo=='lista','partido'].map(pnorm)
co['es_preferente']=(co.tipo=='lista')&(co.cod_cand!=0)
val=co[co.tipo.isin(['lista','blanco'])]
# party share by zona
pz=val.groupby(['anio','municipio','zona','partido_n']).votos.sum().reset_index()
pz['pct']=100*pz.votos/pz.groupby(['anio','municipio','zona']).votos.transform('sum')
pm=val.groupby(['anio','municipio','partido_n']).votos.sum().reset_index(); pm['pct']=100*pm.votos/pm.groupby(['anio','municipio']).votos.transform('sum')
out['concejo_partidos_municipio']=pm.sort_values(['anio','municipio','votos'],ascending=[1,1,0])
out['concejo_partidos_zona']=pz
print(pm.sort_values(['anio','municipio','votos'],ascending=[1,1,0]).groupby(['anio','municipio']).head(7).round(1).to_string())
# heatmap party x zona per municipio-year (top 8 parties)
for mun in ['SOLEDAD','BARRANQUILLA']:
    fig,axs=plt.subplots(1,3,figsize=(20,8 if mun=='SOLEDAD' else 13),gridspec_kw={'wspace':0.45})
    for ax,y in zip(axs,[2015,2019,2023]):
        top=pm[(pm.anio==y)&(pm.municipio==mun)&(pm.partido_n!='Voto en blanco')].nlargest(8,'votos').partido_n.tolist()
        h=pz[(pz.anio==y)&(pz.municipio==mun)&pz.partido_n.isin(top)].pivot(index='zona',columns='partido_n',values='pct')[top].fillna(0)
        ax.imshow(h.values,cmap=cmap_seq,vmin=0,vmax=np.nanpercentile(h.values,97),aspect='auto'); ax.grid(False)
        ax.set_xticks(range(len(top)),top,rotation=45,ha='right',fontsize=8); ax.set_yticks(range(len(h)),[f'Z{z}' for z in h.index],fontsize=8)
        for i in range(h.shape[0]):
            for j in range(h.shape[1]):
                vv=h.values[i,j]; ax.text(j,i,f'{vv:.0f}',ha='center',va='center',fontsize=7,color='white' if vv>np.nanpercentile(h.values,70) else INK)
        ax.set_title(f'Concejo {y}',loc='left')
    fig.suptitle(f'{mun.title()} — % de votos válidos al Concejo por partido y zona (8 partidos principales)',x=0.02,ha='left',fontweight='bold',fontsize=14)
    save(fig,f'heat_concejo_partido_zona_{mun.lower()}')
# effective number of parties per zona
enp=pz[pz.partido_n!='Voto en blanco'].groupby(['anio','municipio','zona']).apply(lambda d:1/((d.votos/d.votos.sum())**2).sum()).rename('NEP_concejo').reset_index()
out['zonas']=out['zonas'].merge(enp,on=['anio','municipio','zona'],how='left')
wz=pz[pz.partido_n!='Voto en blanco'].sort_values('pct',ascending=False).groupby(['anio','municipio','zona']).head(1)[['anio','municipio','zona','partido_n','pct']].rename(columns={'partido_n':'partido_ganador_CONCEJO','pct':'pct_partido_ganador_CONCEJO'})
out['zonas']=out['zonas'].merge(wz,on=['anio','municipio','zona'],how='left')
# candidate concentration
cand=co[co.es_preferente].copy(); cand['cand']=cand.candidato.str.title()+' ('+cand.partido_n+')'
cz=cand.groupby(['anio','municipio','cand','partido_n','zona']).votos.sum().reset_index()
cp=cand.groupby(['anio','municipio','cand','partido_n','zona','puesto']).votos.sum().reset_index()
rows=[]
for (y,mun,c_,p_),d in cz.groupby(['anio','municipio','cand','partido_n']):
    t=d.votos.sum(); s=d.votos/t; dd=cp[(cp.anio==y)&(cp.municipio==mun)&(cp.cand==c_)]
    sp=dd.votos/t
    rows.append({'anio':y,'municipio':mun,'candidato':c_,'partido':p_,'votos':t,'zona_principal':d.loc[d.votos.idxmax(),'zona'],'pct_en_zona_principal':100*s.max(),
                 'HHI_zonas':(s**2).sum(),'pct_en_top3_puestos':100*sp.nlargest(3).sum(),'puestos_con_votos':(dd.votos>0).sum()})
CC=pd.DataFrame(rows)
CC['rank']=CC.groupby(['anio','municipio']).votos.rank(ascending=False)
nz=out['zonas'].groupby(['anio','municipio']).zona.nunique()
CC['tipo_voto']=np.where(CC.pct_en_zona_principal>=35,'Territorial (enclave)',np.where(CC.pct_en_zona_principal>=20,'Semiterritorial','Disperso (de opinión)'))
out['concejo_candidatos']=CC.sort_values(['anio','municipio','votos'],ascending=[1,1,0])
print(CC[CC['rank']<=20].groupby(['anio','municipio','tipo_voto']).size().unstack().fillna(0))
print(CC[(CC.municipio=='SOLEDAD')&(CC['rank']<=12)].sort_values(['anio','rank'])[['anio','candidato','votos','zona_principal','pct_en_zona_principal','pct_en_top3_puestos','tipo_voto']].round(1).to_string())
# concentration chart: top 25 candidates per municipio, 2023 and 2019
for mun in ['SOLEDAD','BARRANQUILLA']:
    fig,axs=plt.subplots(1,3,figsize=(20,9),sharex=True)
    for ax,y in zip(axs,[2015,2019,2023]):
        d=CC[(CC.anio==y)&(CC.municipio==mun)].nlargest(25,'votos').sort_values('votos')
        col=d.tipo_voto.map({'Territorial (enclave)':CAT[1],'Semiterritorial':CAT[3],'Disperso (de opinión)':CAT[0]})
        ax.barh(d.candidato.str.slice(0,38),d.pct_en_zona_principal,color=col,height=.7)
        for i,(v,z,vt) in enumerate(zip(d.pct_en_zona_principal,d.zona_principal,d.votos)): ax.text(v+.5,i,f'Z{z} · {vt:,.0f} v',va='center',fontsize=7,color=INK2)
        ax.set_title(f'Concejo {y}: 25 más votados',loc='left'); ax.tick_params(axis='y',labelsize=7); ax.set_xlabel('% de sus votos en su zona principal'); ax.grid(axis='y',visible=False)
    from matplotlib.patches import Patch
    axs[0].legend(handles=[Patch(color=CAT[1],label='Territorial ≥35%'),Patch(color=CAT[3],label='Semiterritorial 20-35%'),Patch(color=CAT[0],label='Disperso <20%')],loc='lower right',fontsize=8)
    fig.suptitle(f'{mun.title()} — ¿voto de barrio o voto de opinión? Concentración territorial de los candidatos al Concejo',x=0.02,ha='left',fontweight='bold',fontsize=14)
    fig.tight_layout(); save(fig,f'concejo_concentracion_{mun.lower()}')
# arrastre: alcalde party vs concejo party share per puesto
ar=[]
cc_p=val.groupby(key+['partido_n']).votos.sum().reset_index(); cc_p['pct']=100*cc_p.votos/cc_p.groupby(key).votos.transform('sum')
ca=C[(C.corp=='ALCALDE')&(C.tipo=='candidato')].copy()
pa=r[r.corp=='ALCALDE'][['anio','municipio','candidato','partido']].drop_duplicates(); pa['partido_n']=pa.partido.map(pnorm)
ca=ca.merge(pa[['anio','municipio','candidato','partido_n']],on=['anio','municipio','candidato'])
for (y,mun,n,p_),d in ca.groupby(['anio','municipio','nombre','partido_n']):
    if d.votos.sum()/C[(C.corp=='ALCALDE')&(C.anio==y)&(C.municipio==mun)&(C.tipo=='candidato')].votos.sum()<0.08: continue
    m=d.merge(cc_p[cc_p.partido_n==p_],on=key,suffixes=('_alc','_con'))
    if len(m)>10: ar.append({'anio':y,'municipio':mun,'alcalde':n,'partido':p_,'pct_alcalde':100*d.votos.sum()/ca[(ca.anio==y)&(ca.municipio==mun)].votos.sum(),
       'pct_concejo_partido':100*m.votos_con.sum()/val[(val.anio==y)&(val.municipio==mun)].votos.sum(),'corr_puesto':m[['pct_validos','pct']].corr().iloc[0,1]})
AR=pd.DataFrame(ar); out['arrastre']=AR; print(AR.round(2).to_string())
pd.to_pickle(out,'out_stats3.pkl')
