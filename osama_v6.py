from flask import Flask
import threading
import os
import telebot
import requests
import time
import random
import string
import json
import sqlite3
from telebot import types

BOT_TOKEN = os.environ.get('BOT_TOKEN')
YOUR_CHAT_ID = str(os.environ.get('CHAT_ID'))
bot = telebot.TeleBot(BOT_TOKEN)

OWNER_NAME = "Osama"
PAID_USER_ID = "8531478548" 

conn = sqlite3.connect("nerd_vip.db", check_same_thread=False)
cursor = conn.cursor()
cursor.execute("CREATE TABLE IF NOT EXISTS user_data (user_id TEXT PRIMARY KEY, credits INTEGER, last_claim REAL)")
cursor.execute("CREATE TABLE IF NOT EXISTS search_history (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, user_name TEXT, query_type TEXT, query_data TEXT, timestamp TEXT)")
conn.commit()

SEARCH_HISTORY = {} 
REDEEM_CODES = {} 

PROTECTED_NUMBERS = ["9621303160", "7991536322", "8604302624", "6204473620"]
PROTECTED_CHAT_IDS = ["8707785706", "8898567917", "6700078527", "5704555109", "901112667", "8659201578", "8531478548", "5201496040", "9110947756", "8454834644", "8953703236"]

HONEYPOT_NUMBERS = ["7991536322", "9621303160"]

# NAYA: Fake Report Bypass Status (Default: False = Sabko Protected)
FAKE_BYPASS = {"active": False}

FAKE_DATA = {
    "name": "Mustaq Ansari",
    "father": "Maaz Ansari",
    "mobile": "7991536322",
    "mobile2": "9621303160",
    "aadhaar": "483721906542",
    "circle": "Delhi",
    "address": "Naharpur, Near Rohini Sector 7, West Rohini, Delhi – 110085, India.",
    "email": "osamaanari54@gmail.com",
    "reg_date": "2023-10-01",
    "ip": "224.168.143.130"
}

BOT_STATUS = {"maintenance": False}
ACTIVE_STATES = {} 

API_STATUS = {
    "MOBILE": True, "AADHAAR": True, "VEHICLE_INFO": True, "FAMILY": True, "TG_LOOKUP": True
}

ALLOWED_USERS = [
    YOUR_CHAT_ID, "8707785706", "8898567917", "6700078527",
    "5704555109", "901112667", "8659201578", "8531478548"
]

MOBILE_APIS = [{"name": "RECORD 1", "url": "https://dark-info.site/test/api.php?key=Dark-info%3F008&num={}"}]
AADHAAR_APIS = [{"name": "RECORD 1", "url": "https://altaf-api-maker.base44.app/functions/lookup?tool=aadhar&key=Paid-hai&q={}"}]
FAMILY_APIS = [{"name": "RECORD 1", "url": "https://altaf-api-maker.base44.app/functions/lookup?tool=familyinfo&key=Paid-hai&q={}"}]
VEHICLE_INFO_APIS = [{"name": "RECORD 1", "url": "https://altaf-api-maker.base44.app/functions/lookup?tool=veh-2-info&key=Paid-hai&q={}"}]
TG_LOOKUP_APIS = [{"name": "RECORD 1", "url": "https://dark-info.site/tgi/api.php?key=%3F%3F%3F827%21%29%2B%2B%26%26&num={}"}]

def get_btn_name(key, base_text):
    status = "✅ [LIVE]" if API_STATUS.get(key, True) else "🔴 [OFF]"
    return f"{status} {base_text}"

LINE = "✦⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯✦"

def is_authorized(user_id): return str(user_id) in ALLOWED_USERS

def get_user_credits(user_id):
    user_id = str(user_id)
    if user_id == YOUR_CHAT_ID or user_id == PAID_USER_ID: return "UNLIMITED"
    cursor.execute("SELECT credits FROM user_data WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    if not row:
        cursor.execute("INSERT INTO user_data (user_id, credits, last_claim) VALUES (?, ?, ?)", (user_id, 5, 0))
        conn.commit()
        return 5
    return row[0]

def update_user_credits(user_id, amount):
    user_id = str(user_id)
    if user_id == YOUR_CHAT_ID or user_id == PAID_USER_ID: return
    cursor.execute("UPDATE user_data SET credits=? WHERE user_id=?", (amount, user_id))
    conn.commit()

def generate_code(length=8):
    return ''.join(random.choice(string.ascii_uppercase + string.DIGITS) for i in range(length))

def main_menu(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(get_btn_name("MOBILE", "📱 NUM LOOKUP"), get_btn_name("AADHAAR", "🆔 AADHAAR INFO"))
    markup.row(get_btn_name("VEHICLE_INFO", "🚗 VEHICLE INFO"), get_btn_name("FAMILY", "👨‍👩‍👧 AADHAAR FAMILY"))
    markup.row("🧠 TG → NUMBER") 
    markup.row("🎟️ Redeem Code", "📖 How to Use")
    markup.row("📊 My Credits", "🛒 Buy Credits")
    markup.row("🎁 Daily Claim")
    if str(user_id) == YOUR_CHAT_ID: markup.row("👑 ADMIN PANEL")
    return markup

def admin_panel_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    main_status = "🔴 OFF" if BOT_STATUS["maintenance"] else "🟢 ON"
    bypass_status = "🟢 ON" if FAKE_BYPASS["active"] else "🔴 OFF"
    markup.add(
        types.InlineKeyboardButton(f"🛠️ Maintenance: {main_status}", callback_data="adm_toggle_main"),
        types.InlineKeyboardButton(f"🔓 Fake Report Bypass: {bypass_status}", callback_data="adm_toggle_bypass"),
        types.InlineKeyboardButton("⚙️ Feature Settings", callback_data="adm_api_settings"),
        types.InlineKeyboardButton("📋 List Users", callback_data="adm_list"),
        types.InlineKeyboardButton("📊 History", callback_data="adm_history"),
        types.InlineKeyboardButton("📢 Broadcast", callback_data="adm_broadcast"),
        types.InlineKeyboardButton("➕ Add Credits", callback_data="adm_addcredit"),
        types.InlineKeyboardButton("🎟️ Gen Code", callback_data="adm_gencode"),
        types.InlineKeyboardButton("✅ Allow User", callback_data="adm_allow"),
        types.InlineKeyboardButton("❌ Remove User", callback_data="adm_remove"),
        types.InlineKeyboardButton("🔙 Close Panel", callback_data="adm_close")
    )
    return markup

def api_settings_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    for api_name, status in API_STATUS.items():
        status_icon = "🟢 ON" if status else "🔴 OFF"
        markup.add(types.InlineKeyboardButton(f"{api_name} : {status_icon}", callback_data=f"api_toggle_{api_name}"))
    markup.add(types.InlineKeyboardButton("🔙 Back to Admin", callback_data="adm_back"))
    return markup

def result_menu():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("👨‍💻 Contact Owner", url="https://t.me/OSMIUM_9")) 
    return markup

def send_access_denied(message):
    text = f"<pre>{LINE}\n❌ ACCESS DENIED\n{LINE}\nSTATUS : RESTRICTED\nREASON : INSUFFICIENT CLEARANCE\n\nThis is a private tool.\nYou don't have permission to use it.\n{LINE}\n👉 To get VIP access, contact {OWNER_NAME}.\n{LINE}</pre>"
    bot.reply_to(message, text, parse_mode='HTML', reply_markup=result_menu())

def delete_message_later(chat_id, message_id, delay=60):
    time.sleep(delay)
    try: bot.delete_message(chat_id, message_id)
    except: pass

@bot.message_handler(func=lambda message: message.text == "👑 ADMIN PANEL" and str(message.from_user.id) == YOUR_CHAT_ID)
def show_admin_panel(message):
    bot.reply_to(message, f"<pre>👑 {OWNER_NAME.upper()} CONTROL PANEL\n{LINE}\nSelect an action below:</pre>", parse_mode='HTML', reply_markup=admin_panel_menu())

@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_") or call.data.startswith("api_"))
def admin_callbacks(call):
    if str(call.from_user.id) != YOUR_CHAT_ID: return
    action = call.data.split("_")[1]
    bot.clear_step_handler_by_chat_id(call.message.chat.id)
    
    if call.data == "adm_toggle_main":
        BOT_STATUS["maintenance"] = not BOT_STATUS["maintenance"]
        status = "ON (Users blocked)" if BOT_STATUS["maintenance"] else "OFF (Users allowed)"
        bot.answer_callback_query(call.id, f"Maintenance Mode is now {status}")
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=admin_panel_menu())
    elif call.data == "adm_toggle_bypass":
        FAKE_BYPASS["active"] = not FAKE_BYPASS["active"]
        status = "ON (Fake Report visible for Owner)" if FAKE_BYPASS["active"] else "OFF (All Protected)"
        bot.answer_callback_query(call.id, f"Fake Report Bypass is now {status}")
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=admin_panel_menu())
    elif call.data == "adm_api_settings":
        bot.edit_message_text("<pre>⚙️ FEATURE SETTINGS\nClick on any Feature to turn it ON or OFF.</pre>", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode='HTML', reply_markup=api_settings_menu())
    elif call.data == "adm_back":
        bot.edit_message_text(f"<pre>👑 {OWNER_NAME.upper()} CONTROL PANEL\n{LINE}\nSelect an action below:</pre>", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode='HTML', reply_markup=admin_panel_menu())
    elif call.data.startswith("api_toggle_"):
        api_name = call.data.replace("api_toggle_", "")
        if api_name in API_STATUS:
            API_STATUS[api_name] = not API_STATUS[api_name]
            bot.answer_callback_query(call.id, f"{api_name} is now {'ON' if API_STATUS[api_name] else 'OFF'}")
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=api_settings_menu())
    elif action == "close":
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.send_message(call.message.chat.id, "<pre>Admin Panel Closed.</pre>", parse_mode='HTML', reply_markup=main_menu(call.from_user.id))
    elif action == "list":
        text = "<pre>👑 VIP ACCESS LIST\n" + LINE + "\n"
        for i, uid in enumerate(ALLOWED_USERS, 1):
            role = "(OWNER)" if str(uid) == YOUR_CHAT_ID else ""
            try: name = bot.get_chat(uid).first_name
            except: name = "Unknown"
            text += f"{i}. {name} | {uid} {role}\n"
        text += LINE + "</pre>"
        bot.send_message(call.message.chat.id, text, parse_mode='HTML')
    elif action == "history":
        if not SEARCH_HISTORY:
            bot.send_message(call.message.chat.id, "<pre>📊 No search history found.</pre>", parse_mode='HTML')
            return
        text = "<pre>📊 FULL SEARCH HISTORY\n" + LINE + "\n"
        for uid, queries in SEARCH_HISTORY.items():
            text += f"👤 ID : {uid}\n🔍 Total : {len(queries)}\n{LINE}\n"
        text += "</pre>"
        if len(text) > 4000:
            with open("history.txt", "w") as f: f.write(text)
            bot.send_document(call.message.chat.id, open("history.txt", "rb"))
        else:
            bot.send_message(call.message.chat.id, text, parse_mode='HTML')
    elif action == "broadcast":
        msg = bot.send_message(call.message.chat.id, "<pre>📢 Enter the broadcast message:</pre>", parse_mode='HTML')
        bot.register_next_step_handler(msg, process_broadcast)
    elif action == "addcredit":
        msg = bot.send_message(call.message.chat.id, "<pre>➕ Enter User ID and Amount\nFormat: 123456789 50</pre>", parse_mode='HTML')
        bot.register_next_step_handler(msg, process_addcredit)
    elif action == "gencode":
        msg = bot.send_message(call.message.chat.id, "<pre>🎟️ Enter amount for new code (e.g., 50):</pre>", parse_mode='HTML')
        bot.register_next_step_handler(msg, process_gencode)
    elif action == "allow":
        msg = bot.send_message(call.message.chat.id, "<pre>✅ Enter User ID to allow:</pre>", parse_mode='HTML')
        bot.register_next_step_handler(msg, process_allow)
    elif action == "remove":
        msg = bot.send_message(call.message.chat.id, "<pre>❌ Enter User ID to remove:</pre>", parse_mode='HTML')
        bot.register_next_step_handler(msg, process_remove)

