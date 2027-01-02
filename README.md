# Karakademi

Klinik araştırma öğrenenler ve yapanlar için Türkçe ve İngilizce bir başvuru sitesi: araştırmacı rehberi, etik kurul rehberi, uygulama dosyası (kurgusal bir araştırmanın altı aşaması), yöntem notları, sık sorulan sorular, araştırmacı araçları (örneklem büyüklüğü, başvuru yolu, raporlama kılavuzu, istatistiksel test, araştırma planı, denetim listesi), yeterlilik haritası, seçilmiş kaynaklar, iki dilli terimler sözlüğü, doktora ve yüksek lisans yolu, programın tanıtımı ve site içi arama.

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
| `site.toml` | Sitenin adı, adresi, iletişim kanalı, kaynakların gözden geçirilme tarihi (`reviewed`) ve sitenin güncellenme tarihi (`updated`) |
| `content/guide.toml` | Araştırmacı rehberi (dört evre, on iki adım, tasarım tablosu) |
| `content/ethics.toml` | Etik kurul rehberi (başvuru yolları, dosya, süreç, süreler, kaynaklar) |
| `content/journey.toml` | Doktora yolu (çizelge, aşamalar, kontrol listesi) |
| `content/masters.toml` | Yüksek lisans yolu (çizelge, altı aşama, yönetmelik maddeleri) |
| `content/faq.toml` | Sık sorulan sorular (başlıklar ve sorular) |
| `content/tools.toml` | Araçların bütün metinleri: araçlar sayfası, hesaplayıcı, yol bulucu, raporlama kılavuzları, test çizelgesi, plan şablonu, denetim listesi |
| `content/competency.toml` | Yeterlilik haritası (sekiz alan, düzeyler, içeriğin alanlara dağılımı, kaynak ve lisans notu) |
| `content/practice.toml`, `content/practice_1.toml` ... `practice_6.toml` | Uygulama dosyası: genel sayfa ve altı aşama (belgeler, rol görevleri, tartışma soruları) |
| `content/notes.toml`, `content/note_*.toml` | Yöntem notları: dizin sayfası ve her not için bir dosya |
| `content/search.toml` | Arama sayfasının metinleri |
| `content/resources.toml` | Kaynak rehberi (başlıklar ve kaynaklar) |
| `content/glossary.toml` | Sözlük (konular ve terimler) |
| `content/program.toml` | Program sayfası (programlar, hocalar, resmî sayfalar) |
| `content/home.toml` | Ana sayfa metinleri, bölüm kartları, "Uygulayarak öğrenin" bölümü, dört ilke, yol haritası |
| `content/about.toml`, `content/contribute.toml` | Hakkında ve Katkı sayfaları |
| `content/ui.toml` | Menü, alt bilgi ve düğme metinleri |
| `src/templates.py` | Sayfa şablonları ve çizimler (logo, orman grafiği, çizelge) |
| `src/toolpages.py` | Araçların, yeterlilik haritasının, soruların ve aramanın şablonları; arama dizini |
| `src/learnpages.py` | Uygulama dosyasının şablonları ve şekilleri (tasarım şeması, gönüllü akışı, alım eğrisi, değişim dağılımı, duyarlılık grafiği) |
| `src/notepages.py` | Yöntem notlarının şablonları ve şekilleri (durdurma sınırları, PRECIS-2 çarkı) |
| `src/practicecalc.py`, `src/stats.py` | Uygulama dosyasındaki bütün sayıları veri dosyasından hesaplar (yalnızca standart kitaplık) |
| `src/assets/data/` | Kurgusal KURGU-1 araştırmasının veri dosyaları: ham ve kilitli (CSV) |
| `src/assets/css/learn.css` | Uygulama dosyası ve yöntem notlarının stili (yalnızca o sayfalarda yüklenir) |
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
| `tools/make_practice_data.py` | Kurgusal veri kümesini üretir (yalnızca veri yeniden kurulacaksa gerekir) |
| `tools/test_practice.py` | Veri kümesini ve sayfalardaki analizleri başvuru değerleriyle sınar (yayından önce çalışır) |
| `tools/practice_reference.json` | SciPy ve NumPy ile üretilmiş başvuru değerleri |
| `tools/make_practice_reference.py` | Bu başvuru değerlerini yeniden üretir (yalnızca veri ya da hesap değişirse gerekir) |
| `.github/workflows/deploy.yml` | Hesap ve veri sınamaları, üretim ve yayın |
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
domain = 4
level = 1
langs = ["en"]
note = { tr = "Bir iki cümleyle ne işe yaradığı.", en = "What it is for, in a sentence or two." }
```

`cat` şu başlıklardan biridir: `core`, `ethics`, `turkiye`, `reporting`, `registries`, `evidence`, `stats`, `training`, `publishing`. Kayıt ya da ücret gerekiyorsa `access = { tr = "...", en = "..." }` satırı eklenir. `domain` ve `level` yeterlilik etiketidir (aşağıda "Yeterlilik etiketleri"). Kaynaklar sayfada dosyadaki sırayla görünür.

### Terim eklemek

`content/glossary.toml` dosyasına bir blok ekleyin:

```toml
[[term]]
id = "ornek-terim"
tr = "Örnek terim"
en = "Example term"
group = "design"
domain = 1
level = 1
see = ["randomizasyon"]
[term.def]
tr = "Türkçe tanım."
en = "English definition."
```

`id` küçük harfli ve Türkçe karaktersiz yazılır; terimin kalıcı adresi olur, sonradan değiştirmeyin. `group` şunlardan biridir: `design`, `ethics`, `conduct`, `stats`, `evidence`. `domain` ve `level` yeterlilik etiketidir. İsteğe bağlı alanlar: `abbr_tr`, `abbr_en` (kısaltma), `aka_tr`, `aka_en` (diğer adlar), `see` (ilgili terimlerin `id` değerleri). Sıralama kendiliğinden yapılır.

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

### Yeterlilik etiketleri

Her kaynak, terim, rehber adımı, araç, yöntem notu ve uygulama dosyası aşaması çerçevenin bir alanına ve bir düzeyine bağlanır:

- `domain`: alan numarası, 1-8 (`content/competency.toml` içindeki `[[domain]]` bloklarının `id` değeri).
- `level`: 1 temel, 2 yetkin, 3 ileri.

Bir öğe birden çok alana değiyorsa en çok ilgili olduğu alan yazılır. Uygulama dosyasının aşamaları `domains = [1, 4]` biçiminde iki alan alabilir. Etiketi olmayan bir kaynak, terim, rehber adımı ya da araç varsa `build.py` hata verir.

Etiketler kaynaklar ve sözlük sayfalarında süzgeç olur (`?d=3` alanı, `?l=1` düzeyi seçili açar) ve yeterlilik haritasındaki dağılım çizelgelerini besler. Çizelgelerdeki sayılar içerikten hesaplanır. Çizelgenin altındaki yorum (`[coverage]` içindeki `gap`) elle yazılmıştır; dağılım değişip yorum yanlış kalırsa `build.py` uyarır.

Etiketleri ve alanların kısa adlarını (`short`) bu site vermiştir; çerçevenin kendisinde içerik eşleştirmesi yoktur. Sayfada bu açıkça yazar.

### Uygulama dosyası

Dosya tek bir kurgusal araştırmanın (KURGU-1) çevresinde döner. Araştırma, ürün, merkezler, gönüllüler ve sayıların tümü öğretim amacıyla üretilmiştir; her sayfa bunu en üstte söyler. Bu not kaldırılmaz.

- Genel sayfa `content/practice.toml`, aşamalar `content/practice_1.toml` ... `practice_6.toml` dosyalarındadır. Bir aşamada belgeler `[[doc]]`, rol görevleri `[[task]]`, tartışma soruları `questions` içindedir.
- Belge türleri (`kind`): `kv` (iki sütunlu özet), `table`, `list`, `text`, `cols`, `schedule` (değerlendirme çizelgesi), `excerpt`, `qa`, `cases`, `queries`, `code`, `figure`, `data`.
- Sayılar elle yazılmaz. Metindeki `{est}`, `{lo}`, `{p}` gibi yer tutucular site üretilirken `src/assets/data/kurgu-1-kilitli.csv` dosyasından hesaplanır (`src/learnpages.py` içindeki `values`). Bilinmeyen bir yer tutucu yazılırsa `build.py` hata verir.
- Veri dosyası değişirse: `python3 tools/make_practice_reference.py` (NumPy ve SciPy ister), ardından `python3 tools/test_practice.py`. Sınama, sitenin kendi hesaplarını bağımsız hesaplanmış değerlerle karşılaştırır.
- Ham dosya ile kilitli dosya arasındaki her fark, beşinci aşamadaki sorgu kaydında (`[[query]]`) yazılı olmalıdır; sınama bunu da denetler.

### Yöntem notu eklemek

Her not `content/note_<ad>.toml` adlı ayrı bir dosyadır; dosya eklenince dizin sayfasına, aramaya ve ana sayfaya kendiliğinden girer. Zorunlu alanlar: `id`, `order`, `slug`, `domain`, `level`, `short`, `title`, `summary`, `outcomes` (her dilde üç öğrenme çıktısı) ve yedi bölüm: `why`, `concepts`, `example`, `mistakes`, `questions`, `sources` (en az üç kaynak), `related`.

- Bölümlerin içindeki blok türleri (`kind`): `defs` (tanım listesi), `table`, `list`, `kv`, `figure`, `precis`.
- Not 1.500 sözcük dolayında kalır; 1.650 sözcüğü geçerse `build.py` hata verir.
- Örnek bölümü KURGU-1 verisini kullanır; sayılar uygulama dosyasındaki yer tutucularla yazılır.
- Notlar taslaktır ve öğretim üyesi onayından geçmemiştir; her notun başında bu yazar. Onay düzeni başlayana kadar bu not kaldırılmaz.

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

Hepsi `site.toml` dosyasındadır. Metinlerde ad yazılmaz, `{name}` yer tutucusu kullanılır; ad değişince bütün sayfalar, logo ve paylaşım görselleri birlikte değişir. Ad değişirse Hakkında sayfasındaki kutu için aynı dosyadaki `[[name_part]]` bloklarını da güncelleyin. Kodda ve tarayıcı belleğindeki anahtarlarda sitenin adı geçmez; deponun adı ve `url` satırındaki adres addan bağımsızdır, ayrıca değiştirilir.

Logo üç parçadır: işaret, tek parça yazılan ad ve altında adın açılımı (`[expansion]`). Ad bölünmez, içinde büyük harf ya da ikinci bir renk kullanılmaz; açılım satırı adın nasıl okunacağını gösterir. Üst bilgi, alt bilgi ve paylaşım görselleri aynı kalıbı kullanır (`templates.lockup`, `tools/make_images.py`). Ad ya da açılım uzarsa üst bilginin telefonda tek sıraya sığdığını denetleyin; ölçüler `src/assets/css/site.css` içinde "Logo kalıbı" ve "Telefon" notlarının altındadır.

```
python3 tools/make_images.py
python3 build.py
```

`make_images.py` için bir kez `pip install pillow` gerekir. Bu adım atlanırsa `build.py` durur ve hatırlatır.

Katkı sayfasındaki öneri kanalı `site.toml` içindeki `[contact]` bölümünden açılır: `form_url` doluysa düğme o forma gider, `email` doluysa sayfada küçük bir form görünür ve öneri e-posta taslağı olarak açılır. İkisi de boşsa "hazırlanıyor" notu görünür.

### Yol haritasını güncellemek

`content/home.toml` içindeki `[[roadmap.row]]` bloklarında `phase` değerini değiştirin (1: yayında, 2: hazırlanıyor, 3: planlanıyor). Yayına giren bir bölümün sayfası varsa `page` satırı eklenir. Taslak olarak yayında olan bölümlerin adında "(taslak)" yazar.

### Yazdırma

Her sayfa kâğıda uygun biçimde basılır: menü ve düğmeler gizlenir, kapalı yanıtlar açılır, alt bilgi tek satırlık kaynak notuna iner. Araştırma planı ve bireysel gelişim planı A4 kâğıda tek sayfa olarak tasarlanmıştır; ad ve danışman satırları elle doldurulmak üzere boş basılır, siteye kişisel bilgi girilmez. Baskı kuralları `src/assets/css/site.css` içindeki `@media print` bloklarındadır.

### Yayın ve arama motorları

Site yayındadır: depo herkese açıktır ve Settings > Pages > Source alanında **GitHub Actions** seçilidir. `main` dalına gönderilen her değişiklik "Siteyi yayımla" iş akışıyla yayına girer; elle çalıştırmak için Actions > "Siteyi yayımla" > Run workflow.

Site arama motorlarına kapalıdır: her sayfada `noindex` etiketi vardır, arama motorları sayfaları sonuçlarında göstermez. Adresi bilen herkes siteyi açabilir, depo da herkese açıktır. Duyurmaya hazır olduğunuzda `site.toml` içinde `indexable = true` yapın. Depo bağlantısının alt bilgide görünmesi için `show_repo = true` yeterlidir.

Site her cihazda açık temayla açılır. Koyu tema yalnızca tema düğmesiyle açılır (geniş ekranda üst köşede, telefonda menünün içinde) ve o tarayıcıda hatırlanır.

### Kendi alan adına taşımak

Site bugün hesabın alan adının altındaki bir yolda yayımlanıyor (`besimagargun.com/klarak`). Kendi alan adına (aşağıda `ornek.org`) şu sırayla taşınır. Sıra önemlidir: `url` satırı alan adı bağlanmadan değişirse paylaşım önizlemeleri ve "sayfa bulunamadı" sayfası henüz açılmayan bir adresi gösterir.

1. **Alan adını doğrulayın** (önerilir; başka bir GitHub kullanıcısının bu alan adını kendi deposuna bağlamasını engeller). GitHub'da profil resmi > Settings > Pages > Add a domain. GitHub'ın gösterdiği TXT kaydını (`_github-pages-challenge-KULLANICI.ornek.org`) alan adı sağlayıcısının panelinde ekleyin, sonra Verify düğmesine basın. Bu kayıt sonradan silinmez.
2. **DNS kayıtlarını ekleyin** (alan adı sağlayıcısının panelinde):
   - Kök alan adı (`ornek.org`; çoğu panelde `@`) için dört A kaydı: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`.
   - İsterseniz IPv6 için dört AAAA kaydı: `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`.
   - `www` için bir CNAME kaydı: `KULLANICI.github.io` (deponun adı yazılmaz). Böylece `www.ornek.org` kendiliğinden `ornek.org` adresine yönlenir.
   - Sağlayıcının kendiliğinden eklediği park sayfası kayıtlarını silin. Değişikliğin yayılması 24 saate kadar sürebilir.
