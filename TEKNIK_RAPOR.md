# 📄 Kombin AI - Sanal Deneme Kabini (Virtual Try-On) Teknik Raporu

**Hazırlayan:** [Adınız Soyadınız]  
**Ders:** Seçmeli Tasarım  
**Tarih:** 15.01.2026

---

## 1. 🎯 Proje Özeti ve Amaç
Bu proje, kullanıcıların kendi fotoğrafları üzerinde beğendikleri kıyafetleri sanal olarak deneyebilmelerini sağlayan yapay zeka tabanlı bir **Virtual Try-On (Sanal Deneme)** sistemidir. Amaç, e-ticaret sitelerinde yaşanan "üzerimde nasıl durur?" sorusunu çözmek, iade oranlarını düşürmek ve kullanıcı deneyimini artırmaktır.

Sistem, kullanıcının **Ön (Front)**, **Yan (Side)** ve **Arka (Back)** profillerinden çekilmiş fotoğraflarını alarak, seçilen kıyafetleri (Gömlek, Pantolon, Aksesuar) bu fotoğraflar üzerine gerçekçi bir şekilde giydirir (Image Inpainting & Generative AI).

---

## 2. 🏗️ Sistem Mimarisi

Proje, modern **Client-Server** mimarisi üzerine inşa edilmiştir.

### 2.1. Teknoloji Yığını (Tech Stack)
*   **Backend:** Python 3.x, Flask (Web Framework), Waitress (Production WSGI Server).
*   **Yapay Zeka (Core):** Google Gemini 2.5 Flash (Multimodal Model - Vision & Text).
*   **Görüntü İşleme:** PIL (Python Imaging Library), Rembg (Background Removal - U²-Net).
*   **Frontend:** HTML5, CSS3, JavaScript (Vanilla), Asenkron Fetch API.
*   **Veri İletişimi:** REST API, JSON, Base64 Image Encoding.

### 2.2. Veri Akış Şeması
1.  **Input:** Kullanıcı Web/Mobil arayüzünden fotoğraf ve kıyafet yükler.
2.  **Preprocessing:** Frontend görüntüleri Base64'e çevirir, Backend `rembg` ile kıyafetlerin arka planını temizler (Noise reduction).
3.  **Prompt Engineering:** Backend, görüntülerle birlikte modele özel hazırlanmış "System Instructions" gönderir.
4.  **AI Generation:** Gemini 2.5 Flash, her açı için (Front/Side/Back) paralel olarak görüntüyü işler.
5.  **Post-Processing:** Çıktı görüntüleri sıkıştırılır (JPEG Optimization) ve frontend'e iletilir.

---

## 3. 🧠 Yapay Zeka Entegrasyonu ve Prompt Mühendisliği

Projenin en kritik ve teknik kısmı, Genel Amaçlı (General Purpose) bir model olan Gemini 2.5 Flash'ı, özel bir **Image Editing** motoruna dönüştürmektir. Bu, ileri düzey **Prompt Engineering** teknikleri ile sağlanmıştır.

### 3.1. Neden Gemini 2.5 Flash?
İlk denemelerde `gemini-2.5-flash-image` (Sadece görsel üretim) modeli test edildi ancak bu modelin "orijinal kişiyi korumadığı" ve yeni sanal insanlar ürettiği tespit edildi. Bu nedenle, hem metin (instruction) hem de görsel (input) anlayabilen ve **Editing** yeteneği daha yüksek olan `gemini-2.5-flash` modeline geçildi.

### 3.2. Geliştirilen Özel Algoritmalar (Prompt Strategies)

Modelin halüsinasyon görmesini (yeni insan yaratması) ve renk hatalarını önlemek için şu stratejiler geliştirilmiştir:

#### A. Kişi Koruma Protokolü (Person Preservation)
Modelin yeni bir manken oluşturmasını engellemek için **"Base Image Emphasis"** tekniği kullanıldı.
*   **Teknik:** Prompt içinde "Bu bir referans değildir, bu GERÇEK KİŞİDİR" vurgusu yapıldı.
*   **Validasyon:** Çıktı üretilmeden önce modelden "Yüz değişti mi? Cevap Evet ise işlemi iptal et" şeklinde Self-Correction (Kendi kendini düzeltme) mekanizması kuruldu.

