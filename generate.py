import os
import asyncio
from dotenv import load_dotenv
from google import genai
from google.genai import types
# base64 kütüphanesine artık ihtiyacımız yok, çünkü veriyi çözmüyoruz.

# .env dosyasındaki ortam değişkenlerini yükle
load_dotenv()

# API anahtarını al
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    print("HATA: GEMINI_API_KEY ortam değişkeninde bulunamadı. .env dosyasını kontrol edin.")
    # API anahtarı olmadan Client oluşturmayı denemeyin
    exit()

# --- DÜZELTİLMİŞ FONKSİYON ---
# Fonksiyonun adını daha doğru olması için 'save_image_bytes' olarak değiştirdik.
# Artık Base64 ile ilgili bir işlem yapmıyoruz.
def save_image_bytes(image_bytes: bytes, filename: str):
    """
    API'den gelen ham (raw) byte verisini doğrudan bir dosyaya kaydeder.
    """
    try:
        # Gelen veri 'bytes' tipinde ve zaten GÖRSELİN KENDİSİ.
        # 'wb' (write-binary) modu ile dosyayı açıp byte'ları doğrudan yazıyoruz.
        with open(filename, "wb") as f:
            f.write(image_bytes)
        print(f"✅ Görüntü başarıyla '{filename}' olarak kaydedildi.")
        
    except Exception as e:
        # Hata aldığımızda bize hangi tipte veri geldiğini yazdıralım
        data_type = type(image_bytes)
        print(f"❌ HATA: Görüntü kaydederken hata oluştu: {e}. Geldiği Tip: {data_type}.")


async def generate_macaron_guide():
    print("--- Macaron Tarifi ve Görüntü Oluşturma Başladı ---")
    
    try:
        # Client oluşturuluyor
        client = genai.Client(api_key=API_KEY)
        
        print("Model ile bağlantı kuruluyor... (Bu işlem biraz sürebilir)")
        
        # API Çağrısı
        response = client.models.generate_content(
            # MODEL GÜNCELLEMESİ: 'nano-banana' olarak da bilinen en yeni modeli kullanıyoruz
            model="gemini-2.0-flash-preview-image-generation", 
            contents=(
                "A hyper-realistic, high-quality, full-body studio photograph of a tall, fit man, around 25 years old."

                "Outfit details:"
                "The man is wearing a plain RED shirt,"
                "classic blue DENIM jeans,"
                "clean BROWN boot,"
                "and a stylish BROWN leather jacket."

                "The man is standing still, facing forward."
                "The background is a solid, neutral gray, focusing all attention on the clothes."
                "Aspect ratio 1:1."
            ),
            config=types.GenerateContentConfig(
                # En önemli kısım: Hem metin hem görsel çıktı istiyoruz
                response_modalities=["TEXT", "IMAGE"] 
            ),
        )
        
        # Yanıtı İşleme
        print("\n--- Model Yanıtı ---")
        image_count = 0
        
        # Yanıt içindeki tüm parçaları döngüye al
        for part in response.candidates[0].content.parts:
            # Metin çıktılarını yazdır
            if part.text:
                print(part.text)
                
            # Gömülü (Inline) görsel verisini yakala
            elif part.inline_data:
                image_count += 1
                
                # --- DÜZELTİLMİŞ KISIM ---
                # 'base64_data' yerine 'image_bytes' olarak yeniden adlandırdık.
                # Bu, Base64 metni DEĞİL, ham görüntü byte'larıdır.
                image_bytes = part.inline_data.data 
                mime_type = part.inline_data.mime_type # örn: image/png veya image/jpeg
                
                # Dosya uzantısını mime türünden al
                if 'png' in mime_type:
                    ext = "png"
                elif 'jpeg' in mime_type or 'jpg' in mime_type:
                    ext = "jpeg"
                else:
                    ext = "bin" # Bilinmeyen türse .bin kaydet
                
                # Dosya adını oluştur
                filename = f"stil_v2_{image_count}.{ext}"
                
                # Görüntüyü kaydetmek için YENİ ve DÜZELTİLMİŞ fonksiyonu çağır
                save_image_bytes(image_bytes, filename)
        
        if image_count == 0:
            print("\n❌ UYARI: Model, görsel verisi döndüremedi. (Sadece metin gelmiş olabilir.)")

    except Exception as e:
        print(f"\n❌ API Çağrısı Sırasında Genel Hata Oluştu:")
        print(f"Hata Detayı: {e}")
        
if __name__ == "__main__":
    # Async fonksiyonu çalıştırmak için
    asyncio.run(generate_macaron_guide())