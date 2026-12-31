import re,time,html,urllib.request,urllib.error,collections,statistics as st
U="https://lisansws.epdk.gov.tr/services/bildirimPetrolAkaryakitFiyatlari.bildirimPetrolAkaryakitFiyatlariHttpSoap11Endpoint"
def sor(k):
    g=f'<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:gen="http://genel.service.ws.epvys.g222.tubitak.gov.tr/"><soapenv:Header/><soapenv:Body><gen:genelSorgu><sorguNo>72</sorguNo><parametreler>{k}</parametreler></gen:genelSorgu></soapenv:Body></soapenv:Envelope>'
    r=urllib.request.Request(U,data=g.encode(),headers={"Content-Type":"text/xml; charset=utf-8","SOAPAction":"genelSorgu","User-Agent":"SarjimNotBot/1.0 (+https://sarjimnot.com)"})
    try:
        with urllib.request.urlopen(r,timeout=90) as y: m=html.unescape(y.read().decode("utf-8"))
    except urllib.error.HTTPError as h: return h.code
    return [(a[:10],b,c,d,float(e)) for a,b,c,d,e in re.findall(r"<Tarih>(.*?)</Tarih>\s*<YakitTipi>(.*?)</YakitTipi>\s*<Il>(.*?)</Il>\s*<FirmaMarkasi>(.*?)</FirmaMarkasi>\s*<Fiyat>(.*?)</Fiyat>",m,re.S)]
for k in ("934","341","342","134","234","82","83","34A"):
    r=sor(k); print(k, r if isinstance(r,int) else (len(r),collections.Counter(x[2] for x in r).most_common(2))); time.sleep(3)
for k in (6,35):
    r=sor(k); time.sleep(3)
    for y in ("Kurşunsuz Benzin 95 Oktan","Motorin"):
        s=[x for x in r if x[1]==y]; print(k,y,len(s),"son gunler",collections.Counter(x[0] for x in s if x[0]>"2026-11").most_common(12))
        for g in ("2026-12-24","2026-12-28","2026-12-30"): v=[x[4] for x in s if x[0]>=g]; print("  >=",g,len(v),"medyan",st.median(v) if v else None,"min",min(v,default=0),"max",max(v,default=0))
        print("  buyuk",[(x[3],x[0],x[4]) for x in s if re.search(r"OF|SHELL|OPET|^BP|TOTAL|AYTEM|^TP|PO$|LUKOIL|ALPET|MOIL|KADOOĞLU",x[3]) and x[0]>"2026-11"][:24])
