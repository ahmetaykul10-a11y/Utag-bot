import telebot
import json
import os
import time

TOKEN '8872771355:AAEkyCzgz8nWiMh5UX1WNdYZuBbgl3WJtN'
bot = telebot.TeleBot(TOKEN)
DB_FILE = 'grup_uyeleri.json'
aktif_etiketlemeler = []

# --- VERİTABANI İŞLEMLERİ (UTF-8 Korumalı) ---
def veritabani_yukle():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def veritabani_kaydet(db):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False)

# --- YÖNETİCİ KONTROLÜ ---
def admin_mi(chat_id, user_id):
    try:
        uye = bot.get_chat_member(chat_id, user_id)
        return uye.status in ['administrator', 'creator']
    except:
        return False

# --- 1. ETİKETLEME KOMUTU (/utag veya /all) ---
@bot.message_handler(commands=['utag', 'all'])
def etiketlemeyi_baslat(message):
    chat_id = str(message.chat.id)
    user_id = message.from_user.id

    if message.chat.type not in ['group', 'supergroup']:
        bot.send_message(chat_id, "⚠️ Bu komut sadece gruplarda çalışır.")
        return

    if not admin_mi(chat_id, user_id):
        bot.send_message(chat_id, "⛔ Bu komutu sadece grup yöneticileri kullanabilir!")
        return

    db = veritabani_yukle()
    if chat_id not in db or len(db[chat_id]) == 0:
        bot.send_message(chat_id, "📭 Henüz kimseyi hafızama kaydetmedim. Grupta birileri yazıştıkça onları tanıyacağım.")
        return

    komut_ayir = message.text.split(' ', 1)
    if len(komut_ayir) > 1:
        admin_mesaji = komut_ayir[1]
    else:
        admin_mesaji = "🔔 Önemli Duyuru!"

    aktif_etiketlemeler.append(chat_id)
    uyeler = list(db[chat_id].items())

    bot.send_message(chat_id, f"🚀 Etiketleme başlatılıyor...\n📝 Mesajınız: {admin_mesaji}\n👥 Kişi sayısı: {len(uyeler)}")

    chunk_size = 10
    for i in range(0, len(uyeler), chunk_size):
        if chat_id not in aktif_etiketlemeler:
            bot.send_message(chat_id, "🛑 Etiketleme işlemi durduruldu.")
            break

        chunk = uyeler[i:i+chunk_size]

        mesaj_metni = f"📢 **{admin_mesaji}**\n\n"
        for uid, ad in chunk:
            mesaj_metni += f"[{ad}](tg://user?id={uid}) "

        try:
            bot.send_message(chat_id, mesaj_metni, parse_mode="Markdown")
            time.sleep(2)
        except Exception as e:
            time.sleep(5)

    if chat_id in aktif_etiketlemeler:
        aktif_etiketlemeler.remove(chat_id)
        bot.send_message(chat_id, "✅ Etiketleme işlemi tamamlandı!")

# --- 2. İPTAL KOMUTU (/iptal) ---
@bot.message_handler(commands=['iptal', 'dur'])
def etiketlemeyi_durdur(message):
    chat_id = str(message.chat.id)
    user_id = message.from_user.id

    if admin_mi(chat_id, user_id):
        if chat_id in aktif_etiketlemeler:
            aktif_etiketlemeler.remove(chat_id)
            bot.send_message(chat_id, "🛑 Durdurma talimatı alındı.")
        else:
            bot.send_message(chat_id, "Şu an devam eden bir etiketleme işlemi yok.")

# --- 3. KULLANICILARI ÖĞRENME (Hata Korumalı) ---
@bot.message_handler(func=lambda message: True, content_types=['text', 'photo', 'video', 'sticker', 'voice', 'document', 'new_chat_members'])
def kullanicilari_kaydet(message):
    try:
        if message.chat.type in ['group', 'supergroup']:
            db = veritabani_yukle()
            chat_id = str(message.chat.id)

            if chat_id not in db:
                db[chat_id] = {}

            # Yeni katılanları yakalama
            if message.content_type == 'new_chat_members':
                for yeni_uye in message.new_chat_members:
                    if not yeni_uye.is_bot:
                        ad = yeni_uye.first_name if yeni_uye.first_name else "İsimsiz"
                        db[chat_id][str(yeni_uye.id)] = ad
                veritabani_kaydet(db)
                return

            # Normal mesaj atanları yakalama
            if message.from_user and not message.from_user.is_bot:
                user_id = str(message.from_user.id)
                ad = message.from_user.first_name if message.from_user.first_name else "İsimsiz"

                if user_id not in db[chat_id] or db[chat_id][user_id] != ad:
                    db[chat_id][user_id] = ad
                    veritabani_kaydet(db)

    except Exception as e:
        print(f"Kullanıcı kaydedilirken ufak bir hata atlandı: {e}")

# --- 4. KESİNTİSİZ ÇALIŞMA DÖNGÜSÜ ---
while True:
    try:
        print("🚀 Profesyonel Utag Botu Başlatıldı! (Tüm hatalardan arındırıldı)")
        bot.infinity_polling(timeout=20, long_polling_timeout=15)
    except Exception as e:
        print(f"Bağlantı koptu veya hata oluştu: {e}. 10 saniye içinde yeniden başlıyor...")
        time.sleep(10)
