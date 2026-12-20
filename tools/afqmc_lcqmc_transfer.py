import sys,pathlib,numpy as np
sys.path.insert(0,'.')
from tools.afqmc_train import read
from tools.lcqmc_train import features
from src.L5_cognition.task_modules import load
m=load('lcqmc_internal_v1');print('ok',m.get('ok'),m.get('path'))
z=np.load(pathlib.Path(m['path'])/'lcqmc_hash_logreg_v1.npz');W,b=z['W'],float(z['b'])
dev=read('dev',1100); val,frozen=dev[100:1100],dev[:100]
for name,rows in (('val101-1100',val),('frozen100',frozen)):
 ok=0
 for a,bb,y in rows:
  ids=features(a,bb);s=float(W[ids].sum()+b);ok+=int((1 if s>0 else 0)==y)
 print(name,ok,len(rows),f'{ok/len(rows):.1%}')
