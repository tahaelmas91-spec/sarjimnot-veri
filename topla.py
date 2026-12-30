#!/usr/bin/env python3
"""EPDK Şarj İstasyonları Listesi'nden istasyonlar.json üretir (ŞarjımNot haritası okur).

EPDK servisi GET isteğiyle birlikte JSON gövde bekler ve kısa aralıkla ikinci isteğe izin vermez;
bu yüzden her çalışmada tek istek atılır. Yanıt eksik görünürse eski dosya korunur.
Kişi adı içerebilen işletmeci alanı bilerek okunmaz.
"""
import collections, datetime, json, pathlib, re, sys, urllib.error, urllib.request

URL = "https://apigateway.epdk.gov.tr/sarjIstasyonlari"
KOK = pathlib.Path(__file__).resolve().parent
CIKTI, FIRMALAR = KOK / "istasyonlar.json", KOK / "firmalar.json"
EN_AZ, EN_AZ_ORAN = 10_000, 0.9


def cek():
    istek = urllib.request.Request(URL, data=b"{}", method="GET", headers={"Content-Type": "application/json", "User-Agent": "SarjimNotBot/1.0 (+https://sarjimnot.com)"})
    with urllib.request.urlopen(istek, timeout=180) as yanit:
        return json.load(yanit)


def sayi(deger):
    try:
        return float(str(deger).replace(",", ".").strip())
    except ValueError:
        return None


def duz(metin):
    return " ".join(str(metin or "").split())


def anahtar(metin):
    metin = duz(metin).translate(str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosuCGIOSUaiu")).lower()
    return re.sub(r"[^a-z0-9]+", "-", metin).strip("-")


def baslik(metin):
    """'İSTANBUL' -> 'İstanbul'"""
    return " ".join(k[0] + k[1:].translate(str.maketrans("Iİ", "ıi")).lower() for k in metin.split())


def uret(yanit, eski, firmalar):
    kayitlar = yanit.get("data") if isinstance(yanit, dict) else yanit
    if not isinstance(kayitlar, list):
        raise ValueError("Beklenmeyen EPDK yanıtı")
    iller = eski["cities"]
    il_no = {il: i for i, il in enumerate(iller)}
    liste = []
    for k in kayitlar:
        if not duz(k.get("hizmetSekli")).casefold().startswith("halka"):
            continue
        enlem, boylam = sayi(k.get("enlem")), sayi(k.get("boylam"))
        if enlem is None or boylam is None or not (35 < enlem < 43 and 25 < boylam < 46):
            continue
        ac, dc = [], []
        for s in k.get("soketler") or []:
            tur = f"{duz(s.get('soketTipi'))} {duz(s.get('soketTuru'))}".upper()
            (dc if re.search(r"\bDC\b|CCS|CHADEMO", tur) else ac).append(round(sayi(s.get("soketGucu")) or 0))
        if not ac and not dc:
            continue
        adres = re.sub(r"\s*\( ?Ada: ?- ?, ?Pafta: ?- ?, ?Parsel: ?- ?\)", "", duz(k.get("adres")), flags=re.I)
        parca = re.search(r"([^\s/]+)\s*/\s*([^/]+)$", adres)
        il = baslik(parca[2]) if parca else ""
        marka = duz(k.get("marka"))
        liste.append({"no": duz(k.get("sarjIstasyonuNo")), "ad": duz(k.get("sarjIstasyonuAdi")) or marka, "marka": marka, "a": anahtar(marka), "e": round(enlem, 5), "b": round(boylam, 5), "adres": adres, "il": il if il in il_no else None, "ilce": parca[1] if parca and il in il_no else "", "ac": ac, "dc": dc})
    # Adresinden ili okunamayan az sayıdaki kayıt en yakın istasyonun iline yazılır.
    bilinen = [x for x in liste if x["il"]]
    for x in liste:
        if not x["il"] and bilinen:
            yakin = min(bilinen, key=lambda y: (y["e"] - x["e"]) ** 2 + ((y["b"] - x["b"]) * 0.78) ** 2)
            x["il"], x["ilce"] = yakin["il"], yakin["ilce"]
    liste.sort(key=lambda x: x["no"])
    adet = collections.Counter(x["a"] for x in liste)
    sira = {a: i for i, (a, _) in enumerate(sorted(adet.items(), key=lambda p: (-p[1], p[0])))}
    ilk = {}
    for x in liste:
        ilk.setdefault(x["a"], x["marka"])
    firms = [firmalar.get(a) or [ilk[a][:1].upper() + ilk[a][1:], None] for a in sira]
    rows = [[x["ad"], sira[x["a"]], x["e"], x["b"], x["adres"], il_no[x["il"]], x["ilce"], len(x["ac"]), max(x["ac"], default=0), len(x["dc"]), max(x["dc"], default=0)] for x in liste]
    return firms, iller, rows


def main():
    eski = json.loads(CIKTI.read_text(encoding="utf-8"))
    try:
        yanit = cek()
    except (urllib.error.URLError, TimeoutError) as hata:
        kod = getattr(hata, "code", None)
        if kod is not None and kod != 429 and kod < 500:
            raise
        print(f"EPDK şu an yanıt vermedi ({hata}); eski liste korunuyor.")
        return 0
    firms, iller, rows = uret(yanit, eski, json.loads(FIRMALAR.read_text(encoding="utf-8")))
    print(f"{len(rows)} istasyon, {len(firms)} firma (önceki {len(eski['rows'])})")
    if len(rows) < max(EN_AZ, len(eski["rows"]) * EN_AZ_ORAN):
        print("Liste eksik görünüyor; yayınlanmadı.", file=sys.stderr)
        return 1
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    bugun = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).date().isoformat()
    CIKTI.write_text(f'{{"date":"{bugun}","firms":{j(firms)},\n"cities":{j(iller)},\n"rows":[\n' + ",\n".join(map(j, rows)) + "\n]}\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
