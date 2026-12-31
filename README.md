# sarjimnot-veri

[ŞarjımNot](https://sarjimnot.com/sarj-istasyonlari) haritasının okuduğu halka açık şarj istasyonları listesi. Her gece `topla.py` ile yenilenir.

- Kaynak: Enerji Piyasası Düzenleme Kurumu (EPDK), Şarj İstasyonları Listesi web servisi. Bu depo EPDK'nın resmî yayını değildir.
- Fiyat ve anlık doluluk içermez.
- `firmalar.json`: firma adları ve ŞarjımNot fiyat listesindeki kimlikleri.

## Yakıt fiyatları

`yakit.json`: il il benzin ve motorin fiyatı (TL/litre). Kaynak: EPDK, İllere Göre Akaryakıt Bayi Fiyatları web servisi; büyük dağıtıcıların bildirdiği güncel fiyatların ortancası. Günde iki kez `yakit.py` ile yenilenir. İstasyondaki fiyat birkaç kuruş farklı olabilir.
