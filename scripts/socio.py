import pandas as pd, numpy as np, geopandas as gpd, matplotlib.pyplot as plt
from style import *; setup()
g=gpd.read_parquet('manzanas_geom.parquet'); v=pd.read_parquet('mz_vars.parquet')
g=g.merge(v.drop(columns=['municipio','NMB_LC_CM']),on='COD_DANE_A')
def ind(x):
    o=pd.DataFrame(index=x.index)
    o['dens']=x.pob/(x.area/1e6)
    est=x[['e1','e2','e3','e4','e5','e6']].sum(axis=1).replace(0,np.nan)
    o['estr']=sum(k*x[f'e{k}'] for k in range(1,7))/est
    ed=sum(x[f'a{i}'] for i in range(1,10)).replace(0,np.nan)
    o['p60']=100*(x.a7+x.a8+x.a9)/ed; o['p2029']=100*x.a3/ed; o['p019']=100*(x.a1+x.a2)/ed
    edu=x[['ed0','ed1','ed2','ed3','ed4']].sum(axis=1).replace(0,np.nan); o['psup']=100*(x.ed3+x.ed4)/edu
    o['pinet']=100*x.inet1/(x.inet1+x.inet2).replace(0,np.nan)
    o['pmuj']=100*x.muj/(x.hom+x.muj).replace(0,np.nan)
    o['pmix']=100*x.uso_mix/(x.uso_viv+x.uso_mix).replace(0,np.nan)
    return o
g=pd.concat([g,ind(g)],axis=1)
g.loc[g.pob<10,['estr','p60','p2029','p019','psup','pinet','pmuj','pmix']]=np.nan
LAB={'dens':'Densidad (hab/km²)','estr':'Estrato promedio (energía)','p60':'% población 60+','p2029':'% población 20-29','p019':'% población 0-19','psup':'% con educación superior','pinet':'% viviendas con internet','pmuj':'% mujeres','pmix':'% unidades uso mixto (vivienda+negocio)'}
for mun in ['SOLEDAD','BARRANQUILLA']:
    G=g[g.municipio==mun]
    fig,axs=plt.subplots(3,3,figsize=(15,15 if mun=='SOLEDAD' else 17))
    for ax,k in zip(axs.flat,LAB):
        s=G[k]; vmin,vmax=np.nanpercentile(s,[3,97])
        G.assign(_v=s.clip(vmin,vmax)).plot(column='_v',ax=ax,cmap=cmap_seq,linewidth=0,missing_kwds={'color':'#eeeeec'},legend=True,
              legend_kwds={'shrink':0.6,'orientation':'horizontal','pad':0.01})
        mapax(ax); ax.set_title(LAB[k],fontsize=11)
    fig.suptitle(f'{mun.title()} — perfil sociodemográfico por manzana (CNPV 2018)',fontsize=15,fontweight='bold',x=0.02,ha='left')
    save(fig,f'socio_mapas_{mun.lower()}')
# age distribution per municipio and localidad
v['grupo']=np.where(v.municipio=='SOLEDAD','Soledad','Bquilla · '+v.NMB_LC_CM.fillna('').str.title())
ages=['0-9','10-19','20-29','30-39','40-49','50-59','60-69','70-79','80+']
A=v.groupby('municipio')[[f'a{i}' for i in range(1,10)]].sum(); A=100*A.div(A.sum(axis=1),axis=0)
fig,ax=plt.subplots(figsize=(10,4.5)); w=0.38; x=np.arange(9)
for i,(m,c) in enumerate(zip(['BARRANQUILLA','SOLEDAD'],CAT[:2])):
    ax.bar(x+(i-.5)*w,A.loc[m].values,w-0.03,color=c,label=m.title())