#### B. Anti-Leakage (Renk Sızması Önleme)
Arka görünümde (Back View) modelin, referans kıyafeti (Örn: Bej gömlek) unutup orijinal kıyafetin rengini (Örn: Siyah tişört) kopyaladığı (Color Bleeding) tespit edildi.
*   **Çözüm:** `view_name == 'back'` durumunda prompt'a dinamik olarak **"IGNORE DARK PIXELS"** (Koyu pikselleri görmezden gel) komutu enjekte edildi.
*   **Kod Mantığı:**
    ```python
    if view_name == 'back':
        prompt += "⚠️ BACK VIEW WARNING: Original colors are misleading. Use reference ONLY!"
    ```

#### C. Pattern & Texture Preservation (Desen Koruma)
Ön görünümde modelin ekose (plaid) desenler yerine rastgele kareler uydurduğu görüldü.
*   **Çözüm:** **"COPY PATTERN SCALE"** (Desen ölçeğini kopyala) komutu ile modelin yaratıcılığı (temperature=0.4) kısıtlanıp, taklit yeteneği artırıldı.

#### D. Semantic Mapping (Anlamsal Eşleştirme)
API'den gelen `lower_body` terimi model için belirsizdi. Kod seviyesinde bu terimler **`PANTS/TROUSERS`** olarak değiştirilerek modelin "Pantolon giydirme" emrini kesin olarak alması sağlandı.

---

## 4. 🖼️ Görüntü İşleme ve Optimizasyon

### 4.1. Preprocessing (Ön İşleme)
Kullanıcının yüklediği kıyafet görselleri ham haliyle modele verilmez.
*   `Rembg` kütüphanesi (U²-Net neural network) kullanılarak kıyafetin arka planı temizlenir.
*   Bu sayede model, "kıyafetin nerede bittiğini" ve "yakasının nerede başladığını" net olarak anlar.

### 4.2. Mobil Optimizasyon (Compression)
Mobil cihazlarda veri kullanımını azaltmak için:
*   Çıktı görselleri **PNG yerine JPEG** formatına dönüştürüldü.
*   Görsel kalitesi %70'e ayarlandı (İnsan gözü fark etmezken dosya boyutu %80 küçüldü).
*   Maksimum boyut (Max-width) 1024px ile sınırlandı.

---

## 5. 🚀 Karşılaşılan Zorluklar ve Çözümler Tablosu

| Karşılaşılan Sorun | Teknik Analiz | Uygulanan Çözüm |
| :--- | :--- | :--- |
| **Identity Shift:** Modelin kullanıcıyı başka birine benzetmesi. | Generative modelin "tamamlama" eğilimi. | Temperature 0.1'e düşürüldü, "Image Editing" prompt yapısına geçildi. |
| **Color Leakage:** Siyah tişörtün yerine gelen gömleğin de siyah olması. | Modelin input görüntüsündeki pixel ağırlığından etkilenmesi. | "Toxic Color" kuralı eklendi. Orijinal renklerin "zehirli" olduğu ve silinmesi gerektiği belirtildi. |
| **Inconsistency:** Ön, yan ve arka görüntüde farklı kıyafetler oluşması. | Her view'ın bağımsız process edilmesi. | Prompt'a "Consistency Check" eklendi. (Tüm açılar aynı renk olmalı kuralı). |
| **Aksesuar Kaybı:** Gözlük vb. aksesuarların eklenmemesi. | Modelin aksesuarları opsiyonel sanması. | "MANDATORY IF PROVIDED" flag'i ile aksesuarlar zorunlu hale getirildi. |

---

## 6. 🏁 Sonuç

Bu proje ile, pahalı ve eğitimi zor olan GAN (Generative Adversarial Networks) veya özelleşmiş Diffusion modelleri (Stable Diffusion with ControlNet) yerine, **Prompt Engineering** ve **Sistem Mimarisi** optimizasyonları ile genel amaçlı bir LLM'in (Gemini) başarılı bir "Virtual Try-On" motoruna dönüştürülebileceği kanıtlanmıştır.

Geliştirilen sistem:
1.  Kullanıcının kimliğini korur.
2.  Kıyafet desen ve renklerini doğru aktarır.
3.  Tüm açılardan (360 derece hissi) tutarlı sonuç üretir.
4.  Mobil ve Web uyumlu, optimize edilmiş bir mimaride çalışır.

---
