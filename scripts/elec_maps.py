from common import *; setup()
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
B,C,P,Z=load()
key=['anio','municipio','zona','puesto']
def winners(corp):
    c=C[(C.corp==corp)&(C.tipo=='candidato')].copy()
    w=c.sort_values('votos',ascending=False).groupby(key).head(1)[key+['nombre','pct_validos']]
    return w
for mun in ['SOLEDAD','BARRANQUILLA']:
    # turnout
    fig,axs=plt.subplots(1,3,figsize=(18,7))
    for ax,y in zip(axs,[2015,2019,2023]):
        p=P[(P.municipio==mun)&(P.anio==y)].merge(B[key+['particip_ALCALDE']],on=key)
        p.plot(column=p.particip_ALCALDE.clip(40,85),ax=ax,cmap=cmap_seq,vmin=40,vmax=85,linewidth=0.2,edgecolor='white',legend=True,legend_kwds={'shrink':.55,'orientation':'horizontal','pad':0.01,'label':'% participación (alcaldía)'})
        Z[(Z.municipio==mun)&(Z.anio==y)].boundary.plot(ax=ax,color=INK,linewidth=0.8)
        zc=Z[(Z.municipio==mun)&(Z.anio==y)]
        for _,r in zc.iterrows():
            pt=r.geometry.representative_point(); ax.text(pt.x,pt.y,str(r.zona),fontsize=7 if mun=='BARRANQUILLA' else 9,ha='center',color=INK,fontweight='bold')
        mapax(ax); ax.set_title(f'{y}',fontsize=13)
    fig.suptitle(f'{mun.title()} — participación por área de influencia de puesto (números = zona)',x=0.02,ha='left',fontsize=15,fontweight='bold')
    save(fig,f'mapa_participacion_{mun.lower()}')
    for corp in ['ALCALDE','GOBERNADOR']:
        W=winners(corp)
        fig,axs=plt.subplots(2,3,figsize=(18,13))
        for j,y in enumerate([2015,2019,2023]):
            p=P[(P.municipio==mun)&(P.anio==y)].merge(W,on=key)
            ax=axs[0,j]
            p['col']=p.nombre.map(COL).fillna('#c3c2b7')
            p.plot(color=p.col,ax=ax,linewidth=0.2,edgecolor='white')
            Z[(Z.municipio==mun)&(Z.anio==y)].boundary.plot(ax=ax,color=INK,linewidth=0.8)
            names=p.groupby('nombre').size().sort_values(ascending=False)
            ax.legend(handles=[Patch(color=COL.get(n,'#c3c2b7'),label=f'{n} ({k} puestos)') for n,k in names.items()],loc='upper center',bbox_to_anchor=(0.5,0.02),ncol=2,fontsize=9)
            mapax(ax); ax.set_title(f'{y} — ganador por puesto',fontsize=12)
            # winner (municipal) share
            tot=C[(C.corp==corp)&(C.anio==y)&(C.municipio==mun)&(C.tipo=='candidato')].groupby('nombre').votos.sum()
            wn=tot.idxmax()
            s=C[(C.corp==corp)&(C.anio==y)&(C.municipio==mun)&(C.nombre==wn)][key+['pct_validos']]
            q=P[(P.municipio==mun)&(P.anio==y)].merge(s,on=key)
            ax=axs[1,j]
            q.plot(column='pct_validos',ax=ax,cmap=cmap_div,vmin=10,vmax=90,linewidth=0.2,edgecolor='white',legend=True,legend_kwds={'shrink':.55,'orientation':'horizontal','pad':0.01,'label':f'% votos válidos de {wn}'})
            Z[(Z.municipio==mun)&(Z.anio==y)].boundary.plot(ax=ax,color=INK,linewidth=0.8)
            mapax(ax); ax.set_title(f'{y} — % de {wn} (ganador municipal)',fontsize=12)
        fig.suptitle(f'{mun.title()} — {"Alcaldía" if corp=="ALCALDE" else "Gobernación"}: ¿dónde se gana?',x=0.02,ha='left',fontsize=15,fontweight='bold')
        save(fig,f'mapa_{corp.lower()}_{mun.lower()}')
    # clusters map 2023
    p=P[(P.municipio==mun)&(P.anio==2023)].merge(B[key+['cluster']],on=key)
    fig,ax=plt.subplots(figsize=(9,9))
    cc={1:CAT[1],2:CAT[3],3:CAT[2],4:CAT[0]} if mun=='BARRANQUILLA' else {1:CAT[1],2:CAT[3],3:CAT[0]}
    p.plot(color=p.cluster.map(cc),ax=ax,linewidth=0.2,edgecolor='white')
    Z[(Z.municipio==mun)&(Z.anio==2023)].boundary.plot(ax=ax,color=INK,linewidth=0.8)
    for _,r in Z[(Z.municipio==mun)&(Z.anio==2023)].iterrows():
        pt=r.geometry.representative_point(); ax.text(pt.x,pt.y,str(r.zona),fontsize=8,ha='center',fontweight='bold')
    ax.legend(handles=[Patch(color=cc[k],label=CLN[mun][k]) for k in cc],loc='upper center',bbox_to_anchor=(0.5,0.02),ncol=2,fontsize=9); mapax(ax)
    ax.set_title(f'{mun.title()} — clusters sociodemográficos de las áreas de puesto (2023)',loc='left')
    save(fig,f'mapa_clusters_{mun.lower()}')
# reconstructed zonas map Soledad 2023 with puestos points
fig,ax=plt.subplots(figsize=(9,9))
z=Z[(Z.municipio=='SOLEDAD')&(Z.anio==2023)]
z.plot(ax=ax,color=[CAT[i%8] for i in range(len(z))],alpha=.35,edgecolor=INK,linewidth=1)
b=B[(B.municipio=='SOLEDAD')&(B.anio==2023)&B.x.notna()]
ax.scatter(b.x,b.y,s=b.potencial/60,color=INK,alpha=.7,linewidths=0)
for _,r in z.iterrows():
    pt=r.geometry.representative_point(); ax.text(pt.x,pt.y,f'Zona {r.zona}',fontsize=10,ha='center',fontweight='bold')
mapax(ax); ax.set_title('Soledad — zonas electorales reconstruidas (2023) y puestos (tamaño = potencial)',loc='left'); save(fig,'mapa_zonas_soledad')