ax.set_xticks(x,ages); ax.set_ylabel('% de la población'); ax.set_title('Estructura de edad: Barranquilla vs Soledad (CNPV 2018)',loc='left'); ax.legend()
save(fig,'socio_edades_municipio')
B=v.groupby('grupo')[[f'a{i}' for i in range(1,10)]].sum(); B=100*B.div(B.sum(axis=1),axis=0)
fig,ax=plt.subplots(figsize=(10,4.8)); im=ax.imshow(B.values,cmap=cmap_seq,aspect='auto')
ax.set_xticks(range(9),ages); ax.set_yticks(range(len(B)),B.index); ax.grid(False)
for i in range(B.shape[0]):
    for j in range(9): ax.text(j,i,f'{B.values[i,j]:.1f}',ha='center',va='center',fontsize=8,color='white' if B.values[i,j]>15 else INK)
ax.set_title('% de población por grupo de edad, por localidad / municipio',loc='left'); save(fig,'socio_edades_localidad')
E=v.groupby('grupo')[['e1','e2','e3','e4','e5','e6']].sum(); E=100*E.div(E.sum(axis=1),axis=0)
fig,ax=plt.subplots(figsize=(10,4.8)); left=np.zeros(len(E))
ec=['#9c2626','#e34948','#f6b3b2','#b7d3f6','#5598e7','#184f95']
for k,c in zip(E.columns,ec):
    ax.barh(E.index,E[k],left=left,color=c,edgecolor=SURF,linewidth=1.5,label='Estrato '+k[1]); left+=E[k].values
ax.set_xlabel('% de viviendas'); ax.legend(ncol=6,loc='upper center',bbox_to_anchor=(0.5,-0.12)); ax.set_title('Distribución de viviendas por estrato (facturación de energía, CNPV 2018)',loc='left'); ax.grid(axis='y',visible=False)
save(fig,'socio_estratos')
# summary table municipio
def summ(x):
    s=x[[c for c in x.columns if c not in ['COD_DANE_A','municipio','NMB_LC_CM','grupo']]].sum()
    est=s[['e1','e2','e3','e4','e5','e6']].sum(); ed=sum(s[f'a{i}'] for i in range(1,10)); edu=s[['ed0','ed1','ed2','ed3','ed4']].sum()
    return pd.Series({'Población':s.pob,'Viviendas':s.viv,'Hogares':s.hog,'Área urbana km²':s.area/1e6,'Densidad hab/km²':s.pob/(s.area/1e6),'% mujeres':100*s.muj/(s.hom+s.muj),
      '% 0-19':100*(s.a1+s.a2)/ed,'% 20-39':100*(s.a3+s.a4)/ed,'% 60+':100*(s.a7+s.a8+s.a9)/ed,'% estrato 1-2':100*(s.e1+s.e2)/est,'% estrato 3':100*s.e3/est,'% estrato 4-6':100*(s.e4+s.e5+s.e6)/est,
      'Estrato promedio':sum(k*s[f'e{k}'] for k in range(1,7))/est,'% educ. superior':100*(s.ed3+s.ed4)/edu,'% internet':100*s.inet1/(s.inet1+s.inet2),'% gas natural':100*s.gas1/(s.gas1+s.gas2),'Personas por hogar':s.pob/s.hog})
T=v.groupby('grupo').apply(summ); T.loc['Barranquilla (total)']=summ(v[v.municipio=='BARRANQUILLA'])
T.round(2).to_csv('tab_socio_resumen.csv'); print(T.round(1).T.to_string())
# density vs estrato scatter manzana
fig,axs=plt.subplots(1,2,figsize=(12,4.5),sharey=True)
for ax,m,c in zip(axs,['BARRANQUILLA','SOLEDAD'],CAT[:2]):
    G=g[(g.municipio==m)&(g.pob>=10)]
    ax.scatter(G.estr+np.random.uniform(-.08,.08,len(G)),G.dens.clip(upper=G.dens.quantile(.99)),s=6,alpha=.35,color=c,linewidths=0)
    ax.set_title(m.title(),loc='left'); ax.set_xlabel('Estrato promedio de la manzana')
axs[0].set_ylabel('Densidad (hab/km²)'); fig.suptitle('Densidad poblacional vs estrato, por manzana',x=0.02,ha='left',fontweight='bold')
save(fig,'socio_densidad_estrato')