3. **Alan adını depoya bağlayın.** Bu depoda Settings > Pages > Custom domain alanına `ornek.org` yazın, Save düğmesine basın. GitHub DNS kayıtlarını denetler ve sertifikayı kendisi alır. Site GitHub Actions ile yayımlandığı için depoya `CNAME` dosyası eklemek gerekmez.
4. **Adresi değiştirin.** `site.toml` içinde `url = "https://ornek.org"` yazın, sonra aşağıdaki iki komutu çalıştırıp değişikliği `main` dalına gönderin. Paylaşım görsellerine adres yalnızca site kendi alan adındayken yazılır; görseller bu yüzden yeniden üretilir.

   ```
   python3 tools/make_images.py
   python3 build.py
   ```

5. **HTTPS'i zorunlu kılın.** Sertifika hazır olunca Settings > Pages altındaki Enforce HTTPS kutusunu işaretleyin (kutunun açılması 24 saate kadar sürebilir).
6. **Eski adresi denetleyin.** Alan adı bağlanınca GitHub eski adresi (`besimagargun.com/klarak/...`) yeni alan adına yönlendirir; deponun adını değiştirmek gerekmez. Bu davranış GitHub'ın belgesinde açıkça yazmaz, o yüzden eski bir bağlantıyı açıp yeni adrese gittiğini görün. Gitmiyorsa hesabın kendi sitesine (`besimagargun.com` deposu) eski yol için küçük bir yönlendirme sayfası eklenir.

