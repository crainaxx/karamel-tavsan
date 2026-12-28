# Karamel Tavşan 🐰

Mac masaüstünde yaşayan küçük, karamel renkli bir Hollanda Lop tavşanı. Bir kulağı havada, bir kulağı aşağıda.

![Karamel Tavşan](onizleme.gif)

## Neler yapıyor?

- Otururken nefes alıyor, burnunu oynatıyor, göz kırpıyor.
- Arada bir dönüp sana bakıyor.
- Yukarıdan düşen havucu yakalayıp yiyor.
- **Tıklayınca** zıplıyor.
- **Sürükleyince** bıraktığın yerde kalıyor.
- **Sağ tıklayınca** menü açılıyor: havuç ver, bana bak, boyut, kapat.

## Kurulum

1. `./paketle.sh` komutunu çalıştır. Uygulama `cikti` klasöründe oluşur.
2. **Karamel Tavsan**'ı Uygulamalar klasörüne sürükle ve çift tıkla.

Uygulama Apple onaylı değil. Başka bir Mac'e gönderirsen ilk açılışta engellenir. O zaman **Sistem Ayarları > Gizlilik ve Güvenlik** sayfasının en altındaki **Yine de Aç** düğmesine basmak gerekir.

macOS 15 (Apple Silicon) üzerinde denendi.

## Nasıl çalışıyor?

Tavşan Blender'da Python koduyla modellendi. 380 karesi önceden render edildi, uygulama bu kareleri şeffaf bir pencerede oynatıyor.

| Klasör | İçinde ne var |
| --- | --- |
| `uygulama/` | Mac uygulaması: pencere ve tıklamalar `main.js`, davranışlar `index.html`, kareler `frames/` |
| `blender/` | Tavşanın modeli (`rabbit.py`), hareketleri (`anim.py`) ve render betiği |

### Tavşanı yeniden render etmek

Blender 5.3 ile yapıldı. M1 MacBook Air'de yaklaşık bir saat sürüyor.

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/render_all.py --
python3 blender/kareleri_cevir.py
./paketle.sh
```

## Lisans

[MIT](LICENSE)

---

Fikir ve tasarım yönetimi: Duru. Kod ve model Claude ile birlikte yapıldı.
