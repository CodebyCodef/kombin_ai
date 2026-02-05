// server.js (Düzeltilmiş ve Görüntü Üretimine Odaklanmış Versiyon)

const express = require('express');
require('dotenv').config();

// Doğru SDK Kullanımı: google-genai
const { GoogleGenAI } = require('@google/genai');
const ai = new GoogleGenAI(process.env.GEMINI_API_KEY);

const app = express();
const PORT = process.env.PORT || 3000;

// BÜYÜK Base64 yüklerini desteklemek için limit 50MB
app.use(express.json({ limit: '50mb' }));
app.use(express.urlencoded({ limit: '50mb' , extended: true }));

app.get('/', (req, res) => {
    res.send('Virtual Try-On API Backend is running!');
});

// Sanal Deneme Rotası (IMAGE GENERATION'a odaklandı)
app.post('/api/try-on', async (req, res) => {
    try {
        let { faceImageBase64, garments, bodyData } = req.body;
        
        // Bu Base64 verilerini görsel çıktı modeline doğrudan YÜKLEYEMEZSİNİZ. 
        // Görüntü üretim modeli (Imagen), yalnızca metin ister.
        
        // KRİTİK DÜZELTME: Base64 Temizliği
        // Yüz resmi, sadece istemi geliştirmek için metne çevrilecek (örnek amaçlı)
        if (faceImageBase64 && faceImageBase64.startsWith('data:')) {
             faceImageBase64 = faceImageBase64.split(',')[1];
        }
        
        // Kıyafet tiplerini Prompt içine eklemek için metin oluşturma
        const garmentTypesText = garments.map(g => `- ${g.type}`).join(', ');
        const garmentDescriptions = garments.map(g => g.type).join(' and ');


        // 1. Gerekli verilerin kontrolü
        if (!faceImageBase64 || !garments || garments.length === 0 || !bodyData) {
            return res.status(400).json({ error: 'Eksik parametreler.' });
        }

        // 2. Görüntü Oluşturma Prompt'u
        // Not: Yüz ve kıyafet görsellerini doğrudan göndermediğiniz için, 
        // Prompt'unuzun çok açıklayıcı olması gerekir. 
        // Gerçek 'Face-Swap' ve 'Görsel Giydirme' için farklı API'ler gerekebilir.
        const prompt = `
            Gerçekçi bir fotoğraf, bir modelin yüzü: [Yüz resmi Base64'ten alınacak bir detay - BU DESTEKLENMEZ].
            Modelin giydikleri: ${garmentDescriptions}.
            Modelin vücut tipi: Boy ${bodyData.height} cm, Kilo ${bodyData.weight} kg. ${bodyData.gender} cinsiyet, ${bodyData.size} beden.
            Stil: Stüdyo fotoğrafçılığı, netlik ve gerçekçi drapaj (kumaş kıvrımları).
            Giysiler gerçekçi bir şekilde modelin üzerinde olmalıdır.
        `;

        // 3. Görüntü Oluşturma API Çağrısı (generateImages)
        // Imagen (3.0) gibi bir model kullanılır. Bu model, yalnızca metin istemi alır.
        const response = await ai.models.generateImages({
            model: 'gemini-2.0-flash-preview-image-generation', // VEYA 'gemini-2.5-flash-image'
            prompt: prompt.trim(),
            config: {
                numberOfImages: 1,
                aspectRatio: '1:1'
                // Diğer config ayarları...
            }
        });
        
        // HATA KONTROLÜ
        const image = response.generatedImages?.[0];

        if (!image || !image.image.imageBytes) {
            console.error('Görüntü oluşturma başarısız oldu:', JSON.stringify(response));
            return res.status(500).json({ 
                success: false, 
                error: 'Görüntü oluşturma başarısız oldu. Model geçerli bir sonuç döndüremedi.'
            });
        }

        // 4. Sonuç görselini alıp istemciye gönderme
        const generatedImageBase64 = image.image.imageBytes;
        const generatedImageMimeType = image.image.mimeType || 'image/png'; // Varsayılan MIME
        
        // Görüntü başarıyla Base64 olarak geri döndürülür
        res.json({
            success: true,
            image_base64: generatedImageBase64,
            image_mime_type: generatedImageMimeType,
            message: 'Sanal deneme görseli başarıyla oluşturuldu.'
        });

    } catch (error) {
        console.error('API hatası:', error.message);
        res.status(500).json({ 
            success: false, 
            error: 'Sanal deneme sırasında bir hata oluştu.', 
            details: error.message 
        });
    }
});

app.listen(PORT, () => {
    console.log(`Server running on port ${PORT}`);
});