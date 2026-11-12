from common import *; setup()
import matplotlib.pyplot as plt
from unidecode import unidecode
B,C,P,Z=load(); key=['anio','municipio','zona','puesto']
out=pd.read_pickle('out_stats3.pkl'); A=pd.read_parquet('asignacion_manzana_puesto.parquet'); A['puesto']=A.puesto.astype(str).str.zfill(2)
mzv=pd.read_parquet('mz_vars.parquet')
# ---- 1. family clans in concejo
CC=out['concejo_candidatos'].copy()
CC['nombre']=CC.candidato.str.replace(r'\s*\(.*\)$','',regex=True).map(lambda s: unidecode(s).upper())
CC['apellidos']=CC.nombre.str.split().str[-2:].str.join(' ')
CC['apellidos']=CC.apellidos.str.replace('FAILLACE','FALLACE')
fam=CC[CC.votos>=800].groupby(['municipio','apellidos']).agg(anios=('anio',lambda x:sorted(set(x))),n_anios=('anio','nunique'),candidatos=('nombre',lambda x:' / '.join(sorted(set(x)))),
    votos_total=('votos','sum'),zonas=('zona_principal',lambda x:list(x)),partidos=('partido',lambda x:' / '.join(sorted(set(x)))))
fam=fam[(fam.n_anios>=2)].reset_index().sort_values(['municipio','votos_total'],ascending=[True,False])
out['concejo_clanes']=fam; print(fam[fam.municipio=='SOLEDAD'].head(20).to_string())
# ---- 2. continuity: manzana-level share per key candidate
keyc={'SOLEDAD':[(2015,'ALCALDE','Joao Herrera'),(2015,'ALCALDE','Ucrós'),(2019,'ALCALDE','Ucrós'),(2019,'ALCALDE','Torres'),(2019,'ALCALDE','Barraza'),(2023,'ALCALDE','Alcira Sandoval'),(2023,'ALCALDE','Joao Herrera'),(2023,'ALCALDE','Elvira Gutiérrez'),
      (2015,'GOBERNADOR','Varela'),(2015,'GOBERNADOR','Verano'),(2019,'GOBERNADOR','Noguera'),(2019,'GOBERNADOR','Nicolás Petro'),(2023,'GOBERNADOR','Verano'),(2023,'GOBERNADOR','Varela')],
 'BARRANQUILLA':[(2015,'ALCALDE','Char'),(2015,'ALCALDE','Sánchez Anillo'),(2019,'ALCALDE','Pumarejo'),(2019,'ALCALDE','Bohórquez'),(2023,'ALCALDE','Char'),(2023,'ALCALDE','Bohórquez'),
      (2015,'GOBERNADOR','Verano'),(2015,'GOBERNADOR','Varela'),(2019,'GOBERNADOR','Noguera'),(2019,'GOBERNADOR','Nicolás Petro'),(2023,'GOBERNADOR','Verano'),(2023,'GOBERNADOR','Varela')]}
for mun,L in keyc.items():
    M=mzv[mzv.municipio==mun][['COD_DANE_A','pob']]
    for y,corp,n in L:
        s=C[(C.anio==y)&(C.municipio==mun)&(C.corp==corp)&(C.nombre==n)][key+['pct_validos']]
        a=A[(A.anio==y)&(A.municipio==mun)].merge(s,on=key)
        M=M.merge(a[['COD_DANE_A','pct_validos']].rename(columns={'pct_validos':f'{n} {"Alc" if corp=="ALCALDE" else "Gob"} {y}'}),on='COD_DANE_A',how='left')
    M=M[M.pob>0].dropna()
    cols=M.columns[2:]; w=M.pob.values
    X=M[cols].values; mu=np.average(X,axis=0,weights=w); Xc=X-mu; cov=(Xc*w[:,None]).T@Xc/w.sum(); sd=np.sqrt(np.diag(cov)); R=cov/np.outer(sd,sd)
    R=pd.DataFrame(R,index=cols,columns=cols); out[f'continuidad_{mun.lower()}']=R
    fig,ax=plt.subplots(figsize=(12,10)); ax.imshow(R.values,cmap=cmap_div,vmin=-1,vmax=1); ax.grid(False)
    ax.set_xticks(range(len(cols)),cols,rotation=55,ha='right',fontsize=9); ax.set_yticks(range(len(cols)),cols,fontsize=9)
    for i in range(len(cols)):
        for j in range(len(cols)): ax.text(j,i,f'{R.values[i,j]:.2f}',ha='center',va='center',fontsize=7.5,color='white' if abs(R.values[i,j])>.6 else INK)
    ax.set_title(f'{mun.title()} — continuidad territorial del voto entre elecciones\n(correlación, ponderada por población, del % de cada candidato en las {len(M):,} manzanas; rojo = mismos territorios, azul = territorios opuestos)',loc='left',fontsize=11)
    save(fig,f'continuidad_{mun.lower()}')
