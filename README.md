# Klarak

Klinik araştırma öğrenenler ve yapanlar için Türkçe ve İngilizce bir başvuru sitesi: araştırmacı rehberi, etik kurul rehberi, sık sorulan sorular, araştırmacı araçları (örneklem büyüklüğü, başvuru yolu, raporlama kılavuzu, istatistiksel test, araştırma planı, denetim listesi), yeterlilik haritası, seçilmiş kaynaklar, iki dilli terimler sözlüğü, doktora ve yüksek lisans yolu, programın tanıtımı ve site içi arama.

Adres: <https://besimagargun.com/klarak/> (geçici adres; site şimdilik arama motorlarına kapalıdır).

Site bağımsız bir öğrenci girişimidir. Bir derneğin, üniversitenin ya da şirketin resmî sitesi değildir.

## Nasıl çalışır

Site düz HTML olarak üretilir. Metinler `content/` klasöründeki TOML dosyalarında durur, `build.py` bunları sayfalara çevirir ve `dist/` klasörüne yazar. Kurulum gerekmez; Python 3.11 ya da daha yenisi yeterlidir. Araçlar ziyaretçinin tarayıcısında çalışır; sunucu tarafı yoktur.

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
| `content/masters.toml` | Yüksek lisans yolu (çizelge, altı aşama, yönetmelik maddeleri) |
| `content/faq.toml` | Sık sorulan sorular (başlıklar ve sorular) |
| `content/tools.toml` | Araçların bütün metinleri: araçlar sayfası, hesaplayıcı, yol bulucu, raporlama kılavuzları, test çizelgesi, plan şablonu, denetim listesi |
| `content/competency.toml` | Yeterlilik haritası (sekiz alan, düzeyler, kaynak ve lisans notu) |
| `content/search.toml` | Arama sayfasının metinleri |
| `content/resources.toml` | Kaynak rehberi (başlıklar ve kaynaklar) |
| `content/glossary.toml` | Sözlük (konular ve terimler) |
| `content/program.toml` | Program sayfası (programlar, hocalar, resmî sayfalar) |
| `content/home.toml` | Ana sayfa metinleri, bölüm kartları, dört ilke, yol haritası |
| `content/about.toml`, `content/contribute.toml` | Hakkında ve Katkı sayfaları |
| `content/ui.toml` | Menü, alt bilgi ve düğme metinleri |
| `src/templates.py` | Sayfa şablonları ve çizimler (logo, orman grafiği, çizelge) |
| `src/toolpages.py` | Araçların, yeterlilik haritasının, soruların ve aramanın şablonları; arama dizini |
| `src/assets/` | Stil, betik, yazı tipleri, görseller |
| `src/assets/js/calc.js` | Örneklem büyüklüğü hesabının çekirdeği (arayüzden bağımsız, sınanabilir) |
| `src/assets/js/tools.js` | Araçların arayüzü: hesaplayıcı, yol bulucu, test seçici, plan, listeler, harita, arama |
| `build.py` | Siteyi üretir; içeriği ve iç bağlantıları denetler |
| `tools/make_images.py` | Logo, simgeler ve paylaşım görsellerini üretir |
| `tools/check_links.py` | Dış bağlantıların çalışıp çalışmadığını denetler |
| `tools/test_calc.mjs` | Hesap çekirdeğini başvuru değerleriyle sınar (yayından önce çalışır) |
| `tools/calc_reference.json` | SciPy ile üretilmiş başvuru değerleri |
| `tools/make_calc_reference.py` | Başvuru değerlerini yeniden üretir (yalnızca hesap değişirse gerekir) |
| `tools/make_fonts.py` | Yazı tiplerini hazırlar (yalnızca yazı tipi değişirse gerekir) |
| `.github/workflows/deploy.yml` | Hesap sınaması, üretim ve yayın |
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

### Soru eklemek

`content/faq.toml` dosyasına bir blok ekleyin:

