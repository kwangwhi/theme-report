import sys
from PIL import Image
import numpy as np
# 2025/01 연도선이 창 밖 → 2026/01선(J)과 오늘 캔들 x로 X 보정. 프레임: 12/24 프레임(2026/01선 864, 12/24 캔들 1698.1, 1일 3.5px)
CFG=[('k',(1736,981),864,465,425,0.93884,[138,219,301,383,465,547,628],1701.6),
     ('t',(1743,982),865,449,410.66,0.93787,[115,162,210,258,306,354,402,449,497],1703.3),
     ('q',(1740,981),861,610,558,0.93697,[134,229,324,419,515,610],1697.9)]
for path,(n,(W,H),xj,yn,yo,sy,grid,tx) in zip(sys.argv[1:4],CFG):
    im=Image.open(path).convert('RGB'); a=np.array(im).astype(int)
    b=((a[100:600]<40).all(axis=2)).sum(axis=0); cols=[i for i in range(60,im.width-60) if b[i]>300]
    J=sum(cols[:3])/len(cols[:3])
    br=((a[:,1500:1820].mean(axis=2))>225).sum(axis=1); rows=[i for i in range(80,700) if br[i]>200]
    miss=[g for g in grid if not any(abs(g-r)<=2 for r in rows)]
    print(path,'J=',J,'gridrows',rows[:12],'miss',miss)
    reg=a[100:700,1700:1805]; r=(reg[:,:,0]>200)&(reg[:,:,1]<80); bl=(reg[:,:,2]>200)&(reg[:,:,0]<80)
    c=np.where((r|bl).sum(axis=0)>3)[0]; lx=1700+c.max()-1
    sx=(tx-xj)/(lx-J)
    print(n,'lastcandle',lx,'sx',sx)
    w=im.transform((W,H),Image.AFFINE,(1/sx,0,J-xj/sx,0,1/sy,yn-yo/sy),resample=Image.BICUBIC,fillcolor=(192,192,192))
    w.save(f'w_{n}_new.png')
