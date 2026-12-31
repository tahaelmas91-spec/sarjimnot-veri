#!/usr/bin/env python3
"""EPDK'nın illere göre akaryakıt fiyatlarından yakit.json üretir (ŞarjımNot yakıt karşılaştırması okur).

Dağıtıcıların o il için bildirdiği güncel fiyatlardan büyük markaların ortancası alınır.
Bir il okunamazsa ya da fiyat akla yatmazsa o ilin eski fiyatı korunur.
"""
import datetime, html, json, pathlib, re, statistics, sys, time, urllib.error, urllib.request

URL = "https://lisansws.epdk.gov.tr/services/bildirimPetrolAkaryakitFiyatlari.bildirimPetrolAkaryakitFiyatlariHttpSoap11Endpoint"
ISTEK = ('<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:gen="http://genel.service.ws.epvys.g222.tubitak.gov.tr/">'
         "<soapenv:Header/><soapenv:Body><gen:genelSorgu><sorguNo>72</sorguNo><parametreler>{}</parametreler></gen:genelSorgu></soapenv:Body></soapenv:Envelope>")
CIKTI = pathlib.Path(__file__).resolve().parent / "yakit.json"
ILLER = ("Adana,Adıyaman,Afyonkarahisar,Ağrı,Amasya,Ankara,Antalya,Artvin,Aydın,Balıkesir,Bilecik,Bingöl,Bitlis,Bolu,Burdur,Bursa,Çanakkale,Çankırı,Çorum,Denizli,"
         "Diyarbakır,Edirne,Elazığ,Erzincan,Erzurum,Eskişehir,Gaziantep,Giresun,Gümüşhane,Hakkari,Hatay,Isparta,Mersin,İstanbul,İzmir,Kars,Kastamonu,Kayseri,Kırklareli,Kırşehir,"
         "Kocaeli,Konya,Kütahya,Malatya,Manisa,Kahramanmaraş,Mardin,Muğla,Muş,Nevşehir,Niğde,Ordu,Rize,Sakarya,Samsun,Siirt,Sinop,Sivas,Tekirdağ,Tokat,"
         "Trabzon,Tunceli,Şanlıurfa,Uşak,Van,Yozgat,Zonguldak,Aksaray,Bayburt,Karaman,Kırıkkale,Batman,Şırnak,Bartın,Ardahan,Iğdır,Yalova,Karabük,Kilis,Osmaniye,Düzce").split(",")
# EPDK İstanbul'un yakalarını ayrı kodla verir.
KODLAR = {str(i): il for i, il in enumerate(ILLER, 1) if il != "İstanbul"} | {"342": "İstanbul (Avrupa)", "341": "İstanbul (Anadolu)"}
YAKITLAR = {"benzin": "Kurşunsuz Benzin 95 Oktan", "motorin": "Motorin"}
BUYUKLER = {"PO", "OPET", "SHELL", "BP", "TOTALENERGİES", "TOTAL", "AYTEMİZ", "LUKOIL", "ALPET", "TP"}
SATIR = re.compile(r"<Tarih>(.*?)</Tarih>\s*<YakitTipi>(.*?)</YakitTipi>\s*<Il>.*?</Il>\s*<FirmaMarkasi>(.*?)</FirmaMarkasi>\s*<Fiyat>(.*?)</Fiyat>", re.S)


def cek(kod):
    istek = urllib.request.Request(URL, data=ISTEK.format(kod).encode(), headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": "genelSorgu", "User-Agent": "SarjimNotBot/1.0 (+https://sarjimnot.com)"})
    for deneme in range(3):
        try:
            with urllib.request.urlopen(istek, timeout=60) as yanit:
                return html.unescape(yanit.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError) as hata:
            print(f"{kod}: {hata}", file=sys.stderr)
            time.sleep(10 * (deneme + 1))
    return ""


def ozet(metin, bugun):
    """Metindeki satırlardan {'benzin': .., 'motorin': ..} çıkarır; yıllar önce bırakmış firmaların eski satırları sayılmaz."""
    satirlar = [(t[:10], y.strip(), f.strip(), float(p)) for t, y, f, p in SATIR.findall(metin)]
    sonuc = {}
    for ad, tip in YAKITLAR.items():
        uygun = [s for s in satirlar if s[1] == tip]
        if not uygun:
            continue
        son = max(s[0] for s in uygun)
        if (bugun - datetime.date.fromisoformat(son)).days > 10:
            continue
        sinir = (datetime.date.fromisoformat(son) - datetime.timedelta(days=3)).isoformat()
        guncel = [s for s in uygun if s[0] >= sinir]
        buyuk = [s[3] for s in guncel if s[2] in BUYUKLER]
        sonuc[ad] = round(statistics.median(buyuk if len(buyuk) >= 3 else [s[3] for s in guncel]), 2)
    return sonuc


def makul(yeni, eski):
    return 10 < yeni < 500 and (eski is None or 0.7 < yeni / eski < 1.4)


def main():
    bugun = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).date()
    eski = json.loads(CIKTI.read_text(encoding="utf-8"))["iller"] if CIKTI.exists() else {}
    iller, okunan = {}, 0
    for kod, il in KODLAR.items():
        onceki = eski.get(kod, {})
        yeni = {k: v for k, v in ozet(cek(kod), bugun).items() if makul(v, onceki.get(k))}
        okunan += len(yeni) == len(YAKITLAR)
        birlesik = {k: yeni.get(k, onceki.get(k)) for k in YAKITLAR}
        if None not in birlesik.values():
            iller[kod] = {"ad": il, **birlesik}
        time.sleep(1.5)
    print(f"{okunan}/{len(KODLAR)} il okundu. Ankara {iller.get('6')}, İstanbul {iller.get('342')}")
    if okunan < 60:
        print("Yeterli il okunamadı; yayınlanmadı.", file=sys.stderr)
        return 1
    satirlar = ",\n".join(f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, separators=(',', ':'))}" for k, v in iller.items())
    CIKTI.write_text(f'{{"date":"{bugun.isoformat()}","iller":{{\n{satirlar}\n}}}}\n', encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
