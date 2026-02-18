import telebot
from telebot import types
import random
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch

TOKEN="8508951062:AAEntNtv416rOr6Pg__kNN2QPvCTFcdqMkU"
bot = telebot.TeleBot(TOKEN)

# ===== STATE =====
STATE_IDLE = 0
STATE_WAIT_ALL_QUESTIONS = 1
STATE_WAIT_ALL_ANSWERS = 2

user_state = {}
user_questions = {}
user_answers = {}

def menu():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("📋 Savollar bitta xabar", callback_data="add_all_q"))
    kb.add(types.InlineKeyboardButton("✅ Javoblar bitta xabar", callback_data="add_all_a"))
    kb.add(types.InlineKeyboardButton("📄 PDF yaratish", callback_data="make_pdf"))
    kb.add(types.InlineKeyboardButton("🗑 Tozalash", callback_data="reset"))
    return kb

# ===== START =====
@bot.message_handler(commands=['start'])
def start(message):
    chat_id = message.chat.id
    user_state[chat_id] = STATE_IDLE
    user_questions[chat_id] = []
    user_answers[chat_id] = {}
    bot.send_message(chat_id, 
        "🎓 Test Generator Botiga xush kelibsiz!\n\n"
        "📌 Quyidagi tugmalardan foydalaning:", 
        reply_markup=menu())

# ===== INLINE HANDLER =====
@bot.callback_query_handler(func=lambda call: True)
def callback(call):
    chat_id = call.message.chat.id

    if call.data == "add_all_q":
        user_state[chat_id] = STATE_WAIT_ALL_QUESTIONS
        bot.send_message(chat_id,
            "✏️ Savollarni bitta xabar bilan yuboring.\n\n"
            "Format:\n"
            "1. Savol matni; A) ... B) ... C) ... D) ...\n"
            "2. Savol matni; A) ... B) ... C) ... D) ...\n..."
        )

    elif call.data == "add_all_a":
        if not user_questions.get(chat_id):
            bot.send_message(chat_id, "❗ Avval savollarni yuboring.")
            return
        user_state[chat_id] = STATE_WAIT_ALL_ANSWERS
        bot.send_message(chat_id,
            "✅ Javoblarni bitta xabar bilan yuboring.\nFormat:\n1.A 2.D 3.B ...")

    elif call.data == "make_pdf":
        if not user_questions.get(chat_id) or not user_answers.get(chat_id):
            bot.send_message(chat_id, "❗ Savol va javoblar to‘liq emas.")
            return
        generate_pdf(chat_id)

    elif call.data == "reset":
        user_questions[chat_id] = []
        user_answers[chat_id] = {}
        user_state[chat_id] = STATE_IDLE
        bot.send_message(chat_id, "♻️ Ma’lumotlar tozalandi.", reply_markup=menu())

# ===== MESSAGE HANDLER =====
@bot.message_handler(func=lambda m: True)
def handle_message(message):
    chat_id = message.chat.id
    state = user_state.get(chat_id, STATE_IDLE)
    text = message.text.strip()

    if state == STATE_WAIT_ALL_QUESTIONS:
        q_list = text.split("\n")
        questions = []

        for q_line in q_list:
            if ";" not in q_line:
                bot.send_message(chat_id, f"❌ Format xato: {q_line}")
                return
            q_text, opts = q_line.split(";", 1)
            opts_list = opts.strip().split(" ")
            if len(opts_list) % 2 != 0 or len(opts_list)//2 != 4:
                bot.send_message(chat_id, f"❌ Variantlar soni noto‘g‘ri: {q_line}")
                return
            # Har 2 elementni birlashtiramiz: ['A) Qizil','B) Yashil','C) Sariq','D) Moviy']
            opts_list = [" ".join(opts_list[i:i+2]) for i in range(0, len(opts_list), 2)]
            questions.append({"question": q_text.strip(), "options": opts_list})

        user_questions[chat_id] = questions
        bot.send_message(chat_id, f"✅ {len(questions)} ta savol saqlandi.", reply_markup=menu())
        user_state[chat_id] = STATE_IDLE

    elif state == STATE_WAIT_ALL_ANSWERS:
        a_list = text.split()
        answers = {}
        for item in a_list:
            if "." not in item:
                bot.send_message(chat_id, f"❌ Format xato: {item}")
                return
            num, letter = item.split(".")
            answers[int(num)] = letter.upper()
        if len(answers) != len(user_questions[chat_id]):
            bot.send_message(chat_id, f"❌ Javoblar soni savollar soniga teng emas. Savollar: {len(user_questions[chat_id])}, javoblar: {len(answers)}")
            return
        user_answers[chat_id] = answers
        bot.send_message(chat_id, "✅ Javoblar saqlandi.", reply_markup=menu())
        user_state[chat_id] = STATE_IDLE

# ===== PDF GENERATOR =====
def generate_pdf(chat_id):
    questions = user_questions[chat_id]
    answers = user_answers[chat_id]
    styles = getSampleStyleSheet()
    style = styles["Normal"]

    all_keys = []

    for v in range(1,6):
        doc = SimpleDocTemplate(f"variant_{v}.pdf", pagesize=A4)
        elements = []

        indexed_q = list(enumerate(questions))
        random.shuffle(indexed_q)

        variant_key = []

        for i, (orig_index, q) in enumerate(indexed_q, start=1):
            letters = ["A","B","C","D"]
            correct_letter = answers[orig_index+1]
            correct_text = q["options"][letters.index(correct_letter)]

            new_opts = q["options"].copy()
            random.shuffle(new_opts)

            # To‘g‘ri javobni topamiz
            for idx,opt in enumerate(new_opts):
                if opt == correct_text:
                    new_correct = letters[idx]

            elements.append(Paragraph(f"{i}. {q['question']}", style))
            elements.append(Spacer(1,0.2*inch))

            for idx,opt in enumerate(new_opts):
                clean = opt[3:] if len(opt)>2 else opt
                elements.append(Paragraph(f"{letters[idx]}) {clean}", style))
                elements.append(Spacer(1,0.1*inch))

            elements.append(Spacer(1,0.3*inch))
            variant_key.append(f"{i}.{new_correct}")

        doc.build(elements)
        all_keys.append(variant_key)

    # Javob kaliti PDF
    doc = SimpleDocTemplate("answers_key.pdf", pagesize=A4)
    elements = []

    for idx, key in enumerate(all_keys, start=1):
        elements.append(Paragraph(f"{idx}-variant:", style))
        elements.append(Spacer(1,0.2*inch))
        for ans in key:
            elements.append(Paragraph(ans, style))
        elements.append(Spacer(1,0.4*inch))

    doc.build(elements)

    bot.send_message(chat_id, "✅ PDFlar tayyor!")
    for v in range(1,6):
        bot.send_document(chat_id, open(f"variant_{v}.pdf","rb"))
    bot.send_document(chat_id, open("answers_key.pdf","rb"))

print("Bot ishlayapti...")
bot.infinity_polling()