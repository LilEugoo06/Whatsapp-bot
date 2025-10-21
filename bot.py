from flask import Flask, request, jsonify
import requests
import os
import yt_dlp
import base64
from PIL import Image
import io

app = Flask(__name__)

# ✅ Load credentials from environment variables (set these in Render)
GREEN_API_ID_INSTANCE = os.getenv("7107351312")
GREEN_API_TOKEN_INSTANCE = os.getenv("2ec565d6f7134a719bfe3b8d4416a11d1eb109bcdb854427a8")
BASE_URL = f"https://api.green-api.com/waInstance{GREEN_API_ID_INSTANCE}/"

# 🧠 Function to send text messages
def send_message(chat_id, text):
    url = f"{BASE_URL}SendMessage/{GREEN_API_TOKEN_INSTANCE}"
    payload = {"chatId": chat_id, "message": text}
    requests.post(url, json=payload)

# 🎵 Function to download YouTube audio
def download_youtube_audio(query):
    try:
        ydl_opts = {
            'format': 'bestaudio/best',
            'noplaylist': True,
            'quiet': True,
            'outtmpl': 'song.%(ext)s',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch:{query}", download=True)['entries'][0]
            return 'song.mp3', info['title']
    except Exception as e:
        print("Download error:", e)
        return None, None

# 📸 Function to send stickers
def send_sticker(chat_id, image_data):
    url = f"{BASE_URL}SendFileByBase64/{GREEN_API_TOKEN_INSTANCE}"
    img = Image.open(io.BytesIO(base64.b64decode(image_data)))
    img = img.convert("RGBA")
    img.thumbnail((512, 512))
    output = io.BytesIO()
    img.save(output, format='WEBP')
    encoded_sticker = base64.b64encode(output.getvalue()).decode('utf-8')

    payload = {
        "chatId": chat_id,
        "file": encoded_sticker,
        "fileName": "sticker.webp",
        "caption": "Here’s your sticker!",
    }
    requests.post(url, json=payload)

@app.route('/', methods=['GET'])
def home():
    return jsonify({"status": "Bot running successfully 🚀"})

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.get_json()
    print("📩 Message Received:", data)

    try:
        if 'messageData' in data['body']:
            msg_data = data['body']['messageData']
            sender = data['body']['senderData']['chatId']
            text = msg_data.get('textMessageData', {}).get('textMessage', '').strip()

            if not text.startswith('.'):
                return jsonify({"status": "Ignored non-command message"})

            command = text[1:].split(' ')[0].lower()
            argument = ' '.join(text.split(' ')[1:])

            if command == 'hello':
                send_message(sender, "👋 Hey there! I’m your WhatsApp bot, ready to help!")
            elif command == 'play':
                send_message(sender, f"🎧 Searching and downloading '{argument}' ... please wait")
                filename, title = download_youtube_audio(argument)
                if filename:
                    with open(filename, 'rb') as f:
                        encoded_audio = base64.b64encode(f.read()).decode('utf-8')
                    url = f"{BASE_URL}SendFileByBase64/{GREEN_API_TOKEN_INSTANCE}"
                    payload = {
                        "chatId": sender,
                        "file": encoded_audio,
                        "fileName": f"{title}.mp3",
                        "caption": f"🎵 Now playing: {title}"
                    }
                    requests.post(url, json=payload)
                else:
                    send_message(sender, "❌ Sorry, couldn’t download the song.")
            elif command == 'sticker':
                send_message(sender, "📸 Please send an image with caption '.sticker'")
            elif command == 'delete':
                send_message(sender, "🗑 Deleting message (requires admin rights).")
            else:
                send_message(sender, f"❓ Unknown command '{command}'. Try .hello, .play, or .sticker")
    except Exception as e:
        print("⚠️ Error:", e)

    return jsonify({"message": "OK"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
