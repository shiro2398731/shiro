import json,math,re
from collections import Counter
items=list(json.load(open('data/eval/clue/chid/idiomDict.json',encoding='utf-8')).items())
STOP=["本指","后亦","泛指","比喻","形容","谓","指","也","的","了","是","即","而","其","等","亦","之","与","为","把","被","表示"]
def toks(s):
 s=str(s)
 for w in STOP:s=s.replace(w,"")
 return list(s)+[s[i:i+2] for i in range(len(s)-1)]
docs=[Counter(toks(d)) for _,d in items];N=len(docs);df={}
for c in docs:
 for t in c:df[t]=df.get(t,0)+1
avg=sum(sum(c.values()) for c in docs)/N
qs=[toks(w) for w,_ in items[:100]]
for k1,b in ((1.2,.75),(1.5,.75),(2.0,.75)):
 t1=t10=0
 for qi,q in enumerate(qs):
  sc=[]
  for c in docs:
   dl=sum(c.values());s=0
   for t in q:
    f=c.get(t,0)
    if f:s+=math.log(1+(N-df[t]+.5)/(df[t]+.5))*f*(k1+1)/(f+k1*(1-b+b*dl/avg))
   sc.append(s)
  order=sorted(range(N),key=lambda i:sc[i],reverse=True);rank=order.index(qi)+1;t1+=rank==1;t10+=rank<=10
 print(k1,b,t1,t10)
