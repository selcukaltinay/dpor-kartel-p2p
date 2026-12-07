# Literatür taraması (Scopus ve Web of Science)

Tarih: 7 Aralık 2026. Erişim: Marmara Üniversitesi VETİS üzerinden.
Kapsam: 2018–2026 yayın yılları. Scopus'ta TITLE-ABS-KEY, WoS Core Collection'da TS alanı.

| Kod | Sorgu (özet) | Scopus | WoS |
|---|---|---|---|
| S1 | blockchain AND ("peer-to-peer" OR P2P) AND "energy trading" | 1051 | 667 |
| S2 | S1 AND reputation | 27 | 21 |
| S3 | S1 AND (collusion OR collusive OR cartel* OR collude*) | 2 | 1 |
| S4 | blockchain AND ("energy trading" OR "energy market" OR "electricity market") AND (consensus OR validator* OR delegate* OR miner* OR "audit node*") AND (collusion OR collusive OR cartel* OR collude*) | 4 | 1 |
| S5 | S1 AND "game theor*" | 62 | – |
| S6 | ("proof of reputation" OR DPoR OR "reputation-based consensus") AND (energy OR electricity) | 49 | – |
| S7 | blockchain AND (validator* OR "block producer*" OR delegate*) AND (collusion OR cartel*) AND ("game theor*" OR "repeated game") | 6 | – |

Tam Scopus sorguları:
- S1: `TITLE-ABS-KEY(blockchain AND ("peer-to-peer" OR p2p) AND "energy trading") AND PUBYEAR > 2017`
- S2: `TITLE-ABS-KEY(blockchain AND ("peer-to-peer" OR p2p) AND "energy trading" AND reputation) AND PUBYEAR > 2017`
- S3: `TITLE-ABS-KEY(blockchain AND ("peer-to-peer" OR p2p) AND "energy trading" AND (collusion OR collusive OR cartel OR collude*)) AND PUBYEAR > 2017`
- S4: `TITLE-ABS-KEY(blockchain AND ("energy trading" OR "energy market" OR "electricity market") AND (consensus OR validator* OR delegate* OR miner* OR "audit node*") AND (collusion OR collusive OR cartel OR collude*)) AND PUBYEAR > 2017`
- S5: `TITLE-ABS-KEY(blockchain AND ("peer-to-peer" OR p2p) AND "energy trading" AND "game theor*") AND PUBYEAR > 2017`
- S6: `TITLE-ABS-KEY(("proof of reputation" OR "proof-of-reputation" OR dpor OR "reputation-based consensus") AND (energy OR electricity)) AND PUBYEAR > 2017`
- S7: `TITLE-ABS-KEY(blockchain AND (validator* OR "block producer*" OR delegate*) AND (collusion OR cartel*) AND ("game theor*" OR "repeated game")) AND PUBYEAR > 2017`

WoS sorguları aynı terimlerle `TS=(...) AND PY=(2018-2026)` biçiminde çalıştırıldı.

## S3 ve S4 sonuçlarının içeriği

- Samy ve ark. (2021), SPETS, Sensors 21(23): gizlilik koruyan enerji ticareti. Gizli anlaşma bir gizlilik saldırısı olarak ele alınıyor.
- Kumar ve ark. (2025), RBCET, IEEE Trans. Consumer Electronics 71(2):3040–3051: itibar tabanlı uzlaşma. Gizli anlaşma DDoS ve Sybil ile birlikte bir güvenlik saldırısı olarak sayılıyor. Fiyat ya da refah etkisi incelenmiyor.
- Liang ve ark. (2026), ShardVPP, J. Phys. Conf. Ser. 3308(1): parçalı veri ticareti.
- Kalan kayıtlar konferans kitabı ön sayfaları (Blocksys 2020, WINE 2025).

Sonuç: Bu taramada, P2P enerji piyasasında uzlaşma düğümlerinin kartelleşmesini fiyat oluşumu ve refah açısından oyun teorisiyle inceleyen bir çalışma bulunamadı. Gizli anlaşma yalnızca güvenlik ya da gizlilik tehdidi olarak geçiyor. Genel blokzincir literatüründe DPoS için gizli anlaşma analizi var (S7; ör. Qi ve ark. 2022), ancak bunlar enerji piyasası ya da fiyat etkisi içermiyor.

## Bildiriye eklenen yeni kaynaklar

- Tushar ve ark. 2020, IEEE TSG 11(4):3185–3200 (P2P ticaret genel bakış)
- Doan, Cho, Kim 2021, IEEE Access 9:49206–49218 (çift açık artırma ve oyun teorisi)
- Dong ve ark. 2022, Applied Energy 325:119852 (enerji blokzincirinde oyun teorik P2P strateji)
- Wang ve ark. 2021, RBT, Applied Energy 295:117056 (itibar sistemi)
- Kumar ve ark. 2025, RBCET, IEEE TCE 71(2):3040–3051
- Yang, Chen, Cui 2026, RepuTrade, Computers 15(3):199
- Qi ve ark. 2022, DPoS gizli anlaşma saldırısı, CCIS 1679:194–206
