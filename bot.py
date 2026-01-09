import asyncio
import random
import time
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

# --- SOZLAMALAR ---
TOKEN = "8254524583:AAFovZdAWtQVt3bLGxf80EzIbL5kx4_xwUY"
CHANNEL_ID = -1003525295128 
ADMIN_ID = 7171362034 

# --- SAVOLLAR VA STATUSLAR ---
QUIZ_DATA = {
    "🧬 Biologiya": [
        {"q": "Inson tanasidagi eng katta organ qaysi?", "o": ["Yurak", "Teri", "Jigar", "O'pka"], "c": "Teri"},
        {"q": "Fotosintez qayerda kechadi?", "o": ["Yadro", "Xloroplast", "Vakuola", "Ribosoma"], "c": "Xloroplast"},
        {"q": "Inson skeletida nechta suyak bor?", "o": ["206", "156", "306", "256"], "c": "206"},
        {"q": "Qaysi vitamin quyosh nuri bilan hosil bo'ladi?", "o": ["A", "C", "D", "B12"], "c": "D"},
        {"q": "DNK shakli qanday?", "o": ["Doira", "Qo'sh spiralli", "Kvadrat", "To'g'ri"], "c": "Qo'sh spiralli"},
    ],
    "⚗️ Kimyo": [
        {"q": "Suvning formulasi qanday?", "o": ["H2O", "CO2", "NaCl", "O2"], "c": "H2O"},
        {"q": "Eng yengil gaz qaysi?", "o": ["Azot", "Vodorod", "Geliy", "Neon"], "c": "Vodorod"},
        {"q": "Osh tuzi nima?", "o": ["Natriy xlorid", "Kalsiy", "Kaliy", "Magniy"], "c": "Natriy xlorid"},
        {"q": "Simobning holati qanday?", "o": ["Qattiq", "Gaz", "Suyuq", "Plazma"], "c": "Suyuq"},
        {"q": "Olmos nimadan tashkil topgan?", "o": ["Temir", "Uglerod", "Oltin", "Kumush"], "c": "Uglerod"},
    ],
    "⚡ Fizika": [
        {"q": "Yorug'lik tezligi qancha?", "o": ["300,000 km/s", "100,000 km/s", "500,000 km/s", "1 mln km/s"], "c": "300,000 km/s"},
        {"q": "Suv necha darajada qaynaydi?", "o": ["80", "90", "100", "120"], "c": "100"},
        {"q": "Atom markazida nima bor?", "o": ["Elektron", "Yadro", "Foton", "Molekula"], "c": "Yadro"},
        {"q": "Kuch birligi nima?", "o": ["Vatt", "Joul", "Nyuton", "Paskal"], "c": "Nyuton"},
        {"q": "Energiyaning saqlanish qonunini kim ochgan?", "o": ["Nyuton", "Lomonosov", "Eynshteyn", "Faradey"], "c": "Lomonosov"},
    ],
    "🌍 Geografiya": [
        {"q": "Eng chuqur okean qaysi?", "o": ["Tinch", "Atlantika", "Hind", "Shimoliy"], "c": "Tinch"},
        {"q": "Yer quyoshdan nechanchi sayyora?", "o": ["1", "2", "3", "4"], "c": "3"},
        {"q": "Eng katta sayyora qaysi?", "o": ["Mars", "Yupiter", "Saturn", "Neptun"], "c": "Yupiter"},
        {"q": "Gidrosfera nima?", "o": ["Havo", "Suv", "Tosh", "Tuproq"], "c": "Suv"},
        {"q": "Eng baland cho'qqi qaysi?", "o": ["Everest", "K2", "Monblan", "Elbrus"], "c": "Everest"},
    ]
}

users = {}
leaderboard = {} # {user_id: {"name": "...", "score": 0}}
paused_users = {}

# Bilim darajasini aniqlash
def get_status(score, total):
    percent = (score / total) * 100
    if percent == 100: return "🏆 Akademik Olim"
    elif percent >= 80: return "🧠 Professor"
    elif percent >= 60: return "🎓 Izlanuvchi"
    elif percent >= 40: return "📚 Talaba"
    else: return "🌱 Yosh Shogird"

async def is_subscribed(bot, user_id):
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        return member.status in ["member", "administrator", "creator"]
    except: return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if await is_subscribed(context.bot, user_id):
        users[user_id] = {"step": "name"}
        await update.message.reply_text("👤 Ismingizni kiriting:")
    else:
        kb = [[InlineKeyboardButton("Obuna bo'lish 📢", url="https://t.me/tabiiyfanuz")],
              [InlineKeyboardButton("Tasdiqlash ✅", callback_data="check")]]
        await update.message.reply_text("⚠️ Avval kanalga a'zo bo'ling!", reply_markup=InlineKeyboardMarkup(kb))

# --- REYTING ---
async def show_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not leaderboard:
        await update.message.reply_text("📊 Reyting hali bo'sh.")
        return
    sorted_lb = sorted(leaderboard.values(), key=lambda x: x['score'], reverse=True)[:10]
    text = "🏆 **Eng bilimdon 10 nafar foydalanuvchi:**\n\n"
    for i, user in enumerate(sorted_lb, 1):
        text += f"{i}. {user['name']} — {user['score']} ball\n"
    await update.message.reply_text(text, parse_mode="Markdown")

