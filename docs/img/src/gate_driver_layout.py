import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
import os
OUT=os.path.join(os.path.dirname(__file__), '..', 'gate-driver-layout.png')
BOARD='#2e6b45'; PAD='#d9b35a'; SILK='white'
fig, ax = plt.subplots(figsize=(13, 9.6))
ax.set_aspect('equal'); ax.set_xlim(-9, 75); ax.set_ylim(50, -10); ax.axis('off')
# board with slot
ax.add_patch(Rectangle((0,0),60,40,fc=BOARD,ec='k',lw=1.5))
ax.add_patch(Rectangle((29,-0.3),2,32.3,fc='white',ec='#c0392b',lw=1.2))
ax.add_patch(Rectangle((29,32),2,8,fc=BOARD,ec='none'))
ax.add_patch(Rectangle((27,32),6,8,fc='none',ec='#f0c27b',lw=1.2,ls=':',hatch='///'))
ax.text(30,41.8,'8 mm bridge: no copper in the hatched area',color='#b07a10',ha='center',fontsize=9)
def pad(x,y,sq=False,r=0.85):
    if sq: ax.add_patch(Rectangle((x-r,y-r),2*r,2*r,fc=PAD,ec='k',lw=0.5))
    else: ax.add_patch(Circle((x,y),r,fc=PAD,ec='k',lw=0.5))
def lab(x,y,t,**k): ax.text(x,y,t,color=SILK,ha='center',va='center',fontsize=k.pop('fs',9),fontweight=k.pop('fw','bold'),**k)
def res(x,y,name,val,vert=False):
    if vert:
        ax.add_patch(Rectangle((x-1.25,y+1.93),2.5,6.3,fc='#d8c39a',ec='k',lw=0.6)); pad(x,y); pad(x,y+10.16)
        lab(x+3.2,y+5.08,name+'\n'+val,fs=8)
    else:
        ax.add_patch(Rectangle((x+1.93,y-1.25),6.3,2.5,fc='#d8c39a',ec='k',lw=0.6)); pad(x,y); pad(x+10.16,y)
        lab(x+5.08,y-2.6,name+' '+val,fs=8)
def ecap(x,y,d,name,val):
    ax.add_patch(Circle((x,y),d/2,fc='#24324a',ec='k',lw=0.6)); pad(x-1,y,sq=True,r=0.6); pad(x+1,y,r=0.6)
    ax.text(x-1,y-d/2+0.9,'+',color='white',ha='center',fontsize=9,fontweight='bold')
    lab(x,y+d/2+1.3,name+' '+val,fs=8)
# holes
for hx,hy in [(4,4),(56,4),(4,36),(56,36)]:
    ax.add_patch(Circle((hx,hy),1.6,fc='white',ec='#999',lw=0.8)); ax.add_patch(Circle((hx,hy),2.6,fc='none',ec=SILK,lw=0.6,ls='--'))
lab(4,7.4,'H1',fs=8); lab(56,7.4,'H2',fs=8); lab(4,32.6,'H3',fs=8); lab(56,32.6,'H4',fs=8)
# U1 DIP-8 straddling slot
ax.add_patch(Rectangle((27.2,5.2),5.6,9.2,fc='#222',ec='k',lw=0.6,zorder=3))
ax.add_patch(Circle((28.2,6.2),0.45,fc='#888',zorder=4))
for i in range(4):
    pad(26.19,6.6+2.54*i, sq=(i==0)); pad(33.81,6.6+2.54*(3-i))
ax.text(30,9.8,'U1',color='white',ha='center',va='center',fontsize=10,fontweight='bold',zorder=5)
ax.text(30,11.6,'HCPL\n3120',color='#ccc',ha='center',va='center',fontsize=6.5,zorder=5)
ax.text(24.6,6.6,'1',color=SILK,fontsize=7,ha='center',va='center'); ax.text(35.4,6.6,'8',color=SILK,fontsize=7,ha='center',va='center')
ax.text(24.6,14.22,'4',color=SILK,fontsize=7,ha='center',va='center'); ax.text(35.4,14.22,'5',color=SILK,fontsize=7,ha='center',va='center')
# U2 SIP straddling slot
ax.add_patch(Rectangle((20.25,19.6),19.5,5,fc='#2b2b2b',ec='k',lw=0.6,zorder=1,alpha=0.85))
for x,n,f in [(23.65,'1','+Vin'),(26.19,'2','-Vin'),(33.81,'5','-Vout'),(38.89,'7','+Vout')]:
    pad(x,23.3,sq=(n=='1')); ax.text(x,26.2,n+'\n'+f,color=SILK,fontsize=7,ha='center',va='top')