```toml
[[item]]
id = "ornek-soru"
id_en = "example-question"
group = "methods"
q = { tr = "Soru?", en = "Question?" }
a = { tr = "Birkaç cümlelik yanıt ve [ilgili sayfa](page:guide).", en = "A short answer with a [related page](page:guide)." }
```

`group` şunlardan biridir: `ethics`, `methods`, `publishing`, `study`, `site`. Yanıt kısa tutulur ve ayrıntının bulunduğu sayfaya bağlanır. Sorular arama dizinine kendiliğinden girer.

### Raporlama kılavuzu ya da test eklemek

İkisi de `content/tools.toml` içindedir. Raporlama kılavuzu için:

```toml
[[reporting.item]]
name = "CONSORT"
full = "Consolidated Standards of Reporting Trials"
group = "trial"
text = { tr = "Ne zaman kullanılır.", en = "When it is used." }
url = "https://www.equator-network.org/reporting-guidelines/consort/"
```

`group` şunlardan biridir: `trial`, `observational`, `review`, `diagnostic`, `qualitative`, `other`. Bağlantı EQUATOR Network'teki sayfaya gider.

Test seçicinin çizelgesine satır:

```toml
[[stattest.row]]
outcome = "cont"
design = "two"
test = { tr = "Bağımsız gruplarda t testi", en = "Independent-samples t test" }
note = { tr = "İsteğe bağlı kısa not.", en = "An optional short note." }
```

`outcome`: `cont`, `ord`, `cat`, `time`. `design`: `one`, `two`, `pair`, `many`, `rep`, `assoc`, `adj`. Aynı çifte birden çok satır yazılabilir. Çizelgenin dayandığı yayınlar `[[stattest.refs.item]]` bloklarındadır; kaynağı olmayan satır eklenmez.

### Başvuru yolu bulucunun sorularını değiştirmek

Sorular `content/tools.toml` içindeki `[[route.question]]` bloklarındadır. Her seçenek ya başka bir soruya (`next = "soru-id"`) ya da bir sonuca (`route = 3`) gider; sayı, `content/ethics.toml` içindeki `[[route]]` satırlarının sırasıdır (ilki 1). Böylece bulucu ile etik kurul rehberi aynı çizelgeyi kullanır; mevzuat değişince tek yer güncellenir. Çizelgeye satır eklenir ya da sıra değişirse bulucudaki sayılar da gözden geçirilir; olmayan bir satıra giden seçenek `build.py` tarafından yakalanır.

### Araştırma planı şablonunu değiştirmek

Bölümler `[[plan.section]]`, alanlar `[[plan.section.field]]` bloklarındadır (`id`, `label`, isteğe bağlı `hint`, `rows` ve ilgili aracı gösteren `tool`). Bir alanın `id` değeri ziyaretçinin tarayıcısındaki kaydın anahtarıdır; değiştirilirse o alana daha önce yazılanlar görünmez olur. Plan A4 kâğıda tek sayfa olarak basılır; alan eklerken yazdırma önizlemesine bakın.

### Yeterlilik haritası

Sekiz alan `content/competency.toml` içindeki `[[domain]]` bloklarındadır. Alan adları Joint Task Force for Clinical Trial Competency çerçevesinden (sürüm 3.1) alınmıştır; çerçeve CC BY-NC-SA 4.0 ile lisanslıdır ve onaylı bir Türkçe çevirisi yoktur. Bu nedenle sitede yalnızca alan adları, kısa bir açıklama ve özgün metne bağlantı bulunur; yeterlilik ifadelerinin çevirisi eklenmez. Onaylı bir çeviri için MRCT Center ile yazışmak gerekir.

Öz değerlendirme yanıtları yalnızca ziyaretçinin tarayıcısında durur. Bu sayfaya yanıtları bir sunucuya gönderen bir özellik eklenmez.

### Hesaplayıcıyı değiştirmek

