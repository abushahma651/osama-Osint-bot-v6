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
CO_OWNER_ID = "6700078527"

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

AUTO_DISABLE_TRACK = {}
PER_USER_LAST_SEARCH = {}
ANIMATE_STOP = {}

ALLOWED_USERS = [
    YOUR_CHAT_ID, "8707785706", "8898567917", "6700078527",
    "5704555109", "901112667", "8659201578", "8531478548", "7503430092"
]

ADMIN_IDS = [YOUR_CHAT_ID, CO_OWNER_ID]

MOBILE_APIS = [{"name": "RECORD 1", "url": "https://paid.originalapis.workers.dev/number?key=d4x&num={}"}]
AADHAAR_APIS = [{"name": "RECORD 1", "url": "https://altaf-api-maker.base44.app/functions/lookup?tool=aadhar&key=Paid-hai&q={}"}]
FAMILY_APIS = [{"name": "RECORD 1", "url": "https://altaf-api-maker.base44.app/functions/lookup?tool=familyinfo&key=Paid-hai&q={}"}]
VEHICLE_INFO_APIS = [{"name": "RECORD 1", "url": "https://altaf-api-maker.base44.app/functions/lookup?tool=veh-2-info&key=Paid-hai&q={}"}]
TG_LOOKUP_APIS = [{"name": "RECORD 1", "url": "https://dark-info.site/tgi/api.php?key=%3F%3F%3F827%21%29%2B%2B%26%26&num={}"}]

LINE = "✦⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯✦"
def get_btn_name(key, base_text):
    status = "✅ [LIVE]" if API_STATUS.get(key, True) else "🔴 [OFF]"
    return f"{status} {base_text}"

def is_authorized(user_id): return str(user_id) in ALLOWED_USERS

def is_admin(user_id): return str(user_id) in ADMIN_IDS