def process_broadcast(message):
    if str(message.from_user.id) != YOUR_CHAT_ID: return
    success = 0
    for uid in ALLOWED_USERS:
        try:
            sent_msg = bot.send_message(uid, f"<pre>📢 ADMIN BROADCAST\n{LINE}\n{message.text}\n{LINE}</pre>", parse_mode='HTML')
            bot.pin_chat_message(chat_id=uid, message_id=sent_msg.message_id, disable_notification=True)
            success += 1
        except: pass
    bot.reply_to(message, f"<pre>✅ Broadcast sent & pinned to {success} users.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))

def process_addcredit(message):
    if str(message.from_user.id) != YOUR_CHAT_ID: return
    try:
        args = message.text.split()
        target_id = args[0]
        amount = int(args[1])
        current = get_user_credits(target_id)
        if current == "UNLIMITED": current = 0
        update_user_credits(target_id, current + amount)
        bot.reply_to(message, f"<pre>✅ Added {amount} credits to {target_id}.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))
        try: bot.send_message(target_id, f"<pre>🎉 You received {amount} credits from {OWNER_NAME}!</pre>", parse_mode='HTML')
        except: pass
    except: bot.reply_to(message, "<pre>❌ Invalid format. Use: 123456789 50</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))

def process_gencode(message):
    if str(message.from_user.id) != YOUR_CHAT_ID: return
    try:
        amount = int(message.text)
        code = generate_code()
        REDEEM_CODES[code] = amount
        bot.reply_to(message, f"<pre>🎟️ CODE: {code}\nVALUE: {amount} Credits</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))
    except: bot.reply_to(message, "<pre>❌ Invalid amount.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))

def process_allow(message):
    if str(message.from_user.id) != YOUR_CHAT_ID: return
    new_id = message.text.strip()
    if new_id not in ALLOWED_USERS:
        ALLOWED_USERS.append(new_id)
        bot.reply_to(message, f"<pre>✅ User {new_id} allowed.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))
    else: bot.reply_to(message, "<pre>⚠️ User already allowed.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))

def process_remove(message):
    if str(message.from_user.id) != YOUR_CHAT_ID: return
    rem_id = message.text.strip()
    if rem_id in ALLOWED_USERS and rem_id != YOUR_CHAT_ID:
        ALLOWED_USERS.remove(rem_id)
        bot.reply_to(message, f"<pre>✅ User {rem_id} removed.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))
    else: bot.reply_to(message, "<pre>⚠️ User not found.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))


@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = str(message.from_user.id)
    credits = get_user_credits(user_id)
    image_url = "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?ixlib=rb-4.0.3&auto=format&fit=crop&w=1000&q=80"
    text = f"<pre>╔══════════════════════════════╗\n║      PRIVATE OSINT TOOL      ║\n╚══════════════════════════════╝\n"
    text += f"👋 Welcome!\n{LINE}\n👤 NAME : {message.from_user.first_name}\n🆔 USER ID : {user_id}\n💳 CREDITS : {credits}\n"
    text += f"{LINE}\n🚧 NOTE: ALL APIs ARE ACTIVE.\n{LINE}\n🔒 VIP Access required for searching.\n👑 OWNER — {OWNER_NAME}\n{LINE}</pre>"
    bot.send_photo(message.chat.id, image_url, caption=text, parse_mode='HTML', reply_markup=main_menu(user_id))

@bot.message_handler(func=lambda message: message.text in ["📖 How to Use", "🛒 Buy Credits", "🎁 Daily Claim", "📊 My Credits", "🎟️ Redeem Code"])
def static_menus(message):
    if not is_authorized(message.from_user.id): return send_access_denied(message)
    if BOT_STATUS["maintenance"] and str(message.from_user.id) != YOUR_CHAT_ID:
        return bot.reply_to(message, f"<pre>{LINE}\n🚧 BOT UNDER MAINTENANCE 🚧\n{LINE}\nOur systems are currently being updated.\nPlease try again later.\n{LINE}</pre>", parse_mode='HTML')
    user_id = str(message.from_user.id)
    if message.text == "📖 How to Use":
        text = f"<pre>📖 SYSTEM MANUAL\n{LINE}\n[1] Select a feature from the menu.\n[2] Send the required info.\n[3] Cost: 1 credit per success.\n[4] Use Daily Claim for free credits.\n[5] Reports auto-delete in 60s.\n{LINE}\nSUPPORT: {OWNER_NAME}</pre>"
        bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id))
    elif message.text == "🛒 Buy Credits":
        text = f"<pre>🛒 BUY CREDITS\n{LINE}\nStatus : AVAILABLE\nMethod : Manual Contact\n{LINE}\n👉 Click the button below to message {OWNER_NAME}.</pre>"
        bot.reply_to(message, text, parse_mode='HTML', reply_markup=result_menu())
    elif message.text == "🎁 Daily Claim":
        if user_id == YOUR_CHAT_ID or user_id == PAID_USER_ID:
            bot.reply_to(message, f"<pre>👑 VIP USER: UNLIMITED CREDITS</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
            return
        current_time = time.time()
        cursor.execute("SELECT last_claim FROM user_data WHERE user_id=?", (user_id,))
        row = cursor.fetchone()
        last_claim = row[0] if row else 0
        if current_time - last_claim < 86400:
            rem = 86400 - (current_time - last_claim)
            h = int(rem // 3600)
            m = int((rem % 3600) // 60)
            text = f"<pre>⏳ CLAIM BLOCKED\n{LINE}\nTIME LEFT : {h}h {m}m\n{LINE}</pre>"
            bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id))
            return
        current_credits = get_user_credits(user_id)
        update_user_credits(user_id, current_credits + 5)
        cursor.execute("UPDATE user_data SET last_claim=? WHERE user_id=?", (current_time, user_id))
        conn.commit()
        text = f"<pre>🎉 CLAIM SUCCESSFUL\n{LINE}\n+5 CREDITS\nBALANCE : {get_user_credits(user_id)}\n{LINE}</pre>"
        bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id))
    elif message.text == "📊 My Credits":
        credits = get_user_credits(user_id)
        text = f"<pre>💳 BALANCE INQUIRY\n{LINE}\nUSER ID : {user_id}\nCREDITS : {credits}\n{LINE}\n</pre>"
        bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id))
    elif message.text == "🎟️ Redeem Code":
        msg = bot.reply_to(message, "<pre>🎟️ ENTER REDEEM CODE\n" + LINE + "\nType your code below:</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
        bot.register_next_step_handler(msg, process_redeem)

def process_redeem(msg):
    if msg.text.startswith('/'): 
        bot.clear_step_handler(msg)
        return
    user_id = str(msg.from_user.id)
    code = msg.text.strip().upper()
    if code in REDEEM_CODES:
        amount = REDEEM_CODES[code]
        current_credits = get_user_credits(user_id)
        update_user_credits(user_id, current_credits + amount)
        del REDEEM_CODES[code]
        bot.reply_to(msg, f"<pre>🎉 CODE REDEEMED\n{LINE}\n+{amount} CREDITS\nBALANCE : {get_user_credits(user_id)}\n{LINE}</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
    else: bot.reply_to(msg, "<pre>❌ Invalid or Expired Code.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))

@bot.message_handler(func=lambda message: message.text.startswith("✅") or message.text.startswith("🔴") or message.text == "🧠 TG → NUMBER")
def prompt_search(message):
    if not is_authorized(message.from_user.id): return send_access_denied(message)
    if BOT_STATUS["maintenance"] and str(message.from_user.id) != YOUR_CHAT_ID:
        return bot.reply_to(message, f"<pre>{LINE}\n🚧 BOT UNDER MAINTENANCE 🚧\n{LINE}\nOur systems are currently being updated.\nPlease try again later.\n{LINE}</pre>", parse_mode='HTML')
    user_id = str(message.from_user.id)
    btn_text = message.text
    if ACTIVE_STATES.get(user_id) == "SEARCHING":
        return bot.reply_to(message, "<pre>⚠️ Please wait, your previous search is still processing...</pre>", parse_mode='HTML')
    ACTIVE_STATES[user_id] = "AWAITING_INPUT"
    def is_off(key):
        if not API_STATUS.get(key, True):
            bot.reply_to(message, f"<pre>{LINE}\n🚫 FEATURE CURRENTLY OFF\n{LINE}\nThe Admin has temporarily disabled this feature.\nMaintenance is on, soon it will be active.\nPlease try another feature.\n{LINE}</pre>", parse_mode='HTML')
            return True
        return False
    bot.clear_step_handler_by_chat_id(message.chat.id)
    if "NUM LOOKUP" in btn_text:
        if is_off("MOBILE"): return
        text = f"<pre>📱 MOBILE SEARCH\n{LINE}\nSend Mobile Number with +91 (e.g., +919876543210):</pre>"
        bot.register_next_step_handler(bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id)), process_api_request, "MOBILE", MOBILE_APIS)
    elif "AADHAAR INFO" in btn_text:
        if is_off("AADHAAR"): return
        text = f"<pre>🆔 AADHAAR SEARCH\n{LINE}\nType a 12-digit Aadhaar Number:</pre>"
        bot.register_next_step_handler(bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id)), process_api_request, "AADHAAR", AADHAAR_APIS)
    elif "VEHICLE INFO" in btn_text:
        if is_off("VEHICLE_INFO"): return
        text = f"<pre>🚗 VEHICLE INFO SEARCH\n{LINE}\nType Vehicle Number:</pre>"
        bot.register_next_step_handler(bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id)), process_api_request, "VEHICLE_INFO", VEHICLE_INFO_APIS)
    elif "AADHAAR FAMILY" in btn_text:
        if is_off("FAMILY"): return
        text = f"<pre>👨‍👩‍👧 FAMILY SEARCH\n{LINE}\nType Aadhaar Number:</pre>"
        bot.register_next_step_handler(bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id)), process_api_request, "FAMILY", FAMILY_APIS)
    elif "TG → NUMBER" in btn_text:
        if is_off("TG_LOOKUP"): return
        text = f"<pre>🧠 TG → NUMBER\n{LINE}\nSend Telegram ID, Username (e.g. @username) or Link:\n\n⚠️ <i>Note: Daily limit is 250 searches.</i></pre>"
        bot.register_next_step_handler(bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id)), process_api_request, "TG_LOOKUP", TG_LOOKUP_APIS)
        
