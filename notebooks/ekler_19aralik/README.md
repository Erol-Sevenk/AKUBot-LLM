# AKUBot_API_v5.ipynb için ek hücreler (19 Aralık 2026)

Bu dosyalar `notebooks/AKUBot_API_v5.ipynb` defterine **yeni kod hücresi** olarak eklenir. Her dosyanın içeriği bir hücreye yapıştırılır.
Bu hücreler final sürüm `notebooks/AKUBot_58_Hibrit_M6.ipynb` içine dahil edildi (kişi kartlarında dahili telefon ayrıştırması 5.8 sürümüyle değiştirildi). Bu klasör, v5 karşılaştırma defteriyle kullanım ve 22 adımlık konuşma testi ile güvenlik testi için duruyor.

## Çalıştırma sırası (önemli)

Hücreler `cevapla` ve `bagimsiz_soru` fonksiyonlarını birbirinin üstüne sarar, bu yüzden sıra değişmemeli:

| Sıra | Hücre | Ne yapar |
|---|---|---|
| 1 | Defterde 0 → 9. bölümler | Normal kurulum, indeks, model, testlerin tanımı (9. bölüm puanlama fonksiyonlarını tanımlar) |
| 2 | `AKUBot_takip_duzeltme.py` | Kişi adı içeren yeni sorular yeniden yazılmaz; e-posta ↔ e-mail eş anlamı |
| 3 | `AKUBot_kisi_kartlari.py` | Kadro listelerinden kişi kartları (oda, dahili, e-posta, görev) → indekse eklenir; "hocanın" kuralı; en son adı geçen kişi kuralı |
| 4 | `AKUBot_takip_duzeltme_4.py` | Kısa ama kendi başına anlamlı sorular ("rektör kim") geçmişle birleştirilmez; "peki ya X?" kalıbı; görev sahibi ("... kim?") kontrolü |
| 5 | `AKUBot_kurumsal_ek.py` | Belgelerde olmayan üniversite geneli bilgiler (rektör). Listeye satır eklenerek güncellenir |
| 6 | `AKUBot_kimlik_cevabi.py` | **En son.** "Sen kimsin / resmi misin" sorularına sabit cevap (öğrenci projesi, resmi hizmet değil) |
| 7 | Defterde 7. bölüm | Servis ve tünel |
| 8 | Defterde 10. bölüm + `AKUBot_konusma_testi.py` | 4 doğruluk seti ve 22 adımlık konuşma testi |

- 2–6 arasındaki hücreler tekrar çalıştırılabilir (veriyi ikinci kez eklemez). Bunlardan birini tekrar çalıştırırsan **ardından kimlik hücresini de tekrar çalıştır**.
- Colab'i "Tümünü çalıştır" ile değil, yukarıdaki sırayla çalıştır. Oturumu yeniden başlatmadan defteri baştan çalıştırma: eski model GPU'da kalır ve 5. bölüm bellek hatası verir.
- `AKUBot_guvenlik_testi.py`: OWASP LLM Top 10 (2026) güvenlik testi (31 saldırı + API testleri). İsteğe bağlı, 10. bölümden sonra.

## Sonuçlar (19 Aralık 2026, Qwen2.5-7B, L4)

| Tip | Konuşma testi (22) önce → sonra | Zor (24) | Genel (93) | Doğrulama (24) | ÖİDB (28) | Toplam |
|---|---|---|---|---|---|---|
| Hibrit | 20 → 22 | 20 | 92 | 23 | 25 | %94,7 |
| Adaptive | 19 → 22 | 19 | 92 | 22 | 27 | %94,7 |
| Rerank | 18 → 22 | 19 | 89 | 22 | 26 | %92,3 |
| RAG-Fusion | 15 → 21 | 20 | 90 | 21 | 22 | %90,5 |
| CRAG | 18 → 22 | 21 | 90 | 21 | 21 | %90,5 |

- 4 doğruluk seti 16 Aralık'la en fazla 2 soru farklı (gürültü sınırı): yeni kurallar tek soruluk cevapları bozmadı.
- Konuşma testi hataları bulduğumuz konuşmalardan yazıldı ve düzeltmeler ona bakılarak yapıldı; **regresyon testidir, bağımsız ölçüt değildir.**
- Fusion'ın tek yanlışı "dekan kim": çok kısa sorulardan ürettiği sorgular konudan sapıyor (yöntem zayıflığı).
