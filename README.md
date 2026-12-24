# Klarak

Klinik araştırma öğrenenler ve yapanlar için Türkçe ve İngilizce bir başvuru sitesi: seçilmiş kaynaklar, iki dilli terimler sözlüğü ve doktora yol haritası.

Geçici adres: `besimagargun.com/klarak` (depo herkese açık olup Pages açıldığında yayına girer).

Site bağımsız bir öğrenci girişimidir. Bir derneğin, üniversitenin ya da şirketin resmî sitesi değildir.

## Nasıl çalışır

Site düz HTML olarak üretilir. Metinler `content/` klasöründeki TOML dosyalarında durur, `build.py` bunları sayfalara çevirir ve `dist/` klasörüne yazar. Kurulum gerekmez; Python 3.11 ya da daha yenisi yeterlidir.

```
python3 build.py --serve
```

Bu komut siteyi üretir ve `http://127.0.0.1:8000` adresinde açar. Bir dosyayı değiştirdikten sonra komutu yeniden çalıştırın.

`main` dalına gönderilen her değişiklik GitHub Actions ile yeniden üretilir ve yayımlanır.

## Dosyalar

| Dosya | Ne işe yarar |
| --- | --- |
| `site.toml` | Sitenin adı, adresi, iletişim kanalı, son gözden geçirme tarihi |
| `content/resources.toml` | Kaynak rehberi (başlıklar ve kaynaklar) |
| `content/glossary.toml` | Sözlük (konular ve terimler) |
| `content/journey.toml` | Doktora yolu (çizelge, aşamalar, kontrol listesi) |
| `content/home.toml` | Ana sayfa metinleri, dört ilke, yol haritası |
| `content/about.toml`, `content/contribute.toml` | Hakkında ve Katkı sayfaları |
| `content/ui.toml` | Menü, alt bilgi ve düğme metinleri |
| `src/templates.py` | Sayfa şablonları ve çizimler (logo, orman grafiği, çizelge) |
| `src/assets/` | Stil, betik, yazı tipleri, görseller |
| `build.py` | Siteyi üretir; içeriği ve iç bağlantıları denetler |
| `tools/make_images.py` | Logo, simgeler ve paylaşım görsellerini üretir |
| `tools/check_links.py` | Dış bağlantıların çalışıp çalışmadığını denetler |
| `tools/make_fonts.py` | Yazı tiplerini hazırlar (yalnızca yazı tipi değişirse gerekir) |
| `.github/workflows/deploy.yml` | Üretim ve yayın |
| `.github/workflows/links.yml` | Haftalık dış bağlantı denetimi |

`dist/` klasörü üretilir, depoya girmez.

## Nasıl yapılır

### Kaynak eklemek

`content/resources.toml` dosyasının sonuna bir blok ekleyin:

```toml
[[resource]]
title = "Kaynağın adı"
org = "Yayımlayan kurum"
year = 2025
url = "https://..."
cat = "core"
langs = ["en"]
note = { tr = "Bir iki cümleyle ne işe yaradığı.", en = "What it is for, in a sentence or two." }
```

`cat` şu başlıklardan biridir: `core`, `ethics`, `turkiye`, `reporting`, `registries`, `evidence`, `stats`, `training`, `publishing`. Kayıt ya da ücret gerekiyorsa `access = { tr = "...", en = "..." }` satırı eklenir. Kaynaklar sayfada dosyadaki sırayla görünür.

### Terim eklemek

`content/glossary.toml` dosyasına bir blok ekleyin:

```toml
[[term]]
id = "ornek-terim"
tr = "Örnek terim"
en = "Example term"
group = "design"
see = ["randomizasyon"]
[term.def]
tr = "Türkçe tanım."
en = "English definition."
```

`id` küçük harfli ve Türkçe karaktersiz yazılır; terimin kalıcı adresi olur, sonradan değiştirmeyin. `group` şunlardan biridir: `design`, `ethics`, `conduct`, `stats`, `evidence`. İsteğe bağlı alanlar: `abbr_tr`, `abbr_en` (kısaltma), `aka_tr`, `aka_en` (diğer adlar), `see` (ilgili terimlerin `id` değerleri). Sıralama kendiliğinden yapılır.

