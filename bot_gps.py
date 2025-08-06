from telegram import Update, Location
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes, CommandHandler
from PIL import Image, ImageDraw, ImageFont
import io
import os
from datetime import datetime
import requests

BOT_TOKEN = '8423812645:AAGsU3opjPBGeaf5jPcuLWO9V6XLPy1mIOQ'
OUTPUT_FOLDER = 'output'

if not os.path.exists(OUTPUT_FOLDER):
    os.makedirs(OUTPUT_FOLDER)

user_locations = {}  # Menyimpan lokasi terakhir per user
user_times = {}      # Menyimpan waktu manual per user (jika ada)

# Fungsi untuk mendapatkan alamat dari koordinat
def get_address_from_coords(lat, lon):
    try:
        url = f"https://nominatim.openstreetmap.org/reverse"
        params = {
            'lat': lat,
            'lon': lon,
            'format': 'json',
            'zoom': 18,
            'addressdetails': 1
        }
        headers = {'User-Agent': 'telegram-bot-gps'}
        response = requests.get(url, params=params, headers=headers)
        data = response.json()
        address = data.get('address', {})
        jalan = address.get('road', '')
        kelurahan = address.get('suburb') or address.get('village') or ''
        kota = address.get('city') or address.get('town') or address.get('municipality') or ''
        provinsi = address.get('state') or ''
        return [jalan, kelurahan, kota, provinsi]
    except:
        return ["", "", "", ""]

# Perintah untuk set waktu manual
async def settime_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    if context.args:
        try:
            manual_time = datetime.strptime(" ".join(context.args), "%Y-%m-%d %H:%M")
            user_times[user_id] = manual_time
            await update.message.reply_text(f"🕒 Waktu diset ke: {manual_time.strftime('%d-%m-%Y %H:%M')}")
        except:
            await update.message.reply_text("❌ Format salah.\nContoh: /settime 2024-02-09 14:00")
    else:
        await update.message.reply_text("❌ Sertakan waktu.\nContoh: /settime 2024-02-09 14:00")

# Handler lokasi
async def location_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    loc: Location = update.message.location
    user_locations[user_id] = (loc.latitude, loc.longitude)
    await update.message.reply_text(f"📍 Lokasi disimpan: {loc.latitude:.6f}, {loc.longitude:.6f}")

# Handler foto
async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    photo_file = await update.message.photo[-1].get_file()
    photo_bytes = await photo_file.download_as_bytearray()
    image = Image.open(io.BytesIO(photo_bytes))
    draw = ImageDraw.Draw(image)

    # Font
    font_path = "arial.ttf"
    font_size = 40
    try:
        font = ImageFont.truetype(font_path, font_size)
    except:
        font = ImageFont.load_default()

    # Tentukan waktu
    if user_id in user_times:
        now = user_times[user_id]
    else:
        now = datetime.now()
    waktu_text = now.strftime('%d-%m-%Y %H:%M')

    lat, lon = None, None
    if update.message.caption and ',' in update.message.caption:
        try:
            lat_str, lon_str = update.message.caption.strip().split(',')
            lat, lon = float(lat_str), float(lon_str)
        except:
            pass
    elif user_id in user_locations:
        lat, lon = user_locations[user_id]

    address_lines = []
    coord_text = ""

    if lat and lon:
        coord_text = f"{lat:.6f}, {lon:.6f}"
        address_parts = get_address_from_coords(lat, lon)
        address_lines = [part for part in address_parts if part]

    # Gabungkan semua teks
    lines = [waktu_text]
    if coord_text:
        lines.append(coord_text)
    lines.extend(address_lines)

    # Tempelkan teks ke gambar
    margin = 10
    y_text = image.height - margin - (font_size * len(lines))
    for line in lines:
        draw.text((margin, y_text), line, font=font, fill="white")
        y_text += font_size

    # Simpan dan kirim kembali
    filename = f"{OUTPUT_FOLDER}/edited_{now.strftime('%Y%m%d_%H%M%S')}.jpg"
    image.save(filename)
    with open(filename, 'rb') as f:
        await update.message.reply_photo(photo=f, caption="✅ Foto selesai diproses.")

# Perintah /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📍 Kirim lokasi Anda terlebih dahulu, atau kirim foto dengan caption berisi koordinat.\n"
        "🕒 Gunakan /settime YYYY-MM-DD HH:MM untuk atur waktu manual.\n"
        "📷 Lalu kirim foto. Bot akan menambahkan informasi ke dalam foto."
    )

# Main
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("settime", settime_handler))
    app.add_handler(MessageHandler(filters.LOCATION, location_handler))
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    print("Bot berjalan...")
    app.run_polling()

if __name__ == '__main__':
    main()