ax.text(30,20.9,'U2  MEJ1S0515SC',color='white',ha='center',fontsize=7.5,fontweight='bold',zorder=5)
# ESP32 half
for i,n in enumerate(['5V','GND','TRIG']):
    pad(4,13+2.54*i,sq=(i==0)); ax.text(6.2,13+2.54*i,n,color=SILK,fontsize=7.5,va='center')
lab(5.5,10.6,'J1 (to ESP32)',fs=8.5)
res(11,7.4,'R1','150 Ω')
res(11,14.2,'R3','10 kΩ',vert=True)
ecap(16.5,27.5,5,'C1','10 µF')
# IGBT half
ax.add_patch(Rectangle((35.75,8.6),2.5,5,fc='#e8a33d',ec='k',lw=0.6)); pad(37,8.6,r=0.7); pad(37,13.6,r=0.7)
lab(37,16.0,'C3\n100 nF',fs=8)
res(40.5,6.2,'R2','4.7 Ω')
res(40.5,12.0,'R4','10 kΩ')
ax.add_patch(Rectangle((43.0,16.45),5.2,2.7,fc='#222',ec='k',lw=0.6)); ax.add_patch(Rectangle((47.3,16.45),0.9,2.7,fc='#ddd'))
pad(40.5,17.8); pad(50.66,17.8); lab(45.0,21.0,'D1 18 V, stripe to J2',fs=8)
ax.add_patch(Rectangle((54.6,9.0),5.4,10.6,fc='#3a8f5c',ec='k',lw=0.6))
pad(57.3,11.7,sq=True,r=1.1); pad(57.3,16.78,r=1.1)
ax.text(60.8,11.7,'1 GATE',color='#333',fontsize=8.5,ha='left',va='center'); ax.text(60.8,16.78,'2 EMIT',color='#333',fontsize=8.5,ha='left',va='center')
lab(57.3,21.0,'J2',fs=9)
ecap(42,33,6.3,'C2','47 µF')
ax.add_patch(Rectangle((51-1.25,21.0+1.93),2.5,6.3,fc='#d8c39a',ec='k',lw=0.6)); pad(51,21.0); pad(51,31.16)
lab(47.6,26.1,'R5\n1.5 kΩ',fs=8)
ax.add_patch(Circle((56.5,28.6),1.6,fc='#5ad16a',ec='k',lw=0.6)); pad(55.23,28.6,sq=True,r=0.6); pad(57.77,28.6,r=0.6)
lab(56.5,25.8,'D2 light',fs=8)
# annotations outside
ax.text(14.5,-6,'ESP32 HALF',ha='center',fontsize=14,fontweight='bold'); ax.text(14.5,-3.2,'copper lines 0.5 mm',ha='center',fontsize=10,color='#555')
ax.text(45.5,-6,'IGBT HALF',ha='center',fontsize=14,fontweight='bold'); ax.text(45.5,-3.2,'copper lines 1 mm',ha='center',fontsize=10,color='#555')
ax.annotate('2 mm gap, cut by the board house.\nU1 and U2 are the only parts across it.',xy=(30,2),xytext=(30,-8.5),ha='center',fontsize=10,color='#c0392b',arrowprops=dict(arrowstyle='->',color='#c0392b'))
ax.annotate('twisted pair\nto the IGBTs',xy=(60,19.0),xytext=(62,26),fontsize=9,color='#333',arrowprops=dict(arrowstyle='->',color='#555'))
ax.annotate('',xy=(0,44),xytext=(60,44),arrowprops=dict(arrowstyle='<->',color='#333')); ax.text(30,46,'60 mm',ha='center',fontsize=10)
ax.annotate('',xy=(-3,0),xytext=(-3,40),arrowprops=dict(arrowstyle='<->',color='#333')); ax.text(-4,8,'40 mm',ha='right',va='center',fontsize=10,rotation=90)
ax.text(30,48.4,'Top view, to scale. Square pad = pin 1 (or + on a capacitor). Holes: M3, 4 mm in from each edge.',ha='center',fontsize=9.5,color='#444')
fig.savefig(OUT,dpi=170,bbox_inches='tight',facecolor='white'); print('ok')