print(out['continuidad_soledad'].round(2).to_string())
# ---- 3. cluster behavior
rows=[]
for (y,mun),b in B[B.cluster.notna()].groupby(['anio','municipio']):
    for cl,bb in b.groupby('cluster'):
        r={'anio':y,'municipio':mun,'cluster':CLN[mun][int(cl)],'puestos':len(bb),'potencial':bb.potencial.sum(),'particip_alcaldia':100*bb.votos_ALCALDE.sum()/bb.potencial.sum(),'ISE':np.average(bb.ISE,weights=bb.potencial)}
        for corp in ['ALCALDE','GOBERNADOR']:
            c=C[(C.anio==y)&(C.municipio==mun)&(C.corp==corp)].merge(bb[key],on=key)
            v=c[c.tipo.isin(['candidato','blanco'])].groupby('nombre').votos.sum(); tot=v.sum()
            top=C[(C.anio==y)&(C.municipio==mun)&(C.corp==corp)&(C.tipo=='candidato')].groupby('nombre').votos.sum().nlargest(3).index
            for n in list(top)+['Voto en blanco']: r[f'{corp[:3]}·{n}']=100*v.get(n,0)/tot
            r[f'{corp[:3]}·% no marcados']=100*c[c.tipo=='no_marcado'].votos.sum()/c.votos.sum()
        rows.append(r)
CLb=pd.DataFrame(rows); out['clusters_comportamiento']=CLb
pd.set_option('display.width',260); print(CLb[CLb.municipio=='SOLEDAD'].round(1).T.to_string())
for mun in ['SOLEDAD','BARRANQUILLA']:
    d=CLb[CLb.municipio==mun]
    fig,axs=plt.subplots(2,3,figsize=(18,9),sharey='row')
    for i,corp in enumerate(['ALC','GOB']):
        for j,y in enumerate([2015,2019,2023]):
            ax=axs[i,j]; dd=d[d.anio==y].set_index('cluster'); cs=[c for c in dd.columns if c.startswith(corp+'·') and 'no marcados' not in c and dd[c].notna().any()]; cs=sorted(cs,key=lambda c:('blanco' in c, -dd[c].mean()))
            x=np.arange(len(dd)); w=0.8/len(cs)
            for k,cname in enumerate(cs):
                n=cname.split('·')[1]; col=COL.get(n,'#c3c2b7')
                if n!='Voto en blanco' and sum(COL.get(c.split('·')[1])==col for c in cs)>1 and k>0: col=CAT[3]
                ax.bar(x+(k-(len(cs)-1)/2)*w,dd[cname],w*0.92,color=col,label=n)
            ax.set_xticks(x,[s.split(' (')[0] for s in dd.index],fontsize=8); ax.set_title(f'{"Alcaldía" if corp=="ALC" else "Gobernación"} {y}',loc='left'); ax.legend(fontsize=7.5,ncol=2)
            if j==0: ax.set_ylabel('% votos válidos')
    fig.suptitle(f'{mun.title()} — ¿cómo vota cada tipo de territorio? (clusters sociodemográficos)',x=0.02,ha='left',fontweight='bold',fontsize=14)
    fig.tight_layout(); save(fig,f'clusters_voto_{mun.lower()}')
# ---- 4. hidden: turnout vs ISE, electors per resident, no marcados, mesa anomalies
b=B[~B.especial.fillna(False)&B.poblacion.notna()].copy()
b['pob_18mas']=b.poblacion*(1-b.pct_0_9/100-b.pct_10_19/100*0.8)
b['electores_x_residente']=b.potencial/b.pob_18mas
h=b.groupby(['anio','municipio']).apply(lambda d: pd.Series({'corr_particip_ISE':d[['particip_ALCALDE','ISE']].corr().iloc[0,1],'corr_particip_60mas':d[['particip_ALCALDE','pct_60_mas']].corr().iloc[0,1],
   'corr_particip_mujeres':d[['particip_ALCALDE','pct_mujeres']].corr().iloc[0,1]})).reset_index()
