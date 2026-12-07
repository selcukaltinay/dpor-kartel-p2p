# DPoR denetim düğümü kartelleşmesi – model kodu

Bu depo, aşağıdaki bildirinin bütün sayısal sonuçlarını üreten kodu içerir:

> S. Altınay ve B. Oral, "İtibara Dayalı Konsensüste Doğrulayıcı Kartelleşmesi: P2P Enerji Piyasalarında Fiyat Oluşumu Üzerine Oyun Teorik Bir Analiz," 2026.

Model, Zhao ve ark. (2024, *IEEE Access* 12:53698–53712) DPoR tasarımına kalibre edilmiş tekrarlı bir oyundur. Yalnızca Python standart kütüphanesi kullanılır.

## Çalıştırma

```bash
python3 dpor_cartel_model.py > results_nihai.json        # bildirideki temel senaryo (K = 6, ω = 0,30)
python3 dpor_cartel_model.py --uzun > results_uzun.json  # uzun sürüm parametreleri (K = 5, ω = 0,5)
python3 dpor_cartel_model.py --ek                        # yalnızca ek analizler (hızlı)
```

Tam çalıştırma, Q-öğrenme deneyi ve eşleşme simülasyonu dahil yaklaşık 15 saniye sürer. Bütün rastgele süreçler sabit tohumla çalışır; sonuçlar her çalıştırmada aynıdır.

Not: Sapmadan sonra cezayı uygulayan koalisyon sapan dışındaki k − 1 sadık üyedir; teslimat kanıtının sansürü ve çoğunluk yargısı bu koalisyona göre hesaplanır.

## Çıktı alanları ve bildirideki yerleri

| Alan | İçerik | Bildiri |
| --- | --- | --- |
| `welfare`, `annual` | Fiyat, tüketici rantı, refah; yıllık ölçek | Bölüm IV, Tablo I |
| `partial` | Kartel büyüklüğü, BFT eşikleri, h_max | Bölüm IV, Tablo II |
| `lambda` | İtibar hafızası ve h_max | Bölüm IV |
| `control_prob` | Rastgele seçimde üçte iki kontrol olasılığı | Bölüm III-D |
| `ranking` | Sıralama kuralı eşiği | Bölüm III-E |
| `sensitivity` | Duyarlılık analizi | Bölüm IV-A, Tablo III |
| `ek.rcn_variants`, `ek.rth`, `ek.rth09_variants`, `ek.piO_cournot` | R_cn, itibar eşiği (Zhao ve ark. R_set = 0,9 dahil) ve görevden alınma sonrası kâr varsayımları | Bölüm IV-A |
| `ek.zhao_literal` | Zhao ve ark. kesinleşme kuralının harfiyen okunuşu (6 düğümde tam kontrol 5 koltuk) | Bölüm IV-A |
| `ek.censor_all` | Dürüst denetim düğümlerinin teklifleri de sansürlenebildiğinde fiyatlar | Bölüm III-A, VI |
| `qlearning` | Öğrenen ajanlarla deney | Bölüm IV-B |
| `ek.zhao_market` | Zhao ve ark. eşleşme kuralı simülasyonu (itibar paylı ve ara değer fiyatı) | Bölüm IV-C, Tablo IV |

Parametreler dosyanın başındaki `P_NIHAI` ve `P_UZUN` sözlüklerindedir.

`literatur_taramasi.md`, bildirideki Scopus ve Web of Science taramasının sorgularını ve sonuçlarını içerir.
