from common import *; setup()
import matplotlib.pyplot as plt
B,C,P,Z=load(); o=pd.read_pickle('out_stats4.pkl'); z=o['zonas'].copy()
z['pob18']=z.poblacion*(1-z.pct_0_9/100-z.pct_10_19/100*0.8); z['inscritos_x_residente_18mas']=z.potencial/z.pob18
o['zonas']=z
# ranking Soledad zonas per year
fig,axs=plt.subplots(1,3,figsize=(18,6))
for ax,y in zip(axs,[2015,2019,2023]):
    d=z[(z.municipio=='SOLEDAD')&(z.anio==y)&(z.zona<90)].sort_values('votos_ALCALDE')
    ax.barh([f'Zona {k}' for k in d.zona],d.votos_ALCALDE/1000,color=CAT[0],height=.65)
    for i,(v,p,w) in enumerate(zip(d.votos_ALCALDE,d.particip_ALCALDE,d.ganador_ALCALDE)): ax.text(v/1000+.2,i,f'{v/1000:.1f}k · {p:.0f}% part. · {w}',va='center',fontsize=8,color=INK2)
    ax.set_xlim(0,d.votos_ALCALDE.max()/1000*1.75); ax.set_title(f'{y}',loc='left'); ax.set_xlabel('Miles de votos a la alcaldía'); ax.grid(axis='y',visible=False)
fig.suptitle('Soledad — ¿qué zona pone más votos? (barra = votos; texto = participación y ganador de alcaldía)',x=0.02,ha='left',fontweight='bold',fontsize=14)
fig.tight_layout(); save(fig,'ranking_zonas_soledad')
# inscritos x residente zona map
fig,axs=plt.subplots(1,2,figsize=(16,8))
for ax,mun in zip(axs,['SOLEDAD','BARRANQUILLA']):
    p=Z[(Z.municipio==mun)&(Z.anio==2023)].merge(z[(z.anio==2023)][['municipio','zona','inscritos_x_residente_18mas']],on=['municipio','zona'])
    p.plot(column=p.inscritos_x_residente_18mas.clip(0.3,2.5),cmap=cmap_div,norm=__import__('matplotlib.colors',fromlist=['TwoSlopeNorm']).TwoSlopeNorm(1,0.3,2.5),ax=ax,edgecolor='white',linewidth=.8,legend=True,
           legend_kwds={'shrink':.55,'orientation':'horizontal','pad':0.01,'label':'Inscritos 2023 ÷ población 18+ residente (CNPV 2018)'})
    for _,r in p.iterrows():
        pt=r.geometry.representative_point(); ax.text(pt.x,pt.y,f'{r.zona}\n{r.inscritos_x_residente_18mas:.1f}',fontsize=7 if mun=='BARRANQUILLA' else 9,ha='center',va='center')
    mapax(ax); ax.set_title(mun.title(),loc='left')
fig.suptitle('¿Dónde se vota vs dónde se vive? Inscritos por adulto residente en cada zona (rojo >1: zona que "importa" votantes; azul <1: zona que "exporta")',x=0.02,ha='left',fontweight='bold',fontsize=12)
save(fig,'mapa_inscritos_residente')
pd.to_pickle(o,'out_final.pkl')
print(z[(z.municipio=='BARRANQUILLA')&(z.anio==2023)][['zona','inscritos_x_residente_18mas']].describe())