def get_user_credits(user_id):
    user_id = str(user_id)
    if user_id == YOUR_CHAT_ID or user_id == CO_OWNER_ID or user_id == PAID_USER_ID:
        return "UNLIMITED"
    cursor.execute("SELECT credits FROM user_data WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    if not row:
        cursor.execute("INSERT INTO user_data (user_id, credits, last_claim) VALUES (?, ?, ?)", (user_id, 5, 0))
        conn.commit()
        return 5
    return row[0]

def update_user_credits(user_id, amount):
    user_id = str(user_id)
    if user_id == YOUR_CHAT_ID or user_id == CO_OWNER_ID or user_id == PAID_USER_ID:
        return
    cursor.execute("UPDATE user_data SET credits=? WHERE user_id=?", (amount, user_id))
    conn.commit()

def generate_code(length=8):
    return ''.join(random.choice(string.ascii_uppercase + string.digits) for i in range(length))

def main_menu(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(get_btn_name("MOBILE", "📱 NUM LOOKUP"), get_btn_name("TG_LOOKUP", "🧠 TG → NUMBER"))
    markup.row(get_btn_name("AADHAAR", "🆔 AADHAAR INFO"), get_btn_name("VEHICLE_INFO", "🚗 VEHICLE INFO"))
    markup.row(get_btn_name("FAMILY", "👨‍👩‍👧 AADHAAR FAMILY"))
    markup.row("🎟️ Redeem Code", "📖 How to Use")
    markup.row("📊 My Credits", "🛒 Buy Credits")
    markup.row("🎁 Daily Claim")
    if is_admin(user_id):
        markup.row("👑 ADMIN PANEL")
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

def animate_progress(chat_id, message_id, query_type, target):
    ANIMATE_STOP[message_id] = False
    steps = [
        ("[■□□□□□□□□□] 10% - Connecting to Node...", 1.5),
        ("[■■■□□□□□□□□] 30% - Fetching Database...", 1.5),
        ("[■■■■■■□□□□] 60% - Decrypting Records...", 1.5),
        ("[■■■■■■■■■□] 90% - Finalizing Report...", 1.5),
    ]
    for step_text, delay in steps:
        time.sleep(delay)
        if ANIMATE_STOP.get(message_id):
            break
        try:
            bot.edit_message_text(
                f"<pre>⚡ SEARCHING {query_type}:\n{LINE}\nTARGET: {target}\n<code>{step_text}</code></pre>",
                chat_id=chat_id,
                message_id=message_id,
                parse_mode='HTML'
            )
        except: pass
    ANIMATE_STOP.pop(message_id, None)

def notify_admins(alert_text):
    for admin_id in ADMIN_IDS:
        try: bot.send_message(admin_id, alert_text, parse_mode='HTML')
        except: pass

def auto_disable_api(query_type, reason):
    if API_STATUS.get(query_type, True):
        API_STATUS[query_type] = False
        t = time.strftime("%Y-%m-%d %H:%M:%S")
        alert = f"<pre>🚨 SYSTEM ALERT 🚨\n{LINE}\n🔻 Feature : {query_type}\n⚠️ Reason : {reason}\n🕒 Time : {t}\n✅ Action : Feature auto-disabled.\n👉 Re-enable from Admin Panel.\n{LINE}</pre>"
        notify_admins(alert)

def get_ci(d, *keys):
    if not isinstance(d, dict): return None
    lower_map = {str(k).lower(): v for k, v in d.items()}
    for k in keys:
        if str(k).lower() in lower_map:
            return lower_map[str(k).lower()]
    return None

def flatten_json_to_records(data, query_type):
    results = []
    if not isinstance(data, dict):
        return results

    if query_type == "MOBILE":
        main_records = get_ci(data, "Main_Records", "main_records") or []
        if isinstance(main_records, list):
            for record in main_records:
                rec = {}
                for k, v in record.items():
                    if v and str(v).upper() not in ["N/A", "NA", "NONE", "NULL", ""]:
                        rec[k] = v
                if rec:
                    results.append(rec)
        inner = get_ci(data, "Data", "data")
        if isinstance(inner, dict):
            main_part = get_ci(inner, "Main\u2260details", "Main≠details", "Maindetails", "Main")
            if isinstance(main_part, dict):
                details = get_ci(main_part, "Details", "details")
                if isinstance(details, list):
                    for record in details:
                        rec = {}
                        for k, v in record.items():
                            if v and str(v).upper() not in ["N/A", "NA", "NONE", ""]:
                                rec[k] = v
                        if rec:
                            results.append(rec)
            data2_part = get_ci(inner, "Data-2", "data-2", "Data2")
            if isinstance(data2_part, dict):
                details2 = get_ci(data2_part, "Details", "details")
                if isinstance(details2, list):
                    for record in details2:
                        rec = {}
                        for k, v in record.items():
                            if v and str(v).upper() not in ["N/A", "NA", "NONE", ""]:
                                rec[k] = v
                        if rec:
                            results.append(rec)
    elif query_type == "TG_LOOKUP":
        tg_data = get_ci(data, "data", "Data") or {}
        if isinstance(tg_data, dict):
            results.append({
                "Owner Number": get_ci(tg_data, "Owner\u2260Num", "Owner≠Num", "OwnerNum") or "N/A",
                "Telegram ID": get_ci(tg_data, "TG -ID", "TG-ID", "TelegramID") or "N/A",
                "Country": get_ci(tg_data, "Country") or "N/A"
            })
    elif query_type == "VEHICLE_INFO":
        res_obj = get_ci(data, "result", "Result") or {}
        fields = get_ci(res_obj, "fields", "Fields") or {}
        if isinstance(fields, dict):
            results.append({k.replace("_", " ").title(): v for k, v in fields.items() if v})
    elif query_type == "AADHAAR":
        res_obj = get_ci(data, "result", "Result") or {}
        records = get_ci(res_obj, "records", "Records") or []
        if isinstance(records, list):
            for rec in records:
                clean = {}
                for k, v in rec.items():
                    if v and str(v).upper() not in ["N/A", "NA", "NONE", ""]:
                        clean[k.replace("_", " ").title()] = v
                if clean:
                    results.append(clean)
    elif query_type == "FAMILY":
        res_obj = get_ci(data, "result", "Result") or {}
        fields = get_ci(res_obj, "fields", "Fields") or {}
        if isinstance(fields, dict):
            clean = {}
            for k, v in fields.items():
                if v and str(v).upper() not in ["N/A", "NA", "NONE", ""]:
                    clean[k.replace("_", " ").title()] = v
            if clean:
                results.append(clean)

    return results

def generate_html_report(query_type, display_query, records, raw_data):
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    title = "Number Lookup" if query_type == "MOBILE" else query_type.replace("_", " ").title()

    clean_records = []
    if records:
        for rec in records:
            if list(rec.keys()) == ["Raw Data"]:
                try:
                    parsed = json.loads(rec["Raw Data"])
                    clean_records.extend(flatten_json_to_records(parsed, query_type))
                except Exception:
                    clean_records.append(rec)
            else:
                clean_records.append(rec)
    else:
        try:
            parsed = json.loads(raw_data) if isinstance(raw_data, str) else raw_data
            clean_records.extend(flatten_json_to_records(parsed, query_type))
        except Exception:
            clean_records.append({"Raw Data": str(raw_data)[:1500]})

    if not clean_records:
        clean_records = [{"Info": "No structured data available."}]

    rows_html = ""
    for idx, rec in enumerate(clean_records, 1):
        fields_html = ""
        for k, v in rec.items():
            if str(v).strip() and str(v).upper() not in ["N/A", "NA", "NONE", ""]:
                val_class = "val highlight" if any(x in k.lower() for x in ["phone", "mobile", "document", "passport", "aadhaar", "email", "number"]) else "val"
                fields_html += f'<div class="field"><span class="key">{k}</span><span class="{val_class}">{v}</span></div>'
        rows_html += (
            f'<details class="record" open>'
            f'<summary><span class="rec-title">Record {idx}</span>'
            f'<span class="rec-count">{len(rec)} fields</span></summary>'
            f'<div class="fields">{fields_html}</div></details>'
        )

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PRIVATE OSINT - {title}</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; font-family: 'Segoe UI', Roboto, Arial, sans-serif; }}
body {{ background:#0b1426; color:#e5ecf6; padding:18px; }}
.topbar {{ background:linear-gradient(90deg,#123a5c,#0d2a47); border-radius:14px; padding:18px 20px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; border:1px solid #1f4a73; box-shadow:0 4px 18px rgba(0,0,0,.4); }}
.topbar h1 {{ font-size:20px; font-weight:700; letter-spacing:.5px; }}
.topbar .meta {{ font-size:12.5px; color:#a9c6e4; text-align:right; }}
.container {{ max-width:1000px; margin:16px auto; }}
details.record {{ background:#10233d; border:1px solid #1f4a73; border-radius:12px; margin-bottom:14px; overflow:hidden; box-shadow:0 2px 10px rgba(0,0,0,.35); }}
details.record summary {{ cursor:pointer; padding:12px 16px; background:#15365a; display:flex; justify-content:space-between; align-items:center; font-weight:600; color:#eaf3ff; list-style:none; }}
details.record summary::-webkit-details-marker {{ display:none; }}
details.record summary .rec-count {{ font-size:12px; color:#9dc0e2; font-weight:500; }}
.fields {{ padding:6px 16px 14px; }}
.field {{ display:flex; flex-wrap:wrap; gap:6px; padding:9px 0; border-bottom:1px solid rgba(255,255,255,0.06); }}
.field:last-child {{ border-bottom:none; }}
.key {{ color:#8fb7dd; font-size:13px; min-width:180px; flex:0 0 180px; }}
.val {{ color:#ffffff; font-size:14px; word-break:break-word; flex:1; }}
.val.highlight {{ color:#4dffb8; font-weight:600; }}
.footer {{ margin-top:18px; padding:14px 16px; background:#0d2138; border:1px solid #1f4a73; border-radius:12px; text-align:center; font-size:13px; color:#a9c6e4; }}
.footer b {{ color:#6ec2ff; }}
.watermark {{ font-size:11px; color:#54708a; margin-top:4px; }}
.no-data {{ padding:18px; color:#ff6b6b; font-weight:600; white-space:pre-wrap; }}
@media(max-width:600px) {{ .key {{ flex:0 0 100%; min-width:100%; }} .topbar {{ flex-direction:column; align-items:flex-start; }} .topbar .meta {{ text-align:left; }} }}
</style>
</head>
<body>
<div class="container">
  <div class="topbar">
    <h1>{title} | REPORT</h1>
    <div class="meta">Search: {display_query} &middot; {len(clean_records)} records &middot; {now} IST</div>
  </div>
  {rows_html}
  <div class="footer">
    <b>PRIVATE OSINT</b> &middot; By <b>Osama</b><br>
    <span class="watermark">This report is auto-generated and confidential. Do not share.</span>
  </div>
</div>
</body>
</html>'''
    fname = f"Report_{query_type}_{random.randint(1000,9999)}.html"
    with open(fname, "w", encoding="utf-8") as f:
        f.write(html)
    return fname
    @bot.message_handler(func=lambda message: message.text == "👑 ADMIN PANEL" and is_admin(message.from_user.id))
def show_admin_panel(message):
    bot.reply_to(message, f"<pre>👑 {OWNER_NAME.upper()} CONTROL PANEL\n{LINE}\nSelect an action below:</pre>", parse_mode='HTML', reply_markup=admin_panel_menu())

@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_") or call.data.startswith("api_"))
def admin_callbacks(call):
    if not is_admin(call.from_user.id):
        return
    action = call.data.split("_")[1]
    bot.clear_step_handler_by_chat_id(call.message.chat.id)

    if call.data == "adm_toggle_main":
        BOT_STATUS["maintenance"] = not BOT_STATUS["maintenance"]
        status = "ON (Users blocked)" if BOT_STATUS["maintenance"] else "OFF (Users allowed)"
        bot.answer_callback_query(call.id, f"Maintenance Mode is now {status}")
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=admin_panel_menu())
    elif call.data == "adm_toggle_bypass":
        FAKE_BYPASS["active"] = not FAKE_BYPASS["active"]
        status = "ON (Fake Report visible)" if FAKE_BYPASS["active"] else "OFF (All Protected)"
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
            role = ""
            if str(uid) == YOUR_CHAT_ID: role = "(OWNER)"
            elif str(uid) == CO_OWNER_ID: role = "(CO-OWNER)"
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
    if not is_admin(message.from_user.id): return
    success = 0
    for uid in ALLOWED_USERS:
        try:
            sent_msg = bot.send_message(uid, f"<pre>📢 ADMIN BROADCAST\n{LINE}\n{message.text}\n{LINE}</pre>", parse_mode='HTML')
            bot.pin_chat_message(chat_id=uid, message_id=sent_msg.message_id, disable_notification=True)
            success += 1
        except: pass
    bot.reply_to(message, f"<pre>✅ Broadcast sent & pinned to {success} users.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))

def process_addcredit(message):
    if not is_admin(message.from_user.id): return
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
    if not is_admin(message.from_user.id): return
    try:
        amount = int(message.text)
        code = generate_code()
        REDEEM_CODES[code] = amount
        bot.reply_to(message, f"<pre>🎟️ CODE: {code}\nVALUE: {amount} Credits</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))
    except: bot.reply_to(message, "<pre>❌ Invalid amount.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))

def process_allow(message):
    if not is_admin(message.from_user.id): return
    new_id = message.text.strip()
    if new_id not in ALLOWED_USERS:
        ALLOWED_USERS.append(new_id)
        bot.reply_to(message, f"<pre>✅ User {new_id} allowed.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))
    else: bot.reply_to(message, "<pre>⚠️ User already allowed.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))

def process_remove(message):
    if not is_admin(message.from_user.id): return
    rem_id = message.text.strip()
    if rem_id in ALLOWED_USERS and rem_id != YOUR_CHAT_ID and rem_id != CO_OWNER_ID:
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
    if BOT_STATUS["maintenance"] and not is_admin(message.from_user.id):
        return bot.reply_to(message, f"<pre>{LINE}\n🚧 BOT UNDER MAINTENANCE 🚧\n{LINE}\nOur systems are currently being updated.\nPlease try again later.\n{LINE}</pre>", parse_mode='HTML')
    user_id = str(message.from_user.id)
    if message.text == "📖 How to Use":
        text = f"<pre>📖 SYSTEM MANUAL\n{LINE}\n[1] Select a feature from the menu.\n[2] Send the required info.\n[3] Cost: 1 credit per success.\n[4] Use Daily Claim for free credits.\n[5] Reports auto-delete in 60s.\n{LINE}\nSUPPORT: {OWNER_NAME}</pre>"
        bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id))
    elif message.text == "🛒 Buy Credits":
        text = f"<pre>🛒 BUY CREDITS\n{LINE}\nStatus : AVAILABLE\nMethod : Manual Contact\n{LINE}\n👉 Click the button below to message {OWNER_NAME}.</pre>"
        bot.reply_to(message, text, parse_mode='HTML', reply_markup=result_menu())
    elif message.text == "🎁 Daily Claim":
        if user_id in ADMIN_IDS or user_id == PAID_USER_ID:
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
@bot.message_handler(func=lambda message: message.text.startswith("✅") or message.text.startswith("🔴"))
def prompt_search(message):
    if not is_authorized(message.from_user.id): return send_access_denied(message)
    if BOT_STATUS["maintenance"] and not is_admin(message.from_user.id):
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
        text = f"<pre>🧠 TG → NUMBER\n{LINE}\nSend Telegram ID, Username (e.g. @username) or Link:\n\n⚠️ <i>Note: Daily limit is 500 searches.</i></pre>"
        bot.register_next_step_handler(bot.reply_to(message, text, parse_mode='HTML', reply_markup=main_menu(user_id)), process_api_request, "TG_LOOKUP", TG_LOOKUP_APIS)

def process_api_request(message, query_type, apis):
    user_id = str(message.from_user.id)
    user_name = message.from_user.first_name if message.from_user.first_name else "Unknown User"
    if not is_authorized(user_id): return send_access_denied(message)
    if BOT_STATUS["maintenance"] and not is_admin(user_id):
        return bot.reply_to(message, f"<pre>{LINE}\n🚧 BOT UNDER MAINTENANCE 🚧\n{LINE}\nPlease try again later.\n{LINE}</pre>", parse_mode='HTML')

    query = message.text.strip()
    if query.startswith('/') or query.startswith("✅") or query.startswith("🔴") or query in ["📖 How to Use", "🛒 Buy Credits", "🎁 Daily Claim", "📊 My Credits", "🎟️ Redeem Code", "👑 ADMIN PANEL"]:
        if query.startswith("✅") or query.startswith("🔴"):
            ACTIVE_STATES[user_id] = None
            prompt_search(message)
        else:
            ACTIVE_STATES[user_id] = None
            bot.clear_step_handler(message)
        return

    if user_id not in ADMIN_IDS and user_id != PAID_USER_ID:
        credits = get_user_credits(user_id)
        if credits < 1:
            ACTIVE_STATES[user_id] = None
            return bot.reply_to(message, "<pre>❌ ERROR: INSUFFICIENT CREDITS.\nYou need 1 credit to search.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))

    last_search = PER_USER_LAST_SEARCH.get(user_id, 0)
    if time.time() - last_search < 3:
        wait_sec = int(3 - (time.time() - last_search)) + 1
        ACTIVE_STATES[user_id] = None
        return bot.reply_to(message, f"<pre>⏳ COOLDOWN\n{LINE}\nPlease wait {wait_sec}s before next search.\n{LINE}</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
    PER_USER_LAST_SEARCH[user_id] = time.time()

    if query_type == "MOBILE":
        clean_num = query.replace("+91", "").replace("+", "").replace(" ", "").strip()
        if len(clean_num) == 12 and clean_num.startswith("91"):
            clean_num = clean_num[2:]
        if clean_num in HONEYPOT_NUMBERS:
            if not FAKE_BYPASS["active"] or not is_admin(user_id):
                ACTIVE_STATES[user_id] = None
                if not is_admin(user_id):
                    t = time.strftime("%Y-%m-%d %H:%M:%S")
                    alert = f"<pre>🚨 RESTRICTED SEARCH ATTEMPT 🚨\n{LINE}\n👤 NAME : {user_name}\n🆔 ID : {user_id}\n🔍 TRIED: {query}\n⏰ TIME : {t}\n{LINE}</pre>"
                    notify_admins(alert)
                return bot.reply_to(message, "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))
            msg = bot.send_message(message.chat.id, f"<pre>⚡ SEARCHING MOBILE:\n{LINE}\nTARGET: {query}\n<code>[■□□□□□□□□□] INITIALIZING...</code></pre>", parse_mode='HTML')
            threading.Thread(target=animate_progress, args=(message.chat.id, msg.message_id, "MOBILE", query), daemon=True).start()
            time.sleep(6.5)
            ANIMATE_STOP[msg.message_id] = True
            data = FAKE_DATA
            report = f"<pre>PRIVATE OSINT REPORT\n{LINE}\nQUERY : {query}\nTYPE : MOBILE\n{LINE}\n"
            report += f"--- RECORD 1 ---\n"
            report += f"👤 Full Name : {data['name']}\n"
            report += f"👨 Father's Name : {data['father']}\n"
            report += f"📱 Phone : 91{data['mobile']}\n"
            report += f"📞 Mobile 2 : 91{data['mobile2']}\n"
            report += f"🪪 Document Number : {data['aadhaar']}\n"
            report += f"🌐 Network / Region : {data['circle']}\n"
            report += f"🏠 Address : {data['address']}\n"
            report += f"\n--- RECORD 2 (DATA-2) ---\n"
            report += f"📧 Email : {data['email']}\n"
            report += f"📱 Phone : 91{data['mobile']}\n"
            report += f"📅 Reg Date : {data['reg_date']}\n"
            report += f"🌍 IP : {data['ip']}\n"
            report += f"{LINE}\nBy : Osama\n{LINE}\n⚠️ AUTO-DELETE IN 60s.\n</pre>"
            sent_msg = bot.send_message(message.chat.id, report, parse_mode='HTML', reply_markup=result_menu())
            threading.Thread(target=delete_message_later, args=(message.chat.id, sent_msg.message_id, 60)).start()
            bot.delete_message(message.chat.id, msg.message_id)
            ACTIVE_STATES[user_id] = None
            return
        if not is_admin(user_id) and clean_num in PROTECTED_NUMBERS:
            ACTIVE_STATES[user_id] = None
            t = time.strftime("%Y-%m-%d %H:%M:%S")
            alert = f"<pre>🚨 RESTRICTED SEARCH ATTEMPT 🚨\n{LINE}\n👤 NAME : {user_name}\n🆔 ID : {user_id}\n🔍 TRIED: {query}\n⏰ TIME : {t}\n{LINE}</pre>"
            notify_admins(alert)
            return bot.reply_to(message, "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))

    elif query_type == "TG_LOOKUP":
        if not is_admin(user_id):
            clean_query = query.replace("@", "").replace("https://t.me/", "").strip()
            if clean_query in PROTECTED_CHAT_IDS:
                ACTIVE_STATES[user_id] = None
                t = time.strftime("%Y-%m-%d %H:%M:%S")
                alert = f"<pre>🚨 RESTRICTED SEARCH ATTEMPT 🚨\n{LINE}\n👤 NAME : {user_name}\n🆔 ID : {user_id}\n🔍 TRIED: {query}\n⏰ TIME : {t}\n{LINE}</pre>"
                notify_admins(alert)
                return bot.reply_to(message, "<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", parse_mode='HTML', reply_markup=main_menu(user_id))

    formatted_query = query
    if query_type == "MOBILE":
        formatted_query = query.replace("+91", "").replace("+", "").replace(" ", "").strip()
        if len(formatted_query) == 12 and formatted_query.startswith("91"):
            formatted_query = formatted_query[2:]
    msg = bot.send_message(message.chat.id, f"<pre>⚡ SEARCHING {query_type}:\n{LINE}\nTARGET: {query}\n<code>[■□□□□□□□□□] INITIALIZING...</code></pre>", parse_mode='HTML')
    threading.Thread(target=animate_progress, args=(message.chat.id, msg.message_id, query_type, query), daemon=True).start()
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
    records_for_html = []
    rate_limit_hit = False
    record_counter = 1

    for api in apis:
        if not API_STATUS.get(query_type, True): break
        try:
            final_url_query = formatted_query if query_type == "MOBILE" else query
            url = api["url"].format(final_url_query)
            headers = {
                'User-Agent': 'Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'en-US,en;q=0.9'
            }
            res = None
            for attempt in range(3):
                try:
                    res = requests.get(url, headers=headers, timeout=25)
                    if res.status_code == 429:
                        time.sleep(3)
                        continue
                    if res.status_code != 200:
                        time.sleep(2)
                        continue
                    break
                except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
                    time.sleep(2)
                    continue

            if res is None:
                print(f"API FAILED (None): {url}")
                AUTO_DISABLE_TRACK[query_type] = AUTO_DISABLE_TRACK.get(query_type, 0) + 1
                if AUTO_DISABLE_TRACK[query_type] >= 3:
                    auto_disable_api(query_type, "Service Temporarily Unavailable")
                    threading.Timer(120, lambda k=query_type: API_STATUS.update({k: True})).start()
                continue

            if res.status_code == 429:
                rate_limit_hit = True
                break
            elif res.status_code != 200:
                print(f"API STATUS {res.status_code} | URL: {url} | RESP: {res.text[:200]}")
                AUTO_DISABLE_TRACK[query_type] = AUTO_DISABLE_TRACK.get(query_type, 0) + 1
                if AUTO_DISABLE_TRACK[query_type] >= 3:
                    auto_disable_api(query_type, "Service Temporarily Unavailable")
                    threading.Timer(120, lambda k=query_type: API_STATUS.update({k: True})).start()
                continue

            try: data = res.json()
            except Exception: data = res.text
            print(f"API OK: {url} | DATA: {str(data)[:300]}")
            if isinstance(data, dict) or isinstance(data, list):
                response_str = str(data).lower()
                if any(x in response_str for x in ["limit reached", "maximum limit", "exceeded", "quota", "max limit", "today request limit"]):
                    rate_limit_hit = True
                    break
                if any(x in response_str for x in ["under maintenance", "maintenance mode", "service unavailable", "system is under", "server error"]):
                    AUTO_DISABLE_TRACK[query_type] = AUTO_DISABLE_TRACK.get(query_type, 0) + 1
                    if AUTO_DISABLE_TRACK[query_type] >= 3:
                        auto_disable_api(query_type, "Service Temporarily Unavailable")
                        threading.Timer(120, lambda k=query_type: API_STATUS.update({k: True})).start()
                    continue

                status_val = str(get_ci(data, "status", "Status") or "").lower() if isinstance(data, dict) else ""
                if status_val == "ok": status_val = "success"

                if query_type == "TG_LOOKUP" and isinstance(data, dict) and status_val == "success":
                    tg_data = get_ci(data, "data", "Data") or {}
                    owner_num = get_ci(tg_data, "Owner\u2260Num", "Owner≠Num", "OwnerNum") or "N/A"
                    tg_id = get_ci(tg_data, "TG -ID", "TG-ID", "TelegramID") or "N/A"
                    country = get_ci(tg_data, "Country") or "N/A"
                    if not is_admin(user_id) and (str(owner_num) in PROTECTED_NUMBERS or str(tg_id) in PROTECTED_CHAT_IDS):
                        ACTIVE_STATES[user_id] = None
                        ANIMATE_STOP[msg.message_id] = True
                        return bot.edit_message_text(text="<pre>🚫 PROTECTED IDENTITY\n" + LINE + "\nThis identity is protected under Osama OSINT Protocol. Don't be over smart.</pre>", chat_id=message.chat.id, message_id=msg.message_id, parse_mode='HTML', reply_markup=result_menu())
                    rec = {"Owner Number": owner_num, "Telegram ID": tg_id if tg_id != 'N/A' else query, "Country": country}
                    records_for_html.append(rec)
                    formatted = f"--- RECORD {record_counter} ---\n📱 Owner Number : {owner_num}\n🆔 Telegram ID : {tg_id if tg_id != 'N/A' else query}\n🌍 Country : {country}\n"
                    all_api_data.append(formatted); found_any = True; record_counter += 1
                elif query_type == "VEHICLE_INFO" and isinstance(data, dict):
                    res_obj = get_ci(data, "result", "Result") or {}
                    fields = get_ci(res_obj, "fields", "Fields") or {}
                    if fields:
                        rec = {}
                        for k in ["owner", "reg", "make_model", "fuel", "reg_date", "address", "insurance"]:
                            val = get_ci(fields, k, k.replace("_", " "))
                            if val: rec[k.replace("_", " ").title()] = val
                        records_for_html.append(rec)
                        formatted = f"--- RECORD {record_counter} ---\n"
                        for k, v in rec.items():
                            formatted += f"• {k}: {v}\n"
                        all_api_data.append(formatted); found_any = True; record_counter += 1
                elif query_type == "AADHAAR" and isinstance(data, dict):
                    res_obj = get_ci(data, "result", "Result") or {}
                    records = get_ci(res_obj, "records", "Records") or []
                    for record in records:
                        rec = {}
                        name = get_ci(record, "owner_name", "Full Name") or 'N/A'
                        father = get_ci(record, "Father's Name", "father_name", "Father") or 'N/A'
                        mobile = get_ci(record, "mobile_no", "Mobile", "Phone") or 'N/A'
                        alt_mobile = get_ci(record, "alt_mobile", "Alt Mobile") or 'N/A'
                        aadhaar = get_ci(record, "aadhar_card_no", "Aadhaar", "Document Number") or 'N/A'
                        circle = get_ci(record, "circle", "Circle") or 'N/A'
                        address = get_ci(record, "address", "Address", "Adres") or 'N/A'
                        rec["Name"] = name
                        rec["Father"] = father
                        rec["Mobile"] = mobile
                        rec["Alt Mobile"] = alt_mobile
                        rec["Aadhaar"] = aadhaar
                        rec["Circle"] = circle
                        rec["Address"] = address
                        for extra_key in ["husband_name", "wife_name", "mother_name"]:
                            ev = get_ci(record, extra_key)
                            if ev: rec[extra_key.replace("_", " ").title()] = ev
                        records_for_html.append(rec)
                        formatted = f"--- RECORD {record_counter} ---\n"
                        formatted += f"👤 Name: {name}\n👨 Father: {father}\n"
                        for ek, ev in rec.items():
                            if ek not in ["Name", "Father"]:
                                formatted += f"• {ek}: {ev}\n"
                        all_api_data.append(formatted); found_any = True; record_counter += 1
                elif query_type == "FAMILY" and isinstance(data, dict):
                    res_obj = get_ci(data, "result", "Result") or {}
                    fields = get_ci(res_obj, "fields", "Fields") or {}
                    if fields:
                        rec = {"Aadhaar": get_ci(fields, "aadhaar_mask", "Aadhaar") or 'N/A', "Address": get_ci(fields, "full_address", "Address") or 'N/A', "Family Count": get_ci(fields, "family_count", "Family Count") or 'N/A'}
                        formatted = f"--- RECORD {record_counter} ---\n🆔 Aadhaar: {rec['Aadhaar']}\n🏠 Address: {rec['Address']}\n👥 Family Count: {rec['Family Count']}\n"
                        fc = int(rec["Family Count"]) if str(rec["Family Count"]).isdigit() else 1
                        for i in range(1, fc + 1):
                            suffix = "" if i == 1 else f"_{i}"
                            name = get_ci(fields, f'name{suffix}', f'Name{suffix}') or 'N/A'
                            status = str(get_ci(fields, f'e_kyc_status{suffix}', f'Ekyc Status{suffix}') or 'N/A').replace("\\u2705", "✅")
                            if name != 'N/A':
                                rec[f"Member {i}"] = name
                                formatted += f"👤 Member {i}: {name} ({status})\n"
                        records_for_html.append(rec)
                        all_api_data.append(formatted); found_any = True; record_counter += 1
                elif query_type == "MOBILE" and isinstance(data, dict):
                    main_records = get_ci(data, "Main_Records", "main_records") or []
                    parsed_any = False
                    for record in main_records:
                         if not isinstance(record, dict): continue
                        full_name = get_ci(record, 'name', 'Full Name', 'Name') or 'N/A'
                        father_name = get_ci(record, 'fname', "Father's Name", 'father_name', 'Father') or 'N/A'
                        primary_phone = get_ci(record, 'mobile', 'Phone', 'Mobile', 'Mobile 1') or 'N/A'
                        address = get_ci(record, 'address', 'Adres', 'Address') or 'N/A'
                        doc_num = get_ci(record, 'id', 'Document Number', 'Passportnumber', 'Aadhaar', 'Document') or 'N/A'
                        network = get_ci(record, 'circle', 'Network / Region', 'Network', 'Region') or 'N/A'
                        alt_val = get_ci(record, 'alt', 'Alt Mobile')
                        email_val = get_ci(record, 'email', 'Email', 'Mail')
                        rec = {}
                        rec["Full Name"] = full_name
                        rec["Father's Name"] = father_name
                        rec["Phone"] = primary_phone
                        if alt_val and str(alt_val).upper() not in ['N/A', 'NA', 'NONE', 'NULL', '']:
                            rec["Alt Mobile"] = alt_val
                        if email_val and str(email_val).upper() not in ['N/A', 'NA', 'NONE', 'NULL', '']:
                            rec["Email"] = email_val
                        rec["Document Number"] = doc_num
                        rec["Network / Region"] = network
                        rec["Address"] = address
                        records_for_html.append(rec)
                        formatted = f"--- RECORD {record_counter} ---\n"
                        formatted += f"👤 Full Name: {full_name}\n"
                        formatted += f"👨 Father's Name: {father_name}\n"
                        formatted += f"📱 Phone: {primary_phone}\n"
                        if "Alt Mobile" in rec:
                            formatted += f"📞 Alt Mobile: {rec['Alt Mobile']}\n"
                        if "Email" in rec:
                            formatted += f"📧 Email: {rec['Email']}\n"
                        formatted += f"🪪 Document Number: {doc_num}\n"
                        formatted += f"🌐 Network / Region: {network}\n"
                        formatted += f"🏠 Address: {address}\n"
                        all_api_data.append(formatted); found_any = True; record_counter += 1
                        parsed_any = True

                    if not parsed_any:
                        inner = get_ci(data, "Data", "data") or {}
                        main_part = get_ci(inner, "Main\u2260details", "Main≠details", "Maindetails", "Main") or {}
                        details = get_ci(main_part, "Details", "details") or []
                        for record in details:
                            if not isinstance(record, dict): continue
                            rec = {}
                            full_name = get_ci(record, 'Full Name', 'Name') or 'N/A'
                            father_name = get_ci(record, "Father's Name", "father_name", "Father") or 'N/A'
                            primary_phone = get_ci(record, 'Phone', 'Mobile', 'Mobile 1') or 'N/A'
                            address = get_ci(record, 'Adres', 'Address') or 'N/A'
                            doc_num = get_ci(record, 'Document Number', 'Passportnumber', 'Aadhaar', 'Document') or 'N/A'
                            network = get_ci(record, 'Network / Region', 'Network', 'Region') or 'N/A'
                            alt_mobiles = []
                            for k, v in record.items():
                                kl = str(k).lower()
                                if ("mobile" in kl or "phone" in kl) and v and str(v) != str(primary_phone) and str(v).upper() not in ['N/A', 'NA', 'NONE', '']:
                                    if str(v) not in alt_mobiles:
                                        alt_mobiles.append(str(v))
                            rec["Full Name"] = full_name
                            rec["Father's Name"] = father_name
                            rec["Phone"] = primary_phone
                            if alt_mobiles:
                                rec["Alt Mobiles"] = ", ".join(alt_mobiles)
                            rec["Document Number"] = doc_num
                            rec["Network / Region"] = network
                            rec["Address"] = address
                            records_for_html.append(rec)
                            formatted = f"--- RECORD {record_counter} ---\n"
                            formatted += f"👤 Full Name: {full_name}\n"
                            formatted += f"👨 Father's Name: {father_name}\n"
                            formatted += f"📱 Phone: {primary_phone}\n"
                            if alt_mobiles:
                                formatted += f"📞 Alt Mobiles: {', '.join(alt_mobiles)}\n"
                            formatted += f"🪪 Document Number: {doc_num}\n"
                            formatted += f"🌐 Network / Region: {network}\n"
                            formatted += f"🏠 Address: {address}\n"
                            all_api_data.append(formatted); found_any = True; record_counter += 1

                        data2_part = get_ci(inner, "Data-2", "data-2", "Data2") or {}
                        details2 = get_ci(data2_part, "Details", "details") or []
                        for record in details2:
                            if not isinstance(record, dict): continue
                            rec = {}
                            email = get_ci(record, 'Email', 'Mail') or 'N/A'
                            phone = get_ci(record, 'Phone', 'Mobile') or 'N/A'
                            address = get_ci(record, 'Adres', 'Address', 'Country') or 'N/A'
                            reg_date = get_ci(record, 'Thedateofregistration', 'Reg Date') or 'N/A'
                            ip_val = get_ci(record, 'Ip', 'IP') or 'N/A'
                            if email != 'N/A': rec["Email"] = email
                            if phone != 'N/A': rec["Phone"] = phone
                            if address != 'N/A': rec["Address"] = address
                            if reg_date != 'N/A': rec["Reg Date"] = reg_date
                            if ip_val != 'N/A': rec["IP"] = ip_val
                            if rec:
                                records_for_html.append(rec)
                                formatted = f"--- RECORD {record_counter} (DATA-2) ---\n"
                                if email != 'N/A': formatted += f"📧 Email: {email}\n"
                                if phone != 'N/A': formatted += f"📱 Phone: {phone}\n"
                                if address != 'N/A': formatted += f"🏠 Address: {address}\n"
                                if reg_date != 'N/A': formatted += f"📅 Reg Date: {reg_date}\n"
                                if ip_val != 'N/A': formatted += f"🌍 IP: {ip_val}\n"
                                all_api_data.append(formatted); found_any = True; record_counter += 1
                else:
                    json_str = json.dumps(data, indent=2)
                    clean_lines = [line for line in json_str.split('\n') if not any(x in line.lower() for x in ["ronak", "powered", "support", "api_developer", "proportalx", "timestamp", "requests today", "request limit", "response_time", "relevance_score", "source", "row_id"])]
                    clean_json = '\n'.join(clean_lines)
                    if len(clean_json) > 20 and "error" not in clean_json.lower():
                        all_api_data.append(f"--- RECORD {record_counter} ---\n{clean_json[:1500]}")
                        records_for_html.append({"Raw Data": clean_json[:1500]})
                        found_any = True; record_counter += 1
            else:
                if len(str(data)) > 20 and "error" not in str(data).lower():
                    all_api_data.append(f"--- RECORD {record_counter} ---\n{str(data)[:2000]}")
                    records_for_html.append({"Raw Data": str(data)[:2000]})
                    found_any = True; record_counter += 1
        except Exception as e:
            print(f"API EXCEPTION: {e}")
            AUTO_DISABLE_TRACK[query_type] = AUTO_DISABLE_TRACK.get(query_type, 0) + 1
            if AUTO_DISABLE_TRACK[query_type] >= 3:
                auto_disable_api(query_type, "Service Temporarily Unavailable")
                threading.Timer(120, lambda k=query_type: API_STATUS.update({k: True})).start()
            continue

    AUTO_DISABLE_TRACK[query_type] = 0

    if records_for_html and not all_api_data:
        all_api_data.append("--- RECORD 1 ---\n" + str(records_for_html[0])[:1500])

    if rate_limit_hit and not found_any:
        ACTIVE_STATES[user_id] = None
        ANIMATE_STOP[msg.message_id] = True
        if not is_admin(user_id):
            t = time.strftime("%Y-%m-%d %H:%M:%S")
            alert = f"<pre>🚨 RATE LIMIT ATTEMPT 🚨\n{LINE}\n👤 NAME : {user_name}\n🆔 ID : {user_id}\n🔍 TRIED: {display_query}\n⚙️ TYPE : {query_type}\n⏰ TIME : {t}\n{LINE}</pre>"
            notify_admins(alert)
        return bot.edit_message_text(text=f"<pre>🚫 RATE LIMIT REACHED\n{LINE}\nTARGET : {display_query}\nSTATUS : Today's search limit reached for this feature.\n\n👉 Please try again tomorrow.</pre>", chat_id=message.chat.id, message_id=msg.message_id, parse_mode='HTML', reply_markup=result_menu())

    if found_any:
        if user_id not in ADMIN_IDS and user_id != PAID_USER_ID:
            current_credits = get_user_credits(user_id)
            update_user_credits(user_id, current_credits - 1)
        today_str = time.strftime("%Y-%m-%d")
        cursor.execute("SELECT COUNT(*) FROM search_history WHERE query_type='TG_LOOKUP' AND timestamp LIKE ?", (f"{today_str}%",))
        today_count = cursor.fetchone()[0]
        report = f"<pre>PRIVATE OSINT REPORT\n{LINE}\nQUERY : {display_query}\nTYPE : {query_type}\n{LINE}\n" + "\n\n".join(all_api_data) + f"\n{LINE}\nBy : Osama\n"
        if query_type == "TG_LOOKUP": report += f"📊 Today's Searches: {today_count}\n"
        report += f"{LINE}\n⚠️ AUTO-DELETE IN 60s.\n</pre>"
        if len(report) > 4000: report = report[:3900] + "\n... [DATA TRUNCATED] ...\n</pre>"
        sent_msg = bot.send_message(message.chat.id, report, parse_mode='HTML', reply_markup=result_menu())
        threading.Thread(target=delete_message_later, args=(message.chat.id, sent_msg.message_id, 60)).start()
        ANIMATE_STOP[msg.message_id] = True
        bot.delete_message(message.chat.id, msg.message_id)
        ACTIVE_STATES[user_id] = None

        try:
            html_file = generate_html_report(query_type, display_query, records_for_html, "\n".join(all_api_data))
            doc_msg = bot.send_document(message.chat.id, open(html_file, "rb"), caption=f"<pre>🔍 Query : {display_query}\n⚙️ Type : {query_type}\n🌐 Open in browser for clean UI.</pre>", parse_mode='HTML')
            threading.Thread(target=delete_message_later, args=(message.chat.id, doc_msg.message_id, 60)).start()
            os.remove(html_file)
        except Exception as e:
            print(f"HTML ERROR: {e}")

        if not is_admin(user_id):
            log_text = f"<pre>🚨 NEW SEARCH (SUCCESS) 🚨\n{LINE}\n👤 NAME : {user_name}\n🆔 ID : {user_id}\n🔍 QUERY: {display_query}\n⚙️ TYPE : {query_type}\n{LINE}</pre>"
            notify_admins(log_text)
    else:
        ACTIVE_STATES[user_id] = None
        ANIMATE_STOP[msg.message_id] = True
        bot.edit_message_text(text=f"<pre>🔴 DATA NOT FOUND\n{LINE}\nTARGET : {display_query}\nSTATUS : NO RECORDS.\n\n✅ No credits deducted.</pre>", chat_id=message.chat.id, message_id=msg.message_id, parse_mode='HTML', reply_markup=result_menu())
        if not is_admin(user_id):
            log_text = f"<pre>🚨 NEW SEARCH (FAILED) 🚨\n{LINE}\n👤 NAME : {user_name}\n🆔 ID : {user_id}\n🔍 QUERY: {display_query}\n⚙️ TYPE : {query_type}\n{LINE}</pre>"
            notify_admins(log_text)
@bot.message_handler(func=lambda message: True)
def invalid_input(message):
    if message.text.startswith("✅") or message.text.startswith("🔴"):
        prompt_search(message)
    elif message.text in ["📖 How to Use", "🛒 Buy Credits", "🎁 Daily Claim", "📊 My Credits", "🎟️ Redeem Code"]:
        static_menus(message)
    elif message.text == "👑 ADMIN PANEL" and is_admin(message.from_user.id):
        show_admin_panel(message)
    else:
        if not is_authorized(message.from_user.id): return send_access_denied(message)
        bot.reply_to(message, "<pre>❌ ERROR: Unrecognized Command.\nUse the menu below.</pre>", parse_mode='HTML', reply_markup=main_menu(message.from_user.id))

app = Flask(__name__)
@app.route('/')
def home(): return "PRIVATE OSINT Bot Running!"

def run_web():
    try: app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 8080)))
    except Exception as e: print(f"Web error: {e}")

if __name__ == "__main__":
    print("Starting bot...")
    threading.Thread(target=run_web, daemon=True).start()
    try:
        bot.remove_webhook()
        time.sleep(2)
    except: pass
    while True:
        try: bot.polling(none_stop=True, timeout=60)
        except Exception as e: print(f"Poll error: {e}"); time.sleep(5)