### Adı, adresi ya da iletişim kanalını değiştirmek

Hepsi `site.toml` dosyasındadır. Metinlerde ad yazılmaz, `{name}` yer tutucusu kullanılır; ad değişince bütün sayfalar, logo yanındaki yazı ve paylaşım görselleri birlikte değişir.

```
python3 tools/make_images.py
python3 build.py
```

`make_images.py` için bir kez `pip install pillow` gerekir. Bu adım atlanırsa `build.py` durur ve hatırlatır.

Katkı sayfasındaki öneri kanalı `site.toml` içindeki `[contact]` bölümünden açılır: `form_url` doluysa düğme o forma gider, `email` doluysa sayfada küçük bir form görünür ve öneri e-posta taslağı olarak açılır. İkisi de boşsa "hazırlanıyor" notu görünür.

### Yol haritasını güncellemek

`content/home.toml` içindeki `[[roadmap.row]]` bloklarında `phase` değerini değiştirin (1: yayında, 2: hazırlanıyor, 3: planlanıyor). Yayına giren bir bölümün sayfası varsa `page` satırı eklenir.

### Yayına almak

1. Depoyu herkese açık yapın: Settings > General > Danger Zone > Change repository visibility.
2. Settings > Pages > Build and deployment > Source: **GitHub Actions** seçin.
3. Actions > "Siteyi yayımla" > Run workflow.

Birkaç dakika içinde site `besimagargun.com/klarak` adresinde açılır. Depo özelken aynı iş akışı yalnızca üretim ve denetim adımını çalıştırır, yayın yapmaz.

Site arama motorlarına kapalı başlar. Duyurmaya hazır olduğunuzda `site.toml` içinde `indexable = true` yapın. Depo bağlantısının alt bilgide görünmesi için `show_repo = true` yeterlidir.

### Kendi alan adına taşımak

1. Alan adını alın ve DNS kayıtlarını GitHub Pages'e yönlendirin.
2. Settings > Pages > Custom domain alanına adresi yazın.
3. `site.toml` içinde `url` satırını değiştirin (ör. `url = "https://klarak.org"`), sonra `python3 tools/make_images.py && python3 build.py`.

Sayfalar arası bağlantılar görelidir; adres değişince başka bir dosyaya dokunmak gerekmez.

## Yazım kuralları

- Her metin iki dilde yazılır. Bir dil eksikse `build.py` hata verir.
- Uzun (U+2014) ve kısa (U+2013) tire kullanılmaz; aralıklarda `-` yazılır. `build.py` bunu da denetler.
- Bağlantılar birincil kaynağa, yani metni yayımlayan kurumun kendi sayfasına gider.
- Gerçek olmayan kişi, kurum, ders, etkinlik ya da yayın bilgisi eklenmez.
- Mevzuat bilgisinde bağlayıcı olan Resmî Gazete metnidir; sayfalarda bu açıkça yazar.

## Denetimler

`build.py` her çalıştığında şunlara bakar: iki dilin eksiksiz olması, yinelenen terim ve adresler, `see` başvuruları, sayfa içi ve sayfalar arası bağlantılar, yinelenen `id` değerleri.

Dış bağlantılar her pazartesi GitHub Actions ile denetlenir (`links.yml`). Kırık bir bağlantı bulunursa iş akışı kırmızıya döner ve özetinde hangi adresin çalışmadığı yazar. Elle çalıştırmak için:

```
python3 build.py && python3 tools/check_links.py
```

## Gizlilik ve yazı tipleri

Site çerez kullanmaz, ziyaretçi izlemez ve üçüncü taraflardan dosya yüklemez. Yazı tipleri (Newsreader, IBM Plex Sans, IBM Plex Mono) SIL Open Font License ile dağıtılır ve sitenin kendisinden sunulur; lisans metinleri `src/assets/fonts/` klasöründedir.