Hesap `src/assets/js/calc.js` içindedir ve arayüzden ayrıdır. Bir formülü ya da sayısal yöntemi değiştirdikten sonra sınamayı çalıştırın:

```
node tools/test_calc.mjs
```

Sınama, sonuçları SciPy ile üretilmiş başvuru değerleriyle ve yayımlanmış bilinen sonuçlarla karşılaştırır. Yeni bir durum eklenirse başvuru değerleri de yeniden üretilir:

```
pip install scipy mpmath
python3 tools/make_calc_reference.py
```

Sayfadaki "Bu araç nasıl doğrulandı" bölümü (`content/tools.toml`, `[samplesize.check]`) sınamanın gerçekten yaptığını anlatır; sınama değişirse bu metin de güncellenir. Hesaplayıcının kapsamadığı durumlar (eşdeğerlik, sağkalım, küme randomizasyonu) sayfada açıkça yazar; yeni bir durum, sınaması yazılmadan eklenmez.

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

Menü `src/templates.py` içindeki `NAV` listesinden okunur. Tek başına duran sayfalar adıyla, gruplar `("grup", ("sayfa1", "sayfa2"))` biçiminde yazılır. Yeni bir sayfa için dört yer güncellenir: `build.py` içindeki `PAGES` (adresler), `templates.py` içindeki `NAV` ve `PAGE_FUNCS`, `content/ui.toml` içindeki `[nav]` (menü adı) ve grup içindeyse `[nav_desc]` (alt satırdaki kısa açıklama). Grup adları `[nav_group]` bölümündedir. Araç sayfalarının şablonları `src/toolpages.py` içindedir ve kendilerini `PAGE_FUNCS` listesine orada ekler. `content/` klasörüne konan her TOML dosyası kendiliğinden okunur.

Yeni bir araç, araçlar sayfasında `content/tools.toml` içindeki `[[hub.tool]]` bloğuyla görünür. Site içi arama dizini `src/toolpages.py` içinde sayfalardan, rehber adımlarından, sorulardan, araçlardan, kaynaklardan ve terimlerden üretilir; yeni bir içerik türü aranabilsin isteniyorsa oraya eklenir.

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

### Yazdırma

Her sayfa kâğıda uygun biçimde basılır: menü ve düğmeler gizlenir, kapalı yanıtlar açılır, alt bilgi tek satırlık kaynak notuna iner. Araştırma planı ve bireysel gelişim planı A4 kâğıda tek sayfa olarak tasarlanmıştır; ad ve danışman satırları elle doldurulmak üzere boş basılır, siteye kişisel bilgi girilmez. Baskı kuralları `src/assets/css/site.css` içindeki `@media print` bloklarındadır.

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

Yayın iş akışı siteyi üretmeden önce hesap sınamasını (`node tools/test_calc.mjs`) çalıştırır. Sınama ya da üretim başarısız olursa yeni sürüm yayına girmez, sitede önceki sürüm kalır.

Dış bağlantılar her pazartesi GitHub Actions ile denetlenir (`links.yml`). Kırık bir bağlantı bulunursa iş akışı kırmızıya döner ve özetinde hangi adresin çalışmadığı yazar. Elle çalıştırmak için:

```
python3 build.py && python3 tools/check_links.py
```

## Gizlilik ve yazı tipleri

Site çerez kullanmaz, ziyaretçi izlemez ve üçüncü taraflardan dosya yüklemez. Araçlara, plana, denetim listesine ve yeterlilik haritasına yazılanlar yalnızca ziyaretçinin tarayıcısında (localStorage) saklanır; hiçbir yere gönderilmez ve her sayfadaki temizleme düğmesiyle silinir. Yazı tipleri (Newsreader, IBM Plex Sans, IBM Plex Mono) SIL Open Font License ile dağıtılır ve sitenin kendisinden sunulur; lisans metinleri `src/assets/fonts/` klasöründedir.
