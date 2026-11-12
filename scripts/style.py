import matplotlib as mpl, matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
CAT=['#2a78d6','#eb6834','#1baf7a','#eda100','#e87ba4','#008300','#6250d6','#e34948']
GRAY='#9a9893'; INK='#0b0b0b'; INK2='#52514e'; SURF='#fcfcfb'; GRID='#e4e3df'
SEQ=['#cde2fb','#b7d3f6','#9ec5f4','#86b6ef','#6da7ec','#5598e7','#3987e5','#2a78d6','#256abf','#1c5cab','#184f95','#104281','#0d366b']
SEQO=['#fde3d6','#fbc8b0','#f6a27f','#ef7f52','#eb6834','#c9521f','#9e3e15']
cmap_seq=LinearSegmentedColormap.from_list('seq',SEQ)
cmap_div=LinearSegmentedColormap.from_list('div',['#184f95','#5598e7','#b7d3f6','#f0efec','#f6b3b2','#e34948','#9c2626'])
def setup():
    mpl.rcParams.update({'figure.facecolor':SURF,'axes.facecolor':SURF,'savefig.facecolor':SURF,'font.family':'DejaVu Sans','font.size':10,
     'axes.edgecolor':GRID,'axes.labelcolor':INK2,'xtick.color':INK2,'ytick.color':INK2,'axes.titlecolor':INK,'axes.titlesize':12,'axes.titleweight':'bold',
     'axes.grid':True,'grid.color':GRID,'grid.linewidth':0.6,'axes.spines.top':False,'axes.spines.right':False,'axes.axisbelow':True,'legend.frameon':False,'figure.dpi':110})
def save(fig,name):
    fig.savefig('figs/'+name+'.png',dpi=130,bbox_inches='tight'); plt.close(fig)
def mapax(ax):
    ax.set_axis_off(); ax.set_aspect('equal')