out['correlaciones_participacion']=h; print(h.round(2))
fig,axs=plt.subplots(1,2,figsize=(14,5),sharey=True)
for ax,mun in zip(axs,['SOLEDAD','BARRANQUILLA']):
    for k,y in enumerate([2015,2019,2023]):
        d=b[(b.municipio==mun)&(b.anio==y)]
        ax.scatter(d.ISE,d.particip_ALCALDE,s=d.potencial/250,color=CAT[k],alpha=.5,edgecolor=SURF,label=str(y))
        z=np.polyfit(d.ISE,d.particip_ALCALDE,1,w=np.sqrt(d.potencial)); xx=np.linspace(d.ISE.min(),d.ISE.max(),10); ax.plot(xx,np.polyval(z,xx),color=CAT[k],lw=2)
    ax.set_title(mun.title(),loc='left'); ax.set_xlabel('Índice socioeconómico (z)'); ax.legend()
axs[0].set_ylabel('% participación alcaldía'); fig.suptitle('¿Quién vota más? Participación vs nivel socioeconómico del área del puesto',x=0.02,ha='left',fontweight='bold'); save(fig,'participacion_vs_ise')
# electors per resident map 2023
fig,axs=plt.subplots(1,2,figsize=(16,8))
for ax,mun in zip(axs,['SOLEDAD','BARRANQUILLA']):
    p=P[(P.municipio==mun)&(P.anio==2023)].merge(b[b.anio==2023][key+['electores_x_residente']],on=key)
    p.plot(column=p.electores_x_residente.clip(0.3,1.7),cmap=cmap_div,vmin=0.3,vmax=1.7,ax=ax,linewidth=.2,edgecolor='white',legend=True,legend_kwds={'shrink':.55,'orientation':'horizontal','pad':0.01,'label':'Inscritos 2023 / población 18+ residente (CNPV 2018)'})
    mapax(ax); ax.set_title(mun.title(),loc='left')
fig.suptitle('Inscritos por residente adulto en el área de cada puesto (>1 = el puesto atrae votantes de otras zonas)',x=0.02,ha='left',fontweight='bold'); save(fig,'mapa_inscritos_residente')
out['electores_x_residente']=b[['anio','municipio','zona','puesto','nom_puesto','potencial','pob_18mas','electores_x_residente','ISE']]
# no marcados gob vs ISE
nm=C[(C.corp=='GOBERNADOR')].groupby(key).apply(lambda d:100*d[d.tipo=='no_marcado'].votos.sum()/d.votos.sum()).rename('pct_nm').reset_index().merge(b[key+['ISE','pct_60_mas','potencial']],on=key)
out['nm_corr']=nm.groupby(['anio','municipio']).apply(lambda d:pd.Series({'pct_no_marcados_medio':np.average(d.pct_nm,weights=d.potencial),'corr_con_ISE':d[['pct_nm','ISE']].corr().iloc[0,1],'corr_con_60mas':d[['pct_nm','pct_60_mas']].corr().iloc[0,1]})).reset_index()
print(out['nm_corr'].round(2))
# mesa anomalies
r=pd.read_parquet('resultados_mesa.parquet'); r['puesto']=r.puesto.astype(str).str.zfill(2)
ra=r[r.corp=='ALCALDE']; tm=ra.groupby(key+['mesa']).votos.sum().rename('tot')
cv=ra[~ra.cod_cand.isin([996,997,998])].copy(); cv['nombre']=cv.candidato.map(short)
cv=cv.merge(tm.reset_index(),on=key+['mesa']); cv['pct']=100*cv.votos/cv.tot
cv['pct_puesto']=cv.groupby(key+['nombre']).votos.transform('sum')/cv.groupby(key+['nombre']).tot.transform('sum')*100
cv['sd']=cv.groupby(key+['nombre']).pct.transform('std'); cv['z']=(cv.pct-cv.pct_puesto)/cv.sd
an=cv[(cv.z>3)&(cv.tot>=50)&(cv.pct>=60)]
out['mesas_atipicas']=an[['anio','municipio','zona','puesto','nom_puesto','mesa','nombre','votos','tot','pct','pct_puesto','z']].sort_values('z',ascending=False)
print(an.groupby(['anio','municipio','nombre']).size().sort_values(ascending=False).head(15))
# concejo > alcalde
cm=r[r.corp.isin(['ALCALDE','CONCEJO'])].groupby(key+['mesa','corp']).votos.sum().unstack()
cm['dif']=cm.CONCEJO-cm.ALCALDE; out['mesas_concejo_mayor_alcaldia']=cm[cm.dif>=10].reset_index()
print('mesas concejo>alcaldía+10:',(cm.dif>=10).groupby(level=[0,1]).sum())
pd.to_pickle(out,'out_stats4.pkl'); b.to_parquet('b_hidden.parquet')