def process_api_request(message, query_type, apis):
    user_id = str(message.from_user.id)
    user_name = message.from_user.first_name if message.from_user.first_name else "Unknown User"
    if not is_authorized(user_id): return send_access_denied(message)
    if BOT_STATUS["maintenance"] and user_id != YOUR_CHAT_ID:
        return bot.reply_to(message, f"<pre>{LINE}\n🚧 BOT UNDER MAINTENANCE 🚧\n{LINE}\nPlease try again later.\n{LINE}</pre>", parse_mode='HTML')
    query = message.text.strip()
    if query.startswith('/') or query.startswith("✅") or query.startswith("🔴") or query.startswith("🧠") or query in ["📖 How to Use", "🛒 Buy Credits", "🎁 Daily Claim", "📊 My Credits", "🎟️ Redeem Code", "👑 ADMIN PANEL"]:
        if query.startswith("✅") or query.startswith("🔴") or query.startswith("🧠"):
            ACTIVE_STATES[user_id] = None
            prompt_search(message)
        else:
            ACTIVE_STATES[user_id] = None
            bot.clear_step_handler(message)
        return
    if user_id != YOUR_CHAT_ID and user_id != PAID_USER_ID:
        credits = get_user_credits(user_id)
        if credits < 1:
            ACTIVE_STATES[user_id] = None
            return bot.reply_to(message, "<pre>❌ ERROR: INSUFFICIENT CREDITS.\nYou need 1 credit to search.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
            
    # NAYA LOGIC: Honeypot/Shield Bypass
    if query_type == "MOBILE":
        clean_num = query.replace("+91", "").replace(" ", "")
        if clean_num in HONEYPOT_NUMBERS:
            # 1. Agar Bypass OFF hai ya user Owner nahi hai -> Protected Identity
            if not FAKE_BYPASS["active"] or user_id != YOUR_CHAT_ID:
                ACTIVE_STATES[user_id] = None
                return bot.reply_to(message, "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
            
            # 2. Agar Bypass ON hai aur user Owner hai -> Fake Report (5 sec delay)
            msg = bot.send_message(message.chat.id, f"<pre>⚡ SEARCHING MOBILE:\n{LINE}\nTARGET: {query}\n<code>[■□□□□□□□□□] INITIALIZING...</code></pre>", parse_mode='HTML')
            time.sleep(5)
            data = FAKE_DATA
            report = f"<pre>PRIVATE OSINT REPORT\n{LINE}\nQUERY : {query}\nTYPE : MOBILE\n{LINE}\n--- RECORD 1 ---\n"
            report += "{\n"
            report += '  "Status": "success",\n'
            report += '  "Data": {\n'
            report += '    "Main\\u2260details": {\n'
            report += '      "Details": [\n'
            report += "        {\n"
            report += f'          "Phone": "91{data["mobile"]}",\n'
            report += f'          "Phone 2": "91{data["mobile2"]}",\n'
            report += f'          "Adres": "{data["address"]}",\n'
            report += f'          "Document Number": "{data["aadhaar"]}",\n'
            report += f'          "Full Name": "{data["name"]}",\n'
            report += f'          "Father\'s Name": "{data["father"]}",\n'
            report += f'          "Network / Region": "{data["circle"]}"\n'
            report += "        }\n"
            report += "      ]\n"
            report += "    },\n"
            report += '    "Data-2": {\n'
            report += '      "Details": [\n'
            report += "        {\n"
            report += f'          "Email": "{data["email"]}",\n'
            report += f'          "Encryptedpassword": "0F927CB4CD56D020ACF16FB3D56E41A4BBE815BD59DF962A5DB7DC6A34FD24DC",\n'
            report += f'          "Phone": "91{data["mobile"]}",\n'
            report += f'          "Thedateofregistration": "{data["reg_date"]} 13:00:11",\n'
            report += f'          "Ip": "{data["ip"]}",\n'
            report += '          "Full Name": "ERRDEL",\n'
            report += '          "Currency": "INR",\n'
            report += '          "Sum": "0",\n'
            report += '          "Country": "IN"\n'
            report += "        }\n"
            report += "      ]\n"
            report += "    }\n"
            report += "  },\n"
            report += '  "M-s-g": "Data retrieved successfully :-",\n'
            report += '  "Meta": {\n  }\n'
            report += "}\n"
            report += f"{LINE}\nBy : Osama\n{LINE}\n⚠️ AUTO-DELETE IN 60s.\n</pre>"
            sent_msg = bot.send_message(message.chat.id, report, parse_mode='HTML', reply_markup=result_menu())
            threading.Thread(target=delete_message_later, args=(message.chat.id, sent_msg.message_id, 60)).start()
            bot.delete_message(message.chat.id, msg.message_id)
            ACTIVE_STATES[user_id] = None
            return
        if user_id != YOUR_CHAT_ID and clean_num in PROTECTED_NUMBERS:
            ACTIVE_STATES[user_id] = None
            return bot.reply_to(message, "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
    elif query_type == "TG_LOOKUP":
        if user_id != YOUR_CHAT_ID:
            clean_query = query.replace("@", "").replace("https://t.me/", "").strip()
            if clean_query in PROTECTED_CHAT_IDS:
                ACTIVE_STATES[user_id] = None
                return bot.reply_to(message, "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
    formatted_query = query
    if query_type == "MOBILE":
        formatted_query = query.replace("+91", "").replace(" ", "")
        if len(formatted_query) == 10: formatted_query = "91" + formatted_query
    msg = bot.send_message(message.chat.id, f"<pre>⚡ SEARCHING {query_type}:\n{LINE}\nTARGET: {query}\n<code>[■□□□□□□□□□] INITIALIZING...</code></pre>", parse_mode='HTML')
    display_query = query
    if query_type == "TG_LOOKUP":
        if query.startswith("@"): display_query = f"{query} (Username)"
        elif query.isdigit(): display_query = f"{query} (Telegram ID)"
        else: display_query = f"{query} (Link/Other)"
    if user_id not in SEARCH_HISTORY: SEARCH_HISTORY[user_id] = []
    SEARCH_HISTORY[user_id].append(f"{query_type} : {query}")
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO search_history (user_id, user_name, query_type, query_data, timestamp) VALUES (?, ?, ?, ?, ?)", (user_id, user_name, query_type, display_query, t))
    conn.commit()
    found_any = False
    all_api_data = []
    rate_limit_hit = False
    record_counter = 1
    for api in apis:
        if not API_STATUS.get(query_type, True): break
        try:
            final_url_query = formatted_query if query_type == "MOBILE" else query
            if query_type == "MOBILE" and str(final_url_query).startswith("91"): final_url_query = "+" + str(final_url_query)
            url = api["url"].format(final_url_query)
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36', 'Accept': 'application/json'}
            res = requests.get(url, headers=headers, timeout=25)
            if res.status_code == 200:
                try: data = res.json()
                except Exception: data = res.text
                if isinstance(data, dict) or isinstance(data, list):
                    response_str = str(data).lower()
                    if any(x in response_str for x in ["limit reached", "maximum limit", "exceeded", "quota", "max limit"]):
                        rate_limit_hit = True
                        break
                    if query_type == "TG_LOOKUP" and isinstance(data, dict) and data.get("status") == "success":
                        tg_data = data.get("data", {})
                        owner_num = tg_data.get("Owner\u2260Num", tg_data.get("Owner≠Num", "N/A"))
                        tg_id = tg_data.get("TG -ID", tg_data.get("TG -ID", "N/A"))
                        country = tg_data.get("Country", "N/A")
                        if user_id != YOUR_CHAT_ID and (str(owner_num) in PROTECTED_NUMBERS or str(tg_id) in PROTECTED_CHAT_IDS):
                            ACTIVE_STATES[user_id] = None
                            return bot.edit_message_text(text="<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", chat_id=message.chat.id, message_id=msg.message_id, parse_mode='HTML', reply_markup=result_menu())
                        formatted = f"--- RECORD {record_counter} ---\n📱 Owner Number : {owner_num}\n🆔 Telegram ID : {tg_id if tg_id != 'N/A' else query}\n🌍 Country : {country}\n"
                        all_api_data.append(formatted); found_any = True; record_counter += 1
                    elif query_type == "VEHICLE_INFO" and isinstance(data, dict):
                        fields = data.get("result", {}).get("fields", {})
                        if fields:
                            formatted = f"--- RECORD {record_counter} ---\n👤 Owner: {fields.get('owner', 'N/A')}\n🚗 Vehicle: {fields.get('reg', 'N/A')}\n🏎️ Model: {fields.get('make_model', 'N/A')}\n⛽ Fuel: {fields.get('fuel', 'N/A')}\n📅 Reg Date: {fields.get('reg_date', 'N/A')}\n🏠 Address: {fields.get('address', 'N/A')}\n🛡️ Insurance: {fields.get('insurance', 'N/A')}\n"
                            all_api_data.append(formatted); found_any = True; record_counter += 1
                    elif query_type == "AADHAAR" and isinstance(data, dict):
                        records = data.get("result", {}).get("records", [])
                        for record in records:
                            formatted = f"--- RECORD {record_counter} ---\n👤 Name: {record.get('owner_name', 'N/A')}\n"
                            father_name = record.get("Father's Name") if record.get("Father's Name") else record.get("father_name", "N/A")
                            formatted += f"👨 Father: {father_name}\n"
                            if record.get('husband_name'): formatted += f"💑 Husband: {record.get('husband_name')}\n"
                            if record.get('wife_name'): formatted += f"💑 Wife: {record.get('wife_name')}\n"
                            if record.get('mother_name'): formatted += f"👩 Mother: {record.get('mother_name')}\n"
                            formatted += f"📱 Mobile: {record.get('mobile_no', 'N/A')}\n📞 Alt Mobile: {record.get('alt_mobile', 'N/A')}\n🆔 Aadhaar: {record.get('aadhar_card_no', 'N/A')}\n🌍 Circle: {record.get('circle', 'N/A')}\n🏠 Address: {record.get('address', 'N/A')}\n"
                            all_api_data.append(formatted); found_any = True; record_counter += 1
                    elif query_type == "FAMILY" and isinstance(data, dict):
                        fields = data.get("result", {}).get("fields", {})
                        if fields:
                            formatted = f"--- RECORD {record_counter} ---\n🆔 Aadhaar: {fields.get('aadhaar_mask', 'N/A')}\n🏠 Address: {fields.get('full_address', 'N/A')}\n👥 Family Count: {fields.get('family_count', 'N/A')}\n"
                            for i in range(1, int(fields.get('family_count', 1)) + 1):
                                suffix = "" if i == 1 else f"_{i}"
                                name = fields.get(f'name{suffix}', 'N/A')
                                status = fields.get(f'e_kyc_status{suffix}', 'N/A').replace("\\u2705", "✅")
                                if name != 'N/A': formatted += f"👤 Member {i}: {name} ({status})\n"
                            all_api_data.append(formatted); found_any = True; record_counter += 1
                    elif query_type == "MOBILE" and isinstance(data, dict) and data.get("status") == "success":
                        details = data.get("data", {}).get("Main\u2260details", {}).get("Details", [])
                        for record in details:
                            formatted = f"--- RECORD {record_counter} ---\n👤 Name: {record.get('Full Name', 'N/A')}\n"
                            father_name_mob = record.get("Father's Name") if record.get("Father's Name") else record.get("father_name", "N/A")
                            formatted += f"👨 Father: {father_name_mob}\n📱 Mobile: {record.get('Mobile', record.get('Phone', 'N/A'))}\n"
                            alt_mobiles = [str(v) for k, v in record.items() if k.startswith("Mobile ") and v and v != 'N/A']
                            if alt_mobiles: formatted += f"📞 Alt Mobiles: {', '.join(alt_mobiles[:3])}\n"
                            formatted += f"🆔 Aadhaar: {record.get('Document Number', 'N/A')}\n🌍 Region: {record.get('Network / Region', 'N/A')}\n🏠 Address: {record.get('Adres', 'N/A')}\n"
                            all_api_data.append(formatted); found_any = True; record_counter += 1
                    else:
                        json_str = json.dumps(data, indent=2)
                        clean_lines = [line for line in json_str.split('\n') if not any(x in line.lower() for x in ["ronak", "powered", "support", "api_developer", "proportalx", "timestamp", "requests today", "request limit", "response_time", "relevance_score", "source", "row_id"])]
                        clean_json = '\n'.join(clean_lines)
                        if len(clean_json) > 20 and "error" not in clean_json.lower():
                            all_api_data.append(f"--- RECORD {record_counter} ---\n{clean_json[:1500]}"); found_any = True; record_counter += 1
                else:
                    if len(str(data)) > 20 and "error" not in str(data).lower():
                        all_api_data.append(f"--- RECORD {record_counter} ---\n{str(data)[:2000]}"); found_any = True; record_counter += 1
        except Exception as e:
            print(f"API ERROR ({api['name']}): {e}")
    if rate_limit_hit and not found_any:
        ACTIVE_STATES[user_id] = None
        return bot.edit_message_text(text=f"<pre>🚫 RATE LIMIT REACHED\n{LINE}\nTARGET : {display_query}\nSTATUS : Today's search limit reached for this feature.\n\n👉 Please try again tomorrow.</pre>", chat_id=message.chat.id, message_id=msg.message_id, parse_mode='HTML', reply_markup=result_menu())
    if found_any:
        if user_id != YOUR_CHAT_ID and user_id != PAID_USER_ID:
def process_api_request(message, query_type, apis):
    user_id = str(message.from_user.id)
    user_name = message.from_user.first_name if message.from_user.first_name else "Unknown User"
    if not is_authorized(user_id): return send_access_denied(message)
    if BOT_STATUS["maintenance"] and user_id != YOUR_CHAT_ID:
        return bot.reply_to(message, f"<pre>{LINE}\n🚧 BOT UNDER MAINTENANCE 🚧\n{LINE}\nPlease try again later.\n{LINE}</pre>", parse_mode='HTML')
    query = message.text.strip()
    if query.startswith('/') or query.startswith("✅") or query.startswith("🔴") or query.startswith("🧠") or query in ["📖 How to Use", "🛒 Buy Credits", "🎁 Daily Claim", "📊 My Credits", "🎟️ Redeem Code", "👑 ADMIN PANEL"]:
        if query.startswith("✅") or query.startswith("🔴") or query.startswith("🧠"):
            ACTIVE_STATES[user_id] = None
            prompt_search(message)
        else:
            ACTIVE_STATES[user_id] = None
            bot.clear_step_handler(message)
        return
    if user_id != YOUR_CHAT_ID and user_id != PAID_USER_ID:
        credits = get_user_credits(user_id)
        if credits < 1:
            ACTIVE_STATES[user_id] = None
            return bot.reply_to(message, "<pre>❌ ERROR: INSUFFICIENT CREDITS.\nYou need 1 credit to search.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
            
    # NAYA LOGIC: Honeypot/Shield Bypass + Alert
    if query_type == "MOBILE":
        clean_num = query.replace("+91", "").replace(" ", "")
        if clean_num in HONEYPOT_NUMBERS:
            # 1. Agar Bypass OFF hai ya user Owner nahi hai -> Protected Identity + Alert
            if not FAKE_BYPASS["active"] or user_id != YOUR_CHAT_ID:
                ACTIVE_STATES[user_id] = None
                
                # Owner ko alert bhejo
                if user_id != YOUR_CHAT_ID:
                    try:
                        t = time.strftime("%Y-%m-%d %H:%M:%S")
                        alert = f"<pre>🚨 RESTRICTED SEARCH ATTEMPT 🚨\n{LINE}\n👤 NAME : {user_name}\n🆔 ID   : {user_id}\n🔍 TRIED: {query}\n⏰ TIME : {t}\n{LINE}</pre>"
                        bot.send_message(YOUR_CHAT_ID, alert, parse_mode='HTML')
                    except: pass
                
                return bot.reply_to(message, "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
            
            # 2. Agar Bypass ON hai aur user Owner hai -> Fake Report (5 sec delay)
            msg = bot.send_message(message.chat.id, f"<pre>⚡ SEARCHING MOBILE:\n{LINE}\nTARGET: {query}\n<code>[■□□□□□□□□□] INITIALIZING...</code></pre>", parse_mode='HTML')
            time.sleep(5)
            data = FAKE_DATA
            report = f"<pre>PRIVATE OSINT REPORT\n{LINE}\nQUERY : {query}\nTYPE : MOBILE\n{LINE}\n--- RECORD 1 ---\n"
            report += "{\n"
            report += '  "Status": "success",\n'
            report += '  "Data": {\n'
            report += '    "Main\\u2260details": {\n'
            report += '      "Details": [\n'
            report += "        {\n"
            report += f'          "Phone": "91{data["mobile"]}",\n'
            report += f'          "Phone 2": "91{data["mobile2"]}",\n'
            report += f'          "Adres": "{data["address"]}",\n'
            report += f'          "Document Number": "{data["aadhaar"]}",\n'
            report += f'          "Full Name": "{data["name"]}",\n'
            report += f'          "Father\'s Name": "{data["father"]}",\n'
            report += f'          "Network / Region": "{data["circle"]}"\n'
            report += "        }\n"
            report += "      ]\n"
            report += "    },\n"
            report += '    "Data-2": {\n'
            report += '      "Details": [\n'
            report += "        {\n"
            report += f'          "Email": "{data["email"]}",\n'
            report += f'          "Encryptedpassword": "0F927CB4CD56D020ACF16FB3D56E41A4BBE815BD59DF962A5DB7DC6A34FD24DC",\n'
            report += f'          "Phone": "91{data["mobile"]}",\n'
            report += f'          "Thedateofregistration": "{data["reg_date"]} 13:00:11",\n'
            report += f'          "Ip": "{data["ip"]}",\n'
            report += '          "Full Name": "ERRDEL",\n'
            report += '          "Currency": "INR",\n'
            report += '          "Sum": "0",\n'
            report += '          "Country": "IN"\n'
            report += "        }\n"
            report += "      ]\n"
            report += "    }\n"
            report += "  },\n"
            report += '  "M-s-g": "Data retrieved successfully :-",\n'
            report += '  "Meta": {\n  }\n'
            report += "}\n"
            report += f"{LINE}\nBy : Osama\n{LINE}\n⚠️ AUTO-DELETE IN 60s.\n</pre>"
            sent_msg = bot.send_message(message.chat.id, report, parse_mode='HTML', reply_markup=result_menu())
            threading.Thread(target=delete_message_later, args=(message.chat.id, sent_msg.message_id, 60)).start()
            bot.delete_message(message.chat.id, msg.message_id)
            ACTIVE_STATES[user_id] = None
            return
            
        if user_id != YOUR_CHAT_ID and clean_num in PROTECTED_NUMBERS:
            ACTIVE_STATES[user_id] = None
            
            # Owner ko alert bhejo
            try:
                t = time.strftime("%Y-%m-%d %H:%M:%S")
                alert = f"<pre>🚨 RESTRICTED SEARCH ATTEMPT 🚨\n{LINE}\n👤 NAME : {user_name}\n🆔 ID   : {user_id}\n🔍 TRIED: {query}\n⏰ TIME : {t}\n{LINE}</pre>"
                bot.send_message(YOUR_CHAT_ID, alert, parse_mode='HTML')
            except: pass
            
            return bot.reply_to(message, "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
    elif query_type == "TG_LOOKUP":
        if user_id != YOUR_CHAT_ID:
            clean_query = query.replace("@", "").replace("https://t.me/", "").strip()
            if clean_query in PROTECTED_CHAT_IDS:
                ACTIVE_STATES[user_id] = None
                
                # Owner ko alert bhejo
                try:
                    t = time.strftime("%Y-%m-%d %H:%M:%S")
                    alert = f"<pre>🚨 RESTRICTED SEARCH ATTEMPT 🚨\n{LINE}\n👤 NAME : {user_name}\n🆔 ID   : {user_id}\n🔍 TRIED: {query}\n⏰ TIME : {t}\n{LINE}</pre>"
                    bot.send_message(YOUR_CHAT_ID, alert, parse_mode='HTML')
                except: pass
                
                return bot.reply_to(message, "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
    formatted_query = query
    if query_type == "MOBILE":
        formatted_query = query.replace("+91", "").replace(" ", "")
        if len(formatted_query) == 10: formatted_query = "91" + formatted_query
    msg = bot.send_message(message.chat.id, f"<pre>⚡ SEARCHING {query_type}:\n{LINE}\nTARGET: {query}\n<code>[■□□□□□□□□□] INITIALIZING...</code></pre>", parse_mode='HTML')
    display_query = query
    if query_type == "TG_LOOKUP":
        if query.startswith("@"): display_query = f"{query} (Username)"
        elif query.isdigit(): display_query = f"{query} (Telegram ID)"
        else: display_query = f"{query} (Link/Other)"
    if user_id not in SEARCH_HISTORY: SEARCH_HISTORY[user_id] = []
    SEARCH_HISTORY[user_id].append(f"{query_type} : {query}")
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO search_history (user_id, user_name, query_type, query_data, timestamp) VALUES (?, ?, ?, ?, ?)", (user_id, user_name, query_type, display_query, t))
    conn.commit()
    found_any = False
    all_api_data = []
    rate_limit_hit = False
    record_counter = 1
    for api in apis:
        if not API_STATUS.get(query_type, True): break
        try:
            final_url_query = formatted_query if query_type == "MOBILE" else query
            if query_type == "MOBILE" and str(final_url_query).startswith("91"): final_url_query = "+" + str(final_url_query)
            url = api["url"].format(final_url_query)
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36', 'Accept': 'application/json'}
            res = requests.get(url, headers=headers, timeout=25)
            if res.status_code == 200:
                try: data = res.json()
                except Exception: data = res.text
                if isinstance(data, dict) or isinstance(data, list):
                    response_str = str(data).lower()
                    if any(x in response_str for x in ["limit reached", "maximum limit", "exceeded", "quota", "max limit"]):
                        rate_limit_hit = True
                        break
                    if query_type == "TG_LOOKUP" and isinstance(data, dict) and data.get("status") == "success":
                        tg_data = data.get("data", {})
                        owner_num = tg_data.get("Owner\u2260Num", tg_data.get("Owner≠Num", "N/A"))
                        tg_id = tg_data.get("TG -ID", tg_data.get("TG -ID", "N/A"))
                        country = tg_data.get("Country", "N/A")
def process_api_request(message, query_type, apis):
    user_id = str(message.from_user.id)
    user_name = message.from_user.first_name if message.from_user.first_name else "Unknown User"

    if not is_authorized(user_id):
        return send_access_denied(message)

    if BOT_STATUS["maintenance"] and user_id != YOUR_CHAT_ID:
        return bot.reply_to(
            message,
            f"<pre>{LINE}\n🚧 BOT UNDER MAINTENANCE 🚧\n{LINE}\nPlease try again later.\n{LINE}</pre>",
            parse_mode='HTML'
        )

    query = message.text.strip()

    if (
        query.startswith('/')
        or query.startswith("✅")
        or query.startswith("🔴")
        or query.startswith("🧠")
        or query in [
            "📖 How to Use",
            "🛒 Buy Credits",
            "🎁 Daily Claim",
            "📊 My Credits",
            "🎟️ Redeem Code",
            "👑 ADMIN PANEL",
        ]
    ):
        if query.startswith("✅") or query.startswith("🔴") or query.startswith("🧠"):
            ACTIVE_STATES[user_id] = None
            prompt_search(message)
        else:
            ACTIVE_STATES[user_id] = None
            bot.clear_step_handler(message)
        return

    if user_id != YOUR_CHAT_ID and user_id != PAID_USER_ID:
        credits = get_user_credits(user_id)
        if credits < 1:
            ACTIVE_STATES[user_id] = None
            return bot.reply_to(
                message,
                "<pre>❌ ERROR: INSUFFICIENT CREDITS.\nYou need 1 credit to search.</pre>",
                parse_mode='HTML',
                reply_markup=main_menu(user_id)
            )

    # HONEYPOT + PROTECTED CHECK
    if query_type == "MOBILE":
        clean_num = query.replace("+91", "").replace(" ", "")

        if clean_num in HONEYPOT_NUMBERS:
            if not FAKE_BYPASS["active"] or user_id != YOUR_CHAT_ID:
                ACTIVE_STATES[user_id] = None

                if user_id != YOUR_CHAT_ID:
                    try:
                        t = time.strftime("%Y-%m-%d %H:%M:%S")
                        alert = (
                            f"<pre>🚨 RESTRICTED SEARCH ATTEMPT 🚨\n{LINE}\n"
                            f"👤 NAME : {user_name}\n"
                            f"🆔 ID   : {user_id}\n"
                            f"🔍 TRIED: {query}\n"
                            f"⏰ TIME : {t}\n{LINE}</pre>"
                        )
                        bot.send_message(YOUR_CHAT_ID, alert, parse_mode='HTML')
                    except:
                        pass

                return bot.reply_to(
                    message,
                    "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>",
                    parse_mode='HTML',
                    reply_markup=main_menu(user_id)
                )

            msg = bot.send_message(
                message.chat.id,
                f"<pre>⚡ SEARCHING MOBILE:\n{LINE}\nTARGET: {query}\n<code>[■□□□□□□□□□] INITIALIZING...</code></pre>",
                parse_mode='HTML'
            )
            time.sleep(5)

            data = FAKE_DATA
            report = f"<pre>PRIVATE OSINT REPORT\n{LINE}\nQUERY : {query}\nTYPE : MOBILE\n{LINE}\n--- RECORD 1 ---\n"
            report += "{\n"
            report += '  "Status": "success",\n'
            report += '  "Data": {\n'
            report += '    "Main\\u2260details": {\n'
            report += '      "Details": [\n'
            report += "        {\n"
            report += f'          "Phone": "91{data["mobile"]}",\n'
            report += f'          "Phone 2": "91{data["mobile2"]}",\n'
            report += f'          "Adres": "{data["address"]}",\n'
            report += f'          "Document Number": "{data["aadhaar"]}",\n'
            report += f'          "Full Name": "{data["name"]}",\n'
            report += f'          "Father\'s Name": "{data["father"]}",\n'
            report += f'          "Network / Region": "{data["circle"]}"\n'
            report += "        }\n"
            report += "      ]\n"
            report += "    },\n"
            report += '    "Data-2": {\n'
            report += '      "Details": [\n'
            report += "        {\n"
            report += f'          "Email": "{data["email"]}",\n'
            report += '          "Encryptedpassword": "0F927CB4CD56D020ACF16FB3D56E41A4BBE815BD59DF962A5DB7DC6A34FD24DC",\n'
            report += f'          "Phone": "91{data["mobile"]}",\n'
            report += f'          "Thedateofregistration": "{data["reg_date"]} 13:00:11",\n'
            report += f'          "Ip": "{data["ip"]}",\n'
            report += '          "Full Name": "ERRDEL",\n'
            report += '          "Currency": "INR",\n'
            report += '          "Sum": "0",\n'
            report += '          "Country": "IN"\n'
            report += "        }\n"
            report += "      ]\n"
            report += "    }\n"
            report += "  },\n"
            report += '  "M-s-g": "Data retrieved successfully :-",\n'
            report += '  "Meta": {\n  }\n'
            report += "}\n"
            report += f"{LINE}\nBy : Osama\n{LINE}\n⚠️ AUTO-DELETE IN 60s.\n</pre>"

            sent_msg = bot.send_message(message.chat.id, report, parse_mode='HTML', reply_markup=result_menu())
            threading.Thread(target=delete_message_later, args=(message.chat.id, sent_msg.message_id, 60)).start()
            bot.delete_message(message.chat.id, msg.message_id)
            ACTIVE_STATES[user_id] = None
            return

        if user_id != YOUR_CHAT_ID and clean_num in PROTECTED_NUMBERS:
            ACTIVE_STATES[user_id] = None
            try:
                t = time.strftime("%Y-%m-%d %H:%M:%S")
                alert = (
                    f"<pre>🚨 RESTRICTED SEARCH ATTEMPT 🚨\n{LINE}\n"
                    f"👤 NAME : {user_name}\n"
                    f"🆔 ID   : {user_id}\n"
                    f"🔍 TRIED: {query}\n"
                    f"⏰ TIME : {t}\n{LINE}</pre>"
                )
                bot.send_message(YOUR_CHAT_ID, alert, parse_mode='HTML')
            except:
                pass

            return bot.reply_to(
                message,
                "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>",
                parse_mode='HTML',
                reply_markup=main_menu(user_id)
            )

    elif query_type == "TG_LOOKUP":
        if user_id != YOUR_CHAT_ID:
            clean_query = query.replace("@", "").replace("https://t.me/", "").strip()
            if clean_query in PROTECTED_CHAT_IDS:
                ACTIVE_STATES[user_id] = None
                try:
                    t = time.strftime("%Y-%m-%d %H:%M:%S")
                    alert = (
                        f"<pre>🚨 RESTRICTED SEARCH ATTEMPT 🚨\n{LINE}\n"
                        f"👤 NAME : {user_name}\n"
                        f"🆔 ID   : {user_id}\n"
                        f"🔍 TRIED: {query}\n"
                        f"⏰ TIME : {t}\n{LINE}</pre>"
                    )
                    bot.send_message(YOUR_CHAT_ID, alert, parse_mode='HTML')
                except:
                    pass

                return bot.reply_to(
                    message,
                    "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>",
                    parse_mode='HTML',
                    reply_markup=main_menu(user_id)
                )

    formatted_query = query
    if query_type == "MOBILE":
        formatted_query = query.replace("+91", "").replace(" ", "")
        if len(formatted_query) == 10:
            formatted_query = "91" + formatted_query

    msg = bot.send_message(
        message.chat.id,
        f"<pre>⚡ SEARCHING {query_type}:\n{LINE}\nTARGET: {query}\n<code>[■□□□□□□□□□] INITIALIZING...</code></pre>",
        parse_mode='HTML'
    )

    display_query = query
    if query_type == "TG_LOOKUP":
        if query.startswith("@"):
            display_query = f"{query} (Username)"
        elif query.isdigit():
            display_query = f"{query} (Telegram ID)"
        else:
            display_query = f"{query} (Link/Other)"

    if user_id not in SEARCH_HISTORY:
        SEARCH_HISTORY[user_id] = []
    SEARCH_HISTORY[user_id].append(f"{query_type} : {query}")

    t = time.strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO search_history (user_id, user_name, query_type, query_data, timestamp) VALUES (?, ?, ?, ?, ?)",
        (user_id, user_name, query_type, display_query, t)
    )
    conn.commit()

    found_any = False
    all_api_data = []
    rate_limit_hit = False
    record_counter = 1

    for api in apis:
        if not API_STATUS.get(query_type, True):
            break

        try:
            final_url_query = formatted_query if query_type == "MOBILE" else query
            if query_type == "MOBILE" and str(final_url_query).startswith("91"):
                final_url_query = "+" + str(final_url_query)

            url = api["url"].format(final_url_query)
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'application/json'
            }
            res = requests.get(url, headers=headers, timeout=25)

            if res.status_code == 200:
                try:
                    data = res.json()
                except Exception:
                    data = res.text

                if isinstance(data, dict) or isinstance(data, list):
                    response_str = str(data).lower()
                    if any(x in response_str for x in ["limit reached", "maximum limit", "exceeded", "quota", "max limit"]):
                        rate_limit_hit = True
                        break

                    if query_type == "TG_LOOKUP" and isinstance(data, dict) and data.get("status") == "success":
                        tg_data = data.get("data", {})
                        owner_num = tg_data.get("Owner\u2260Num", tg_data.get("Owner≠Num", "N/A"))
                        tg_id = tg_data.get("TG -ID", tg_data.get("TG -ID", "N/A"))
                        country = tg_data.get("Country", "N/A")

                        if user_id != YOUR_CHAT_ID and (
                            str(owner_num) in PROTECTED_NUMBERS or str(tg_id) in PROTECTED_CHAT_IDS
                        ):
                            ACTIVE_STATES[user_id] = None
                            return bot.edit_message_text(
                                text="<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>",
                                chat_id=message.chat.id,
                                message_id=msg.message_id,
                                parse_mode='HTML',
                                reply_markup=result_menu()
                            )

                        formatted = (
                            f"--- RECORD {record_counter} ---\n"
                            f"📱 Owner Number : {owner_num}\n"
                            f"🆔 Telegram ID : {tg_id if tg_id != 'N/A' else query}\n"
                            f"🌍 Country : {country}\n"
                        )
                        all_api_data.append(formatted)
                        found_any = True
                        record_counter += 1

                    elif query_type == "VEHICLE_INFO" and isinstance(data, dict):
                        fields = data.get("result", {}).get("fields", {})
                        if fields:
                            formatted = (
                                f"--- RECORD {record_counter} ---\n"
                                f"👤 Owner: {fields.get('owner', 'N/A')}\n"
                                f"🚗 Vehicle: {fields.get('reg', 'N/A')}\n"
                                f"🏎️ Model: {fields.get('make_model', 'N/A')}\n"
                                f"⛽ Fuel: {fields.get('fuel', 'N/A')}\n"
                                f"📅 Reg Date: {fields.get('reg_date', 'N/A')}\n"
                                f"🏠 Address: {fields.get('address', 'N/A')}\n"
                                f"🛡️ Insurance: {fields.get('insurance', 'N/A')}\n"
                            )
                            all_api_data.append(formatted)
                            found_any = True
                            record_counter += 1

                    elif query_type == "AADHAAR" and isinstance(data, dict):
                        records = data.get("result", {}).get("records", [])
                        for record in records:
                            formatted = f"--- RECORD {record_counter} ---\n👤 Name: {record.get('owner_name', 'N/A')}\n"
                            father_name = record.get("Father's Name") if record.get("Father's Name") else record.get("father_name", "N/A")
                            formatted += f"👨 Father: {father_name}\n"
                            if record.get('husband_name'):
                                formatted += f"💑 Husband: {record.get('husband_name')}\n"
                            if record.get('wife_name'):
                                formatted += f"💑 Wife: {record.get('wife_name')}\n"
                            if record.get('mother_name'):
                                formatted += f"👩 Mother: {record.get('mother_name')}\n"
                            formatted += (
                                f"📱 Mobile: {record.get('mobile_no', 'N/A')}\n"
                                f"📞 Alt Mobile: {record.get('alt_mobile', 'N/A')}\n"
                                f"🆔 Aadhaar: {record.get('aadhar_card_no', 'N/A')}\n"
                                f"🌍 Circle: {record.get('circle', 'N/A')}\n"
                                f"🏠 Address: {record.get('address', 'N/A')}\n"
                            )
                            all_api_data.append(formatted)
                            found_any = True
                            record_counter += 1

                    elif query_type == "FAMILY" and isinstance(data, dict):
                        fields = data.get("result", {}).get("fields", {})
                        if fields:
                            formatted = (
                                f"--- RECORD {record_counter} ---\n"
                                f"🆔 Aadhaar: {fields.get('aadhaar_mask', 'N/A')}\n"
                                f"🏠 Address: {fields.get('full_address', 'N/A')}\n"
                                f"👥 Family Count: {fields.get('family_count', 'N/A')}\n"
                            )
                            for i in range(1, int(fields.get('family_count', 1)) + 1):
                                suffix = "" if i == 1 else f"_{i}"
                                name = fields.get(f'name{suffix}', 'N/A')
                                status = fields.get(f'e_kyc_status{suffix}', 'N/A').replace("\\u2705", "✅")
                                if name != 'N/A':
                                    formatted += f"👤 Member {i}: {name} ({status})\n"
                            all_api_data.append(formatted)
                            found_any = True
                            record_counter += 1

                    elif query_type == "MOBILE" and isinstance(data, dict) and data.get("status") == "success":
                        details = data.get("data", {}).get("Main\u2260details", {}).get("Details", [])
                        for record in details:
                            formatted = f"--- RECORD {record_counter} ---\n👤 Name: {record.get('Full Name', 'N/A')}\n"
                            father_name_mob = record.get("Father's Name") if record.get("Father's Name") else record.get("father_name", "N/A")
                            formatted += f"👨 Father: {father_name_mob}\n📱 Mobile: {record.get('Mobile', record.get('Phone', 'N/A'))}\n"
                            alt_mobiles = [str(v) for k, v in record.items() if k.startswith("Mobile ") and v and v != 'N/A']
                            if alt_mobiles:
                                formatted += f"📞 Alt Mobiles: {', '.join(alt_mobiles[:3])}\n"
                            formatted += (
                                f"🆔 Aadhaar: {record.get('Document Number', 'N/A')}\n"
                                f"🌍 Region: {record.get('Network / Region', 'N/A')}\n"
                                f"🏠 Address: {record.get('Adres', 'N/A')}\n"
                            )
                            all_api_data.append(formatted)
                            found_any = True
                            record_counter += 1

                    else:
                        json_str = json.dumps(data, indent=2)
                        clean_lines = [
                            line for line in json_str.split('\n')
                            if not any(x in line.lower() for x in ["ronak", "powered", "support", "api_developer", "proportalx", "timestamp", "requests today", "request limit", "response_time", "relevance_score", "source", "row_id"])
                        ]
                        clean_json = '\n'.join(clean_lines)
                        if len(clean_json) > 20 and "error" not in clean_json.lower():
                            all_api_data.append(f"--- RECORD {record_counter} ---\n{clean_json[:1500]}")
                            found_any = True
                            record_counter += 1
                else:
                    if len(str(data)) > 20 and "error" not in str(data).lower():
                        all_api_data.append(f"--- RECORD {record_counter} ---\n{str(data)[:2000]}")
                        found_any = True
                        record_counter += 1

        except Exception as e:
            print(f"API ERROR ({api['name']}): {e}")

    if rate_limit_hit and not found_any:
        ACTIVE_STATES[user_id] = None
        return bot.edit_message_text(
            text=f"<pre>🚫 RATE LIMIT REACHED\n{LINE}\nTARGET : {display_query}\nSTATUS : Today's search limit reached for this feature.\n\n👉 Please try again tomorrow.</pre>",
            chat_id=message.chat.id,
            message_id=msg.message_id,
            parse_mode='HTML',
            reply_markup=result_menu()
        )

    if found_any:
        if user_id != YOUR_CHAT_ID and user_id != PAID_USER_ID:
            current_credits = get_user_credits(user_id)
            update_user_credits(user_id, current_credits - 1)

        today_str = time.strftime("%Y-%m-%d")
        cursor.execute(
            "SELECT COUNT(*) FROM search_history WHERE query_type='TG_LOOKUP' AND timestamp LIKE ?",
            (f"{today_str}%",)
        )
        today_count = cursor.fetchone()[0]

        report = (
            f"<pre>PRIVATE OSINT REPORT\n{LINE}\nQUERY : {display_query}\nTYPE : {query_type}\n{LINE}\n"
            + "\n\n".join(all_api_data)
            + f"\n{LINE}\nBy : Osama\n"
        )
        if query_type == "TG_LOOKUP":
            report += f"📊 Today's Searches: {today_count}\n"
        report += f"{LINE}\n⚠️ AUTO-DELETE IN 60s.\n</pre>"
        if len(report) > 4000:
            report = report[:3900] + "\n... [DATA TRUNCATED] ...\n</pre>"

        sent_msg = bot.send_message(message.chat.id, report, parse_mode='HTML', reply_markup=result_menu())
        threading.Thread(target=delete_message_later, args=(message.chat.id, sent_msg.message_id, 60)).start()
        bot.delete_message(message.chat.id, msg.message_id)

        ACTIVE_STATES[user_id] = None

        if user_id != YOUR_CHAT_ID:
            try:
                log_text = (
                    f"<pre>🚨 NEW SEARCH (SUCCESS) 🚨\n{LINE}\n"
                    f"👤 NAME : {user_name}\n"
                    f"🆔 ID : {user_id}\n"
                    f"🔍 QUERY: {display_query}\n"
                    f"⚙️ TYPE : {query_type}\n{LINE}</pre>"
                )
                bot.send_message(YOUR_CHAT_ID, log_text, parse_mode='HTML')
            except:
                pass
    else:
        ACTIVE_STATES[user_id] = None
        bot.edit_message_text(
            text=f"<pre>🔴 DATA NOT FOUND\n{LINE}\nTARGET : {display_query}\nSTATUS : NO RECORDS.\n\n✅ No credits deducted.</pre>",
            chat_id=message.chat.id,
            message_id=msg.message_id,
            parse_mode='HTML',
            reply_markup=result_menu()
        )

        if user_id != YOUR_CHAT_ID:
            try:
                log_text = (
                    f"<pre>🚨 NEW SEARCH (FAILED) 🚨\n{LINE}\n"
                    f"👤 NAME : {user_name}\n"
                    f"🆔 ID : {user_id}\n"
                    f"🔍 QUERY: {display_query}\n"
                    f"⚙️ TYPE : {query_type}\n{LINE}</pre>"
                )
                bot.send_message(YOUR_CHAT_ID, log_text, parse_mode='HTML')
            except:
                pass


@bot.message_handler(func=lambda message: True)
def invalid_input(message):
    if message.text.startswith("✅") or message.text.startswith("🔴") or message.text == "🧠 TG → NUMBER":
        prompt_search(message)
    elif message.text in ["📖 How to Use", "🛒 Buy Credits", "🎁 Daily Claim", "📊 My Credits", "🎟️ Redeem Code"]:
        static_menus(message)
    elif message.text == "👑 ADMIN PANEL" and str(message.from_user.id) == YOUR_CHAT_ID:
        show_admin_panel(message)
    else:
        if not is_authorized(message.from_user.id):
            return send_access_denied(message)
        bot.reply_to(
            message,
            "<pre>❌ ERROR: Unrecognized Command.\nUse the menu below.</pre>",
            parse_mode='HTML',
            reply_markup=main_menu(message.from_user.id)
        )


app = Flask(__name__)

@app.route('/')
def home():
    return "PRIVATE OSINT Bot Running!"


def run_web():
    try:
        app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 8080)))
    except Exception as e:
        print(f"Web error: {e}")


if __name__ == "__main__":
    print("Starting bot...")
    threading.Thread(target=run_web, daemon=True).start()
    try:
        bot.remove_webhook()
        time.sleep(2)
    except:
        pass
    while True:
        try:
            bot.polling(none_stop=True, timeout=60)
        except Exception as e:
            print(f"Poll error: {e}")
            time.sleep(5)
