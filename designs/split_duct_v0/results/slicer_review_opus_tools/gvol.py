import sys, re, math, json
area = math.pi*(1.75/2)**2
def run(g):
    typ='none'; rel=True; pos=0.0; vol={}; volxy={}; nder=0; hdr={}; inconf=False
    for line in open(g, errors='ignore'):
        if line.startswith(';TYPE:'): typ=line[6:].strip(); continue
        if line.startswith('; CONFIG_BLOCK_START'): inconf=True; continue
        if inconf and line.startswith('; ') and ' = ' in line:
            k,v=line[2:].split(' = ',1); hdr[k.strip()]=v.strip()
        if line.startswith(('; filament used','; total filament')): hdr[line.split('=')[0].strip('; ').strip()]=line.split('=')[-1].strip()
        if line.startswith('M82'): rel=False
        elif line.startswith('M83'): rel=True
        elif line.startswith('G92') and 'E' in line:
            m=re.search(r'E(-?[\d.]+)',line); pos=float(m.group(1)) if m else 0.
        elif line.startswith(('G1','G0','G2','G3')) and ' E' in line:
            m=re.search(r' E(-?[\d.]+)',line)
            if m:
                e=float(m.group(1)); de=e if rel else e-pos
                if not rel: pos=e
                if de>0:
                    vol[typ]=vol.get(typ,0)+de*area
                    if re.search(r' [XY]-?[\d.]',line) or line.startswith(('G2','G3')): volxy[typ]=volxy.get(typ,0)+de*area
                    else: nder+=1
    return vol, volxy, nder, hdr
if __name__=='__main__':
    keys=sys.argv[2].split(',') if len(sys.argv)>2 else []
    vol,volxy,n,h=run(sys.argv[1])
    sup=sum(v for k,v in volxy.items() if 'upport' in k); tot=sum(volxy.values())
    print(json.dumps(dict(tot_all=round(sum(vol.values())), tot_xy=round(tot), sup_xy=round(sup), sup_all=round(sum(v for k,v in vol.items() if 'upport' in k)), n_deretract=n, byxy={k:round(v) for k,v in volxy.items()}, hdr={k:h.get(k) for k in keys}, fil={k:v for k,v in h.items() if 'filament used' in k or 'total filament' in k})))
