import csv,math
from collections import Counter
for file in ('hasil_tahap2_frasa','hasil_tahap2_kalimat','hasil_tahap3_berita_publik'):
    with open(file+'.csv',encoding='utf-8') as f:
        data=list(csv.DictReader(f))
    for system in ('dateparser','chrono'):
        pairs=[(r[system+'_raw_status'],r[system+'_norm_status']) for r in data]
        b=sum(a!='OK' and z=='OK' for a,z in pairs)
        c=sum(a=='OK' and z!='OK' for a,z in pairs)
        p=min(1,2*sum(math.comb(b+c,i) for i in range(min(b,c)+1))/2**(b+c))
        print(file,system,Counter(a for a,z in pairs),Counter(z for a,z in pairs),b,c,p)