# --- /STOP VA /CONTINUE ---
async def stop_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id in users and users[user_id].get("step") == "quiz":
        paused_users[user_id] = users[user_id].copy()
        users.pop(user_id)
        await update.message.reply_text("⏸ Test to'xtatildi. Davom ettirish uchun /continue bosing.")
    else:
        await update.message.reply_text("❌ Faol test yo'q.")

async def continue_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id in paused_users:
        users[user_id] = paused_users[user_id]
        paused_users.pop(user_id)
        await update.message.reply_text("▶️ Davom etamiz!")
        await send_question(user_id, context)
    else:
        await update.message.reply_text("❌ To'xtatilgan test topilmadi.")

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in users: return
    user, text = users[user_id], update.message.text

    if user["step"] == "name":
        user["name"], user["step"] = text, "surname"
        await update.message.reply_text("👤 Familiyangizni kiriting:")
    elif user["step"] == "surname":
        user["surname"], user["step"] = text, "age"
        await update.message.reply_text("🎂 Yoshingizni kiriting:")
    elif user["step"] == "age":
        user["age"], user["step"] = text, "category"
        # Reyting uchun bazaga qo'shish
        leaderboard[user_id] = {"name": f"{user['name']} {user['surname']}", "score": 0}
        kb = [[InlineKeyboardButton(cat, callback_data=f"cat_{cat}")] for cat in QUIZ_DATA.keys()]
        await update.message.reply_text("📚 Bo'limni tanlang:", reply_markup=InlineKeyboardMarkup(kb))

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    await query.answer()

    if query.data == "check":
        if await is_subscribed(context.bot, user_id):
            await query.message.delete()
            users[user_id] = {"step": "name"}
            await context.bot.send_message(chat_id=user_id, text="👤 Ismingizni kiriting:")
        return

    if user_id not in users: return
    user = users[user_id]

    if query.data.startswith("cat_"):
        cat = query.data.replace("cat_", "")
        user.update({"cat": cat, "qs": QUIZ_DATA[cat], "index": 0, "c_score": 0, "step": "quiz"})
        await query.message.delete()
        await send_question(user_id, context)
        return

    if user.get("step") == "quiz":
        # Vaqtni tekshirish (30 soniya)
        if time.time() - user["q_start_time"] > 35: # 5 soniya zaxira bilan
            await context.bot.send_message(chat_id=user_id, text="⏰ Vaqt tugadi! Keyingi savolga o'tamiz.")
        else:
            correct = user["qs"][user["index"]]["c"]
            if query.data == correct:
                user["c_score"] += 1
                leaderboard[user_id]["score"] += 1 # Umumiy reytingga ball qo'shish
                await query.edit_message_text("✅ To'g'ri!")
            else:
                await query.edit_message_text(f"❌ Noto'g'ri! Javob: {correct}")
        
        user["index"] += 1
        await asyncio.sleep(1)
        if user["index"] < len(user["qs"]):
            await send_question(user_id, context)
        else:
            status = get_status(user["c_score"], len(user["qs"]))
            res = (f"🎉 Test tugadi!\n\n📊 Natija: {user['c_score']} / {len(user['qs'])}\n"
                   f"🎭 Darajangiz: {status}\n🌟 Umumiy ballingiz: {leaderboard[user_id]['score']}")
            await context.bot.send_message(chat_id=user_id, text=res)
            # Adminga yuborish
            await context.bot.send_message(chat_id=ADMIN_ID, text=f"📈 Natija: {user['name']} - {user['c_score']} ball\nDaraja: {status}")
            
            # Qayta tanlash
            user["step"] = "category"
            kb = [[InlineKeyboardButton(c, callback_data=f"cat_{c}")] for c in QUIZ_DATA.keys()]
            await context.bot.send_message(chat_id=user_id, text="📚 Yana biror bo'limda o'zingizni sinab ko'rasizmi?", reply_markup=InlineKeyboardMarkup(kb))

async def send_question(user_id, context):
    user = users[user_id]
    q = user["qs"][user["index"]]
    opts = list(q["o"])
    random.shuffle(opts)
    kb = [[InlineKeyboardButton(o, callback_data=o)] for o in opts]
    user["q_start_time"] = time.time() # Vaqtni hisoblash boshlandi
    await context.bot.send_message(
        chat_id=user_id, 
        text=f"❓ **{q['q']}**\n\n⏱ _Sizda 30 soniya vaqt bor!_", 
        reply_markup=InlineKeyboardMarkup(kb), 
        parse_mode="Markdown"
    )

async def main():
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop_cmd))
    app.add_handler(CommandHandler("continue", continue_cmd))
    app.add_handler(CommandHandler("rating", show_leaderboard))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(CallbackQueryHandler(callback_handler))
    
    print("🚀 Barcha funksiyalar bilan bot ishga tushdi...")
    async with app:
        await app.initialize()
        await app.start()
        await app.updater.start_polling()
        await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
