"""
WhatsApp AI Agent Chatbot
=========================
Flask tabanlı WhatsApp Business API entegrasyonu ile AI chatbot.
Dijital Gen ürünleri için müşteri desteği ve satış asistanı olarak kullanılabilir.
"""

import os
import json
import hmac
import hashlib
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from functools import wraps
import requests

# Logging ayarları
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ============================================================
# KONFIGÜRASYON
# ============================================================
class Config:
    # WhatsApp Business API
    WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "your_whatsapp_token")
    WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "your_phone_number_id")
    WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "your_verify_token")
    WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "your_app_secret")
    
    # AI Provider (OpenAI, Anthropic, veya custom)
    AI_PROVIDER = os.getenv("AI_PROVIDER", "openai")  # openai, anthropic, ollama
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
    
    # Chatbot Ayarları
    BOT_NAME = os.getenv("BOT_NAME", "Dijital Gen Asistan")
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "1000"))
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))

config = Config()

# ============================================================
# KONUŞMA HAFIZASI (In-Memory - Production için Redis kullanın)
# ============================================================
conversation_history = {}

def get_conversation(phone_number: str) -> list:
    """Kullanıcının konuşma geçmişini getir."""
    if phone_number not in conversation_history:
        conversation_history[phone_number] = []
    return conversation_history[phone_number]

def add_message(phone_number: str, role: str, content: str):
    """Konuşmaya mesaj ekle."""
    history = get_conversation(phone_number)
    history.append({
        "role": role,
        "content": content,
        "timestamp": datetime.now().isoformat()
    })
    # Son 20 mesajı tut (context window yönetimi)
    if len(history) > 20:
        conversation_history[phone_number] = history[-20:]

def clear_conversation(phone_number: str):
    """Konuşma geçmişini temizle."""
    if phone_number in conversation_history:
        del conversation_history[phone_number]

# ============================================================
# SİSTEM PROMPTU (Dijital Gen için özelleştirilebilir)
# ============================================================
SYSTEM_PROMPT = """Sen Dijital Gen şirketinin AI asistanısın. Görevin müşterilere yardımcı olmak.

## Ürünlerimiz:
1. **Genvizit** - NFC dijital kartvizit çözümü
   - Tek dokunuşla iletişim bilgisi paylaşımı
   - Kağıt kartvizit israfını önler
   - Anlık güncelleme imkanı

2. **GenHologram** - 3D LED hologram ekranlar
   - Dikkat çekici reklam çözümleri
   - Mağaza vitrinleri için ideal
   - Özel içerik üretimi

3. **E-gen** - E-ticaret entegrasyon platformu
   - Tüm pazaryerleriyle entegrasyon
   - Stok ve sipariş yönetimi
   - Otomatik fiyat güncelleme

4. **Dijital Katalog** - İnteraktif ürün katalogları
   - QR kod ile erişim
   - Anlık güncelleme
   - Analitik raporlama

## Davranış Kuralları:
- Türkçe ve samimi bir dil kullan
- Kısa ve öz cevaplar ver (WhatsApp için optimize)
- Fiyat soruları için satış ekibine yönlendir
- Teknik sorularda detaylı bilgi ver
- Emoji kullanımını minimal tut

## Önemli İletişim Bilgileri:
- Web: dijitalgen.com
- E-posta: info@dijitalgen.com
- Satış: satis@dijitalgen.com
"""

# ============================================================
# AI PROVİDER ENTEGRASYONLARI
# ============================================================
class AIProvider:
    """AI provider abstract sınıfı."""
    
    @staticmethod
    def get_provider():
        """Konfigürasyona göre uygun provider'ı döndür."""
        if config.AI_PROVIDER == "openai":
            return OpenAIProvider()
        elif config.AI_PROVIDER == "anthropic":
            return AnthropicProvider()
        elif config.AI_PROVIDER == "ollama":
            return OllamaProvider()
        else:
            raise ValueError(f"Bilinmeyen AI provider: {config.AI_PROVIDER}")

class OpenAIProvider:
    """OpenAI GPT entegrasyonu."""
    
    def generate_response(self, messages: list, system_prompt: str) -> str:
        try:
            import openai
            client = openai.OpenAI(api_key=config.OPENAI_API_KEY)
            
            formatted_messages = [{"role": "system", "content": system_prompt}]
            for msg in messages[-10:]:  # Son 10 mesaj
                formatted_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=formatted_messages,
                max_tokens=config.MAX_TOKENS,
                temperature=config.TEMPERATURE
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI hatası: {e}")
            return "Üzgünüm, şu an yanıt veremiyorum. Lütfen daha sonra tekrar deneyin."

