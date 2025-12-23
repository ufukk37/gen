# 🤖 WhatsApp AI Agent Chatbot

WhatsApp Business API ile entegre çalışan, yapay zeka destekli müşteri hizmetleri chatbotu.

## ✨ Özellikler

- **Çoklu AI Provider Desteği**: OpenAI (GPT-4), Anthropic (Claude), Ollama (yerel LLM)
- **Konuşma Hafızası**: Kullanıcı bazlı sohbet geçmişi
- **Özel Komutlar**: /reset, /help, /urunler, /iletisim
- **Kolay Deployment**: Docker & Docker Compose desteği
- **Production Ready**: Gunicorn, Redis, Nginx entegrasyonu
- **Dijital Gen Ürünleri İçin Optimize**: Önceden yapılandırılmış sistem promptu

## 📋 Gereksinimler

- Python 3.10+
- WhatsApp Business API erişimi
- AI Provider API anahtarı (OpenAI/Anthropic) veya Ollama

## 🚀 Hızlı Başlangıç

### 1. Projeyi İndirin

```bash
git clone https://github.com/your-repo/whatsapp-ai-chatbot.git
cd whatsapp-ai-chatbot
```

### 2. Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

### 3. Environment Değişkenlerini Ayarlayın

```bash
cp .env.example .env
# .env dosyasını düzenleyin
```

### 4. Uygulamayı Başlatın

```bash
python app.py
```

## ⚙️ WhatsApp Business API Kurulumu

### Adım 1: Meta Business Suite
1. [Meta for Developers](https://developers.facebook.com/) sitesine gidin
2. Yeni bir uygulama oluşturun (Business türünde)
3. WhatsApp ürününü ekleyin

### Adım 2: Telefon Numarası
1. WhatsApp > Getting Started bölümüne gidin
2. Test telefon numaranızı ekleyin
3. **Phone Number ID**'yi not alın

### Adım 3: Access Token
1. Geçici token alın veya kalıcı token oluşturun
2. Token'ı `WHATSAPP_TOKEN` olarak kaydedin

### Adım 4: Webhook Ayarları
1. WhatsApp > Configuration > Webhook
2. Callback URL: `https://your-domain.com/webhook`
3. Verify Token: `.env`'deki `WHATSAPP_VERIFY_TOKEN` ile aynı olmalı
4. Webhook fields: `messages` seçin

## 🐳 Docker ile Deployment

### Basit Kurulum

```bash
docker-compose up -d
```

### Yerel LLM ile (Ollama)

```bash
docker-compose --profile local-llm up -d
# Ollama modeli yükleyin
docker exec -it whatsapp-ollama ollama pull llama3.1
```

### Production Kurulum

```bash
docker-compose --profile production up -d
```

## 📁 Proje Yapısı

```
whatsapp-ai-chatbot/
├── app.py              # Ana uygulama
├── requirements.txt    # Python bağımlılıkları
├── Dockerfile          # Docker imajı
├── docker-compose.yml  # Docker Compose
├── .env.example        # Örnek environment değişkenleri
├── nginx.conf          # Nginx yapılandırması (opsiyonel)
└── README.md           # Bu dosya
```

## 🔧 Yapılandırma

### AI Provider Seçimi

`.env` dosyasında `AI_PROVIDER` değişkenini ayarlayın:

```bash
# OpenAI GPT-4
AI_PROVIDER=openai
OPENAI_API_KEY=sk-...

# Anthropic Claude
AI_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...

# Ollama (yerel)
AI_PROVIDER=ollama
OLLAMA_URL=http://localhost:11434
```

### Sistem Promptunu Özelleştirme

`app.py` içindeki `SYSTEM_PROMPT` değişkenini düzenleyin:

```python
SYSTEM_PROMPT = """Sen [Şirket Adı] AI asistanısın...
"""
```

## 📡 API Endpoints

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/` | GET | Sağlık kontrolü |
| `/webhook` | GET | WhatsApp doğrulaması |
| `/webhook` | POST | Mesaj alımı |
| `/admin/stats` | GET | Bot istatistikleri |
| `/admin/broadcast` | POST | Toplu mesaj |

## 💬 Bot Komutları

| Komut | Açıklama |
|-------|----------|
| `/reset` | Konuşmayı sıfırla |
| `/help` | Yardım menüsü |
| `/urunler` | Ürün listesi |
| `/iletisim` | İletişim bilgileri |

## 🔒 Güvenlik

- Webhook imza doğrulaması (HMAC-SHA256)
- Rate limiting (production için önerilir)
- Environment değişkenleri ile gizli bilgi yönetimi

## 📊 n8n Entegrasyonu

n8n ile otomasyonlar ekleyebilirsiniz:

```json
{
  "nodes": [
    {
      "name": "WhatsApp Webhook",
      "type": "n8n-nodes-base.webhook",
      "parameters": {
        "path": "whatsapp-hook",
        "method": "POST"
      }
    },
    {
      "name": "Forward to Chatbot",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "url": "http://localhost:5000/webhook",
        "method": "POST"
      }
    }
  ]
}
```

## 🌐 Cloud Deployment

### Railway

```bash
railway login
railway init
railway up
```

### Render

1. GitHub repo'nuzu bağlayın
2. Environment değişkenlerini ekleyin
3. Deploy

### DigitalOcean App Platform

1. GitHub repo'nuzu bağlayın
2. Dockerfile'ı seçin
3. Environment değişkenlerini ekleyin

## 🐛 Sorun Giderme

### Webhook Doğrulama Hatası
- `WHATSAPP_VERIFY_TOKEN` değerlerinin eşleştiğinden emin olun
- URL'nin HTTPS olduğunu kontrol edin

### Mesaj Gönderilemiyor
- `WHATSAPP_TOKEN`'ın geçerli olduğunu kontrol edin
- Phone Number ID'nin doğru olduğunu doğrulayın

### AI Yanıt Vermiyor
- API anahtarlarını kontrol edin
- Rate limit'lere dikkat edin

## 📝 Lisans

MIT License

## 🤝 Katkıda Bulunma

1. Fork yapın
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Commit yapın (`git commit -m 'Add amazing feature'`)
4. Push yapın (`git push origin feature/amazing-feature`)
5. Pull Request açın

---

**Dijital Gen** için geliştirilmiştir 💙