Sayfalar arası bağlantılar görelidir; adres değişince içerikte başka bir dosyaya dokunmak gerekmez. Site haritası, paylaşım etiketleri, "sayfa bulunamadı" sayfası ve baskıdaki alt bilgi adresi `url` satırından alır.

Kaynak (Ocak 2027'de okundu): GitHub Docs, "Managing a custom domain for your GitHub Pages site" ve "Verifying your custom domain for GitHub Pages".

## Yazım kuralları

- Her metin iki dilde yazılır. Bir dil eksikse `build.py` hata verir.
- Uzun (U+2014) ve kısa (U+2013) tire kullanılmaz; aralıklarda `-` yazılır. `build.py` bunu da denetler.
- Bağlantılar birincil kaynağa, yani metni yayımlayan kurumun kendi sayfasına gider.
- Gerçek olmayan kişi, kurum, ders, etkinlik ya da yayın bilgisi eklenmez. Kişiler ve programlar hakkında yalnızca üniversitenin kamuya açık sayfalarında doğrulanan ya da ilgili kişinin onayladığı bilgi yazılır.
- Mevzuat bilgisinde bağlayıcı olan Resmî Gazete metnidir; sayfalarda bu açıkça yazar. Süre ve madde numarası içeren her bilgi kaynağıyla birlikte verilir; mevzuat değiştiğinde `content/ethics.toml` ve `content/journey.toml` gözden geçirilir.
- Metin içinde sözlük terimine `[metin](term:terim-id)`, başka bir sayfaya `[metin](page:sayfa#bölüm)` biçiminde bağlantı verilir; `build.py` hedefin var olduğunu denetler.
- Metin içi bağlantının adresinde parantez ya da kesme işareti varsa yüzde kodlamasıyla yazılır (`%28`, `%29`, `%27`); `build.py` bunu denetler.
- İngilizce metinlerde İngiliz yazımı kullanılır (`randomised`, `programme`, `centre`). Sözlükte Amerikan yazımı `aka_en` alanına eklenir; böylece arama iki yazımı da bulur. Özel adlar olduğu gibi kalır (`World Health Organization`).
- Yatay kayabilecek her çizelge `templates.scroll_box()` ile sarılır. Kutu yalnızca taştığında klavye durağı olur; bunu `site.js` ayarlar.
- Kurgusal öğretim malzemesi (KURGU-1) her sayfada kurgusal olduğu söylenerek verilir. Taslak içerik "taslak" etiketini taşır ve onaylanmış gibi sunulmaz.

## Denetimler

`build.py` her çalıştığında şunlara bakar: iki dilin eksiksiz olması, yinelenen terim ve adresler, `see` başvuruları, sayfa içi ve sayfalar arası bağlantılar, yinelenen `id` değerleri, yeterlilik etiketlerinin eksiksiz olması, uygulama dosyası ve yöntem notlarındaki yer tutucular, notların uzunluğu ve metinlerdeki anlatının veriyle tutarlılığı (ör. ara analizdeki p değerinin hangi sınırı geçtiği).

Yayın iş akışı siteyi üretmeden önce iki sınamayı çalıştırır: hesap çekirdeği (`node tools/test_calc.mjs`; uygulama dosyasındaki örneklem çizelgesini de hesaplayıcıyla karşılaştırır) ve uygulama dosyasının verisi ile analizleri (`python3 tools/test_practice.py`). Sınama ya da üretim başarısız olursa yeni sürüm yayına girmez, sitede önceki sürüm kalır.

Dış bağlantılar her pazartesi GitHub Actions ile denetlenir (`links.yml`). Kırık bir bağlantı bulunursa iş akışı kırmızıya döner; özetinde hangi adresin çalışmadığı, sunucunun yönlendirdiği son adres ve hata sayfasının başlığı yazar. Otomatik isteği geri çeviren siteler (403 gibi) uyarı olarak listelenir ve elle bakılır. Elle çalıştırmak için:

```
python3 build.py && python3 tools/check_links.py
```

## Gizlilik ve yazı tipleri

Site çerez kullanmaz, ziyaretçi izlemez ve üçüncü taraflardan dosya yüklemez. Araçlara, plana, denetim listesine ve yeterlilik haritasına yazılanlar yalnızca ziyaretçinin tarayıcısında (localStorage) saklanır; hiçbir yere gönderilmez ve her sayfadaki temizleme düğmesiyle silinir. Yazı tipleri (Newsreader, IBM Plex Sans, IBM Plex Mono) SIL Open Font License ile dağıtılır ve sitenin kendisinden sunulur; lisans metinleri `src/assets/fonts/` klasöründedir.