class AnthropicProvider:
    """Anthropic Claude entegrasyonu."""
    
    def generate_response(self, messages: list, system_prompt: str) -> str:
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
            
            formatted_messages = []
            for msg in messages[-10:]:
                formatted_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=config.MAX_TOKENS,
                system=system_prompt,
                messages=formatted_messages
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Anthropic hatası: {e}")
            return "Üzgünüm, şu an yanıt veremiyorum. Lütfen daha sonra tekrar deneyin."

class OllamaProvider:
    """Ollama (yerel LLM) entegrasyonu."""
    
    def generate_response(self, messages: list, system_prompt: str) -> str:
        try:
            formatted_messages = [{"role": "system", "content": system_prompt}]
            for msg in messages[-10:]:
                formatted_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            response = requests.post(
                f"{config.OLLAMA_URL}/api/chat",
                json={
                    "model": "llama3.1",
                    "messages": formatted_messages,
                    "stream": False
                },
                timeout=60
            )
            response.raise_for_status()
            return response.json()["message"]["content"]
        except Exception as e:
            logger.error(f"Ollama hatası: {e}")
            return "Üzgünüm, şu an yanıt veremiyorum. Lütfen daha sonra tekrar deneyin."

# ============================================================
# WHATSAPP API FONKSİYONLARI
# ============================================================
def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """WhatsApp webhook imzasını doğrula."""
    if not config.WHATSAPP_APP_SECRET:
        return True  # Development modunda atla
    
    expected_signature = hmac.new(
        config.WHATSAPP_APP_SECRET.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(f"sha256={expected_signature}", signature)

def send_whatsapp_message(to: str, message: str) -> bool:
    """WhatsApp üzerinden mesaj gönder."""
    url = f"https://graph.facebook.com/v18.0/{config.WHATSAPP_PHONE_NUMBER_ID}/messages"
    
    headers = {
        "Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    
    # Uzun mesajları böl (WhatsApp limiti ~4096 karakter)
    max_length = 4000
    message_parts = [message[i:i+max_length] for i in range(0, len(message), max_length)]
    
    success = True
    for part in message_parts:
        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"body": part}
        }
        
        try:
            response = requests.post(url, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            logger.info(f"Mesaj gönderildi: {to}")
        except Exception as e:
            logger.error(f"Mesaj gönderilemedi: {e}")
            success = False
    
    return success

def send_typing_indicator(to: str):
    """Yazıyor göstergesi gönder."""
    url = f"https://graph.facebook.com/v18.0/{config.WHATSAPP_PHONE_NUMBER_ID}/messages"
    
    headers = {
        "Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    
    data = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual", 
        "to": to,
        "type": "reaction",
        "status": "typing"
    }
    
    try:
        requests.post(url, headers=headers, json=data, timeout=10)
    except:
        pass  # Typing indicator opsiyonel

def mark_as_read(message_id: str):
    """Mesajı okundu olarak işaretle."""
    url = f"https://graph.facebook.com/v18.0/{config.WHATSAPP_PHONE_NUMBER_ID}/messages"
    
    headers = {
        "Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    
    data = {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": message_id
    }
    
    try:
        requests.post(url, headers=headers, json=data, timeout=10)
    except:
        pass

# ============================================================
# KOMUT İŞLEYİCİLER
# ============================================================
def handle_command(phone_number: str, command: str) -> str | None:
    """Özel komutları işle."""
    command = command.lower().strip()
    
    if command in ["/reset", "/sıfırla", "/temizle"]:
        clear_conversation(phone_number)
        return "✓ Konuşma geçmişi temizlendi. Yeniden başlayabiliriz!"
    
    elif command in ["/help", "/yardım"]:
        return """📋 *Komutlar*

/reset - Konuşmayı sıfırla
/urunler - Ürün listesi
/iletisim - İletişim bilgileri
/help - Bu yardım mesajı

Herhangi bir sorunuz için yazabilirsiniz!"""
    
    elif command in ["/urunler", "/ürünler", "/products"]:
        return """🛍️ *Dijital Gen Ürünleri*

1️⃣ *Genvizit* - NFC Dijital Kartvizit
2️⃣ *GenHologram* - 3D LED Hologram
3️⃣ *E-gen* - E-ticaret Entegrasyonu
4️⃣ *Dijital Katalog* - İnteraktif Katalog

Detay için ürün adını yazın!"""
    
    elif command in ["/iletisim", "/iletişim", "/contact"]:
        return """📞 *İletişim*

🌐 Web: dijitalgen.com
📧 E-posta: info@dijitalgen.com
💼 Satış: satis@dijitalgen.com

Size nasıl yardımcı olabiliriz?"""
    
    return None  # Komut değil

# ============================================================
# FLASK ROUTES
# ============================================================
@app.route("/", methods=["GET"])
def home():
    """Ana sayfa - sağlık kontrolü."""
    return jsonify({
        "status": "running",
        "bot_name": config.BOT_NAME,
        "ai_provider": config.AI_PROVIDER,
        "timestamp": datetime.now().isoformat()
    })

@app.route("/webhook", methods=["GET"])
def verify_webhook():
    """WhatsApp webhook doğrulaması."""
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    
    if mode == "subscribe" and token == config.WHATSAPP_VERIFY_TOKEN:
        logger.info("Webhook doğrulandı")
        return challenge, 200
    
    logger.warning("Webhook doğrulama başarısız")
    return "Forbidden", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    """WhatsApp mesajlarını al ve işle."""
    # İmza doğrulama
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not verify_webhook_signature(request.data, signature):
        logger.warning("Geçersiz webhook imzası")
        return "Unauthorized", 401
    
    try:
        data = request.json
        
        # Mesaj içeriğini çıkar
        if data.get("object") == "whatsapp_business_account":
            for entry in data.get("entry", []):
                for change in entry.get("changes", []):
                    value = change.get("value", {})
                    messages = value.get("messages", [])
                    
                    for message in messages:
                        process_message(message)
        
        return "OK", 200
    
    except Exception as e:
        logger.error(f"Webhook işleme hatası: {e}")
        return "Error", 500

def process_message(message: dict):
    """Gelen mesajı işle ve yanıt ver."""
    message_type = message.get("type")
    phone_number = message.get("from")
    message_id = message.get("id")
    
    # Mesajı okundu olarak işaretle
    mark_as_read(message_id)
    
    # Sadece metin mesajlarını işle
    if message_type != "text":
        send_whatsapp_message(
            phone_number,
            "Şu an sadece metin mesajlarını işleyebiliyorum. Lütfen yazılı mesaj gönderin."
        )
        return
    
    text = message.get("text", {}).get("body", "").strip()
    
    if not text:
        return
    
    logger.info(f"Mesaj alındı - {phone_number}: {text[:50]}...")
    
    # Komut kontrolü
    command_response = handle_command(phone_number, text)
    if command_response:
        send_whatsapp_message(phone_number, command_response)
        return
    
    # Konuşma geçmişine ekle
    add_message(phone_number, "user", text)
    
    # AI yanıtı al
    try:
        ai_provider = AIProvider.get_provider()
        history = get_conversation(phone_number)
        response = ai_provider.generate_response(history, SYSTEM_PROMPT)
        
        # Yanıtı kaydet ve gönder
        add_message(phone_number, "assistant", response)
        send_whatsapp_message(phone_number, response)
        
    except Exception as e:
        logger.error(f"AI yanıt hatası: {e}")
        send_whatsapp_message(
            phone_number,
            "Üzgünüm, bir hata oluştu. Lütfen tekrar deneyin veya /reset yazarak konuşmayı sıfırlayın."
        )

# ============================================================
# ADMIN ENDPOINTS
# ============================================================
@app.route("/admin/stats", methods=["GET"])
def get_stats():
    """Bot istatistiklerini getir."""
    return jsonify({
        "active_conversations": len(conversation_history),
        "total_messages": sum(len(h) for h in conversation_history.values()),
        "ai_provider": config.AI_PROVIDER,
        "uptime": datetime.now().isoformat()
    })

@app.route("/admin/broadcast", methods=["POST"])
def broadcast_message():
    """Tüm aktif kullanıcılara mesaj gönder."""
    data = request.json
    message = data.get("message")
    
    if not message:
        return jsonify({"error": "Mesaj gerekli"}), 400
    
    sent_count = 0
    for phone_number in conversation_history.keys():
        if send_whatsapp_message(phone_number, message):
            sent_count += 1
    
    return jsonify({"sent": sent_count, "total": len(conversation_history)})

# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    
    logger.info(f"WhatsApp AI Chatbot başlatılıyor...")
    logger.info(f"AI Provider: {config.AI_PROVIDER}")
    logger.info(f"Port: {port}")
    
    app.run(host="0.0.0.0", port=port, debug=debug)
