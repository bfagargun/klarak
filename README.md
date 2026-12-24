# Klarak

Klinik araştırma öğrenenler ve yapanlar için Türkçe ve İngilizce bir başvuru sitesi: araştırmacı rehberi, etik kurul rehberi, seçilmiş kaynaklar, iki dilli terimler sözlüğü, doktora yol haritası ve programın tanıtımı.

Adres: <https://besimagargun.com/klarak/> (geçici adres; site şimdilik arama motorlarına kapalıdır).

Site bağımsız bir öğrenci girişimidir. Bir derneğin, üniversitenin ya da şirketin resmî sitesi değildir.

## Nasıl çalışır

Site düz HTML olarak üretilir. Metinler `content/` klasöründeki TOML dosyalarında durur, `build.py` bunları sayfalara çevirir ve `dist/` klasörüne yazar. Kurulum gerekmez; Python 3.11 ya da daha yenisi yeterlidir.

```
python3 build.py --serve
```

Bu komut siteyi üretir ve `http://127.0.0.1:8000` adresinde açar. Bir dosyayı değiştirdikten sonra komutu yeniden çalıştırın.

`main` dalına gönderilen her değişiklik GitHub Actions ile yeniden üretilir ve birkaç dakika içinde yayına girer. Yayına girmesini istemediğiniz bir değişikliği `main` dalına göndermeyin.

## Dosyalar

| Dosya | Ne işe yarar |
| --- | --- |
| `site.toml` | Sitenin adı, adresi, iletişim kanalı, son gözden geçirme tarihi |
| `content/guide.toml` | Araştırmacı rehberi (dört evre, on iki adım, tasarım tablosu) |
| `content/ethics.toml` | Etik kurul rehberi (başvuru yolları, dosya, süreç, süreler, kaynaklar) |
| `content/journey.toml` | Doktora yolu (çizelge, aşamalar, kontrol listesi) |
| `content/resources.toml` | Kaynak rehberi (başlıklar ve kaynaklar) |
| `content/glossary.toml` | Sözlük (konular ve terimler) |
| `content/program.toml` | Program sayfası (programlar, hocalar, resmî sayfalar) |
| `content/home.toml` | Ana sayfa metinleri, bölüm kartları, dört ilke, yol haritası |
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

### Hocaların bilgilerini güncellemek

Kişiler `content/program.toml` içindeki `[[person]]` bloklarında durur. Ana sayfadaki "Biz kimiz" bölümü de aynı blokları okur.

```toml
[[person]]
name = "Prof. Dr. Adı Soyadı"
initials = "AS"
url = "https://avesis.istanbul.edu.tr/..."
photo = "img/people/adi-soyadi.jpg"
unit = { tr = "Fakülte, anabilim dalı", en = "Faculty, department" }
areas = { tr = "Çalışma alanı", en = "Field of work" }
bio = { tr = "İki üç cümlelik özgeçmiş.", en = "A short biography in two or three sentences." }
```

`photo` ve `bio` isteğe bağlıdır. Fotoğraf yoksa adın baş harfleri görünür. Fotoğrafı kare kesip (en az 320 x 320 piksel) `src/assets/img/people/` klasörüne koyun. Buraya yalnızca kişinin kendi onayladığı bilgi ve fotoğraf girer.

### Menüye sayfa eklemek

Menü `src/templates.py` içindeki `NAV` listesinden okunur. Tek başına duran sayfalar adıyla, gruplar `("grup", ("sayfa1", "sayfa2"))` biçiminde yazılır. Yeni bir sayfa için dört yer güncellenir: `build.py` içindeki `PAGES` (adresler), `templates.py` içindeki `NAV` ve `PAGE_FUNCS`, `content/ui.toml` içindeki `[nav]` (menü adı) ve grup içindeyse `[nav_desc]` (alt satırdaki kısa açıklama). Grup adları `[nav_group]` bölümündedir.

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

### Yayın ve arama motorları

Site yayındadır: depo herkese açıktır ve Settings > Pages > Source alanında **GitHub Actions** seçilidir. `main` dalına gönderilen her değişiklik "Siteyi yayımla" iş akışıyla yayına girer; elle çalıştırmak için Actions > "Siteyi yayımla" > Run workflow.

Site arama motorlarına kapalıdır: her sayfada `noindex` etiketi vardır, arama motorları sayfaları sonuçlarında göstermez. Adresi bilen herkes siteyi açabilir, depo da herkese açıktır. Duyurmaya hazır olduğunuzda `site.toml` içinde `indexable = true` yapın. Depo bağlantısının alt bilgide görünmesi için `show_repo = true` yeterlidir.

Site her cihazda açık temayla açılır. Koyu tema yalnızca üst köşedeki düğmeyle açılır ve o tarayıcıda hatırlanır.

### Kendi alan adına taşımak

1. Alan adını alın ve DNS kayıtlarını GitHub Pages'e yönlendirin.
2. Settings > Pages > Custom domain alanına adresi yazın.
3. `site.toml` içinde `url` satırını değiştirin (ör. `url = "https://klarak.org"`), sonra `python3 tools/make_images.py && python3 build.py`.

Sayfalar arası bağlantılar görelidir; adres değişince başka bir dosyaya dokunmak gerekmez.

## Yazım kuralları

- Her metin iki dilde yazılır. Bir dil eksikse `build.py` hata verir.
- Uzun (U+2014) ve kısa (U+2013) tire kullanılmaz; aralıklarda `-` yazılır. `build.py` bunu da denetler.
- Bağlantılar birincil kaynağa, yani metni yayımlayan kurumun kendi sayfasına gider.
- Gerçek olmayan kişi, kurum, ders, etkinlik ya da yayın bilgisi eklenmez. Kişiler ve programlar hakkında yalnızca üniversitenin kamuya açık sayfalarında doğrulanan ya da ilgili kişinin onayladığı bilgi yazılır.
- Mevzuat bilgisinde bağlayıcı olan Resmî Gazete metnidir; sayfalarda bu açıkça yazar. Süre ve madde numarası içeren her bilgi kaynağıyla birlikte verilir; mevzuat değiştiğinde `content/ethics.toml` ve `content/journey.toml` gözden geçirilir.
- Metin içinde sözlük terimine `[metin](term:terim-id)`, başka bir sayfaya `[metin](page:sayfa#bölüm)` biçiminde bağlantı verilir; `build.py` hedefin var olduğunu denetler.

## Denetimler

`build.py` her çalıştığında şunlara bakar: iki dilin eksiksiz olması, yinelenen terim ve adresler, `see` başvuruları, sayfa içi ve sayfalar arası bağlantılar, yinelenen `id` değerleri.

Dış bağlantılar her pazartesi GitHub Actions ile denetlenir (`links.yml`). Kırık bir bağlantı bulunursa iş akışı kırmızıya döner ve özetinde hangi adresin çalışmadığı yazar. Elle çalıştırmak için:

```
python3 build.py && python3 tools/check_links.py
```

## Gizlilik ve yazı tipleri

Site çerez kullanmaz, ziyaretçi izlemez ve üçüncü taraflardan dosya yüklemez. Yazı tipleri (Newsreader, IBM Plex Sans, IBM Plex Mono) SIL Open Font License ile dağıtılır ve sitenin kendisinden sunulur; lisans metinleri `src/assets/fonts/` klasöründedir.
