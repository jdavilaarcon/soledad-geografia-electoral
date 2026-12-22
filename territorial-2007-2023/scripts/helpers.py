import numpy as np, pandas as pd
def r1(x,d=1):
    return None if x is None or (isinstance(x,float) and not np.isfinite(x)) else round(float(x),d)
# ---------------- censo por conjunto de manzanas
EDL=[0,10,20,30,40,50,60,70,80]; EDH=[10,20,30,40,50,60,70,80,95]
def med_groups(v,lo,hi):
    v=np.asarray(v,float); s=v.sum()
    if s<=0: return None
    c=np.cumsum(v)/s; i=int(np.searchsorted(c,.5)); p=c[i-1] if i else 0
    return lo[i]+(hi[i]-lo[i])*(.5-p)/max(c[i]-p,1e-9)
ED_LAB=['Ninguno','Primaria','Secundaria/media','Superior','Posgrado']
def censo(m):
    pob=m.TP27_PERSO.sum()
    if pob<=0: return None
    ag=[m[f'TP34_{k}_EDA'].sum() for k in range(1,10)]
    est=[m[f'TP19_EE_E{k}'].sum() for k in range(1,7)]; et=sum(est)
    edu=[m.TP51_13_ED.sum(),m.TP51PRIMAR.sum(),m.TP51SECUND.sum(),m.TP51SUPERI.sum(),m.TP51POSTGR.sum()]; edt=sum(edu)
    viv=m.TVIVIENDA.sum(); ocu=m.TP15_1_OCU.sum()+m.TP15_2_OCU.sum()+m.TP15_3_OCU.sum()+m.TP15_4_OCU.sum()
    serv=m.TP19_EE_1.sum()+m.TP19_EE_2.sum()
    def pct(a,b): return r1(100*a/b) if b else None
    cum=np.cumsum(edu)/edt if edt else None
    w=m.TP27_PERSO
    ip=np.average(m.ipm,weights=w) if w.sum() else None
    c=dict(pob=int(pob),viviendas=int(viv),hogares=int(m.TP16_HOG.sum()),pers_hogar=r1(pob/max(m.TP16_HOG.sum(),1),2),
        area_km2=r1(m.geometry.area.sum()/1e6,3),pct_mujeres=pct(m.TP32_2_SEX.sum(),m.TP32_1_SEX.sum()+m.TP32_2_SEX.sum()),
        edad_mediana=r1(med_groups(ag,EDL,EDH)),estrato_prom=r1(sum((k+1)*e for k,e in enumerate(est))/et,2) if et else None,
        estrato_mediano=int(np.searchsorted(np.cumsum(est)/et,.5)+1) if et else None,
        pct_ed_superior=pct(edu[3]+edu[4],edt),pct_sin_prim=pct(edu[0]+edu[1],edt),educ_mediana=ED_LAB[int(np.searchsorted(cum,.5))] if edt else None,
        pct_internet=pct(m.TP19_INTE1.sum(),m.TP19_INTE1.sum()+m.TP19_INTE2.sum()),pct_gas=pct(m.TP19_GAS_1.sum(),m.TP19_GAS_1.sum()+m.TP19_GAS_2.sum()),
        pct_alcant=pct(m.TP19_ALC_1.sum(),m.TP19_ALC_1.sum()+m.TP19_ALC_2.sum()),pct_acued=pct(m.TP19_ACU_1.sum(),m.TP19_ACU_1.sum()+m.TP19_ACU_2.sum()),
        pct_apto=pct(m.TP14_2_TIP.sum(),viv),pct_casa=pct(m.TP14_1_TIP.sum(),viv),pct_cuarto=pct(m.TP14_3_TIP.sum(),viv),pct_desocupadas=pct(m.TP15_3_OCU.sum(),ocu),
        pct_mixto=pct(m.TP9_2_USO.sum(),m.TP9_1_USO.sum()+m.TP9_2_USO.sum()+m.TP9_3_USO.sum()),
        ipm=r1(ip),pct_vuln_alta=pct(w[m.LABEL=='Vulnerabilidad media-alta'].sum(),w.sum()),pct_vuln_baja=pct(w[m.LABEL=='Vulnerabilidad baja'].sum(),w.sum()),
        n_mz=int(len(m)))
    c['dens_km2']=r1(pob/c['area_km2'],0) if c['area_km2'] else None
    for k,(lo,hi) in enumerate([(0,9),(10,19),(20,29),(30,39),(40,49),(50,59)]): c[f'pct_e{lo}_{hi}']=pct(ag[k],pob)
    c['pct_60m']=pct(sum(ag[6:]),pob)
    for k in range(6): c[f'pct_estrato{k+1}']=pct(est[k],et)
    return c
EDUL=['Ninguno o preescolar','Primaria','Secundaria','Media (bachiller)','Técnica o tecnológica','Universitaria','Posgrado']
AGL=[15,20,25,30,35,40,45,50,55,60,65,70,75,80,85,90,95,100]
def wmed(x,w):
    o=np.argsort(x); x=np.asarray(x)[o]; w=np.asarray(w)[o]; c=np.cumsum(w)/w.sum(); return x[int(np.searchsorted(c,.5))]
def mediano(a):
    if a.w.sum()<30: return None
    w=a.w
    # edad: grupos quinquenales, grupo 4 (15-19) => 18-19 con peso 0,4
    g=a.groupby('e').w.sum().reindex(range(4,22),fill_value=0).values
    lo=[18]+[20+5*k for k in range(17)]; hi=[20]+[25+5*k for k in range(17)]
    P=lambda col: r1(100*(w*a[col]).sum()/w.sum())
    ok=a.niv.notna(); es=a.estr.notna()
    return dict(n=int(round(w.sum())),pct_mujer=P('mujer'),edad_med=r1(med_groups(g,lo,hi),0),
        educ_med=EDUL[int(wmed(a.niv[ok],w[ok]))] if ok.any() else None,pct_superior=P('sup'),pct_univ=P('uni'),
        pct_ocupado=P('ocu'),pct_busca=P('bus'),pct_hogar=P('hog'),pct_estudia=P('est'),pct_pension=P('pen'),
        pct_ext=P('ext'),pct_otm=P('otm'),pct_local=P('loc'),pct_l5=P('l5'),pct_afro=P('afro'),pct_inet=P('inet'),
        estrato_med=int(wmed(a.estr[es],w[es])) if es.any() else None,pct_e1=r1(100*w[a.estr==1].sum()/w[es].sum()) if es.any() else None)

