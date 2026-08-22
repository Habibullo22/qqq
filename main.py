import logging
from datetime import datetime

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from database import (
    init_database,
    save_user,
    get_user,
    get_balance,
    get_tariffs,
    get_tariff,
    create_vip_purchase,
    get_active_vip,
    create_payment,
    get_pending_payments,
    approve_payment,
    reject_payment,
    create_promo,
    use_promo,
    create_appeal,
    get_open_appeals,
    get_appeal,
    reply_appeal,
    get_statistics,
    add_balance,
    remove_balance,
    set_setting,
    get_setting,
    get_all_users,
    get_all_tariffs,
    update_tariff,
)

# =========================================================
# SOZLAMALAR
# =========================================================

BOT_TOKEN = "BOT_TOKENINGNI_SHU_YERGA"
ADMIN_ID = 123456789  # Telegram ID

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

# User vaqtinchalik holatlari
user_states = {}


# =========================================================
# YORDAMCHI FUNKSIYALAR
# =========================================================

def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


def money(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + " so'm"


def main_menu():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🎮 Server", callback_data="server"),
            InlineKeyboardButton("👑 VIP", callback_data="vip"),
        ],
        [
            InlineKeyboardButton("💰 Balans", callback_data="balance"),
            InlineKeyboardButton("💳 Balans to‘ldirish", callback_data="deposit"),
        ],
        [
            InlineKeyboardButton("📜 Xaridlarim", callback_data="purchases"),
            InlineKeyboardButton("🎁 Promokod", callback_data="promo"),
        ],
        [
            InlineKeyboardButton("🏆 Reyting", callback_data="rating"),
            InlineKeyboardButton("📢 Yangiliklar", callback_data="news"),
        ],
        [
            InlineKeyboardButton("👨‍💼 Admin bilan bog‘lanish", callback_data="appeal"),
        ],
        [
            InlineKeyboardButton("ℹ️ Qoidalar", callback_data="rules"),
        ],
    ])


def admin_menu():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("👥 Userlar", callback_data="admin_users"),
            InlineKeyboardButton("👑 VIP boshqarish", callback_data="admin_vip"),
        ],
        [
            InlineKeyboardButton("💰 Balanslar", callback_data="admin_balance"),
            InlineKeyboardButton("💳 To‘lovlar", callback_data="admin_payments"),
        ],
        [
            InlineKeyboardButton("🎁 Promokodlar", callback_data="admin_promos"),
            InlineKeyboardButton("📩 Murojaatlar", callback_data="admin_appeals"),
        ],
        [
            InlineKeyboardButton("📊 Statistika", callback_data="admin_stats"),
            InlineKeyboardButton("⚙️ Sozlamalar", callback_data="admin_settings"),
        ],
        [
            InlineKeyboardButton("📢 Xabar yuborish", callback_data="admin_broadcast"),
        ],
        [
            InlineKeyboardButton("⬅️ Asosiy menyu", callback_data="home"),
        ],
    ])


async def show_home(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🎮 <b>CS 1.6 SERVER BOT</b>\n\n"
        "Xush kelibsiz!\n"
        "Kerakli bo‘limni tanlang:"
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text,
            reply_markup=main_menu(),
            parse_mode="HTML",
        )
    else:
        await update.message.reply_text(
            text,
            reply_markup=main_menu(),
            parse_mode="HTML",
        )


# =========================================================
# /START
# =========================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    save_user(user)

    user_states.pop(user.id, None)

    if is_admin(user.id):
        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("👑 Admin panel", callback_data="admin"),
            ],
            [
                InlineKeyboardButton("🎮 User menyusi", callback_data="home"),
            ],
        ])

        await update.message.reply_text(
            "👋 Salom, admin!\n\nKerakli bo‘limni tanlang:",
            reply_markup=keyboard,
        )
        return

    await show_home(update, context)


# =========================================================
# VIP
# =========================================================

async def show_vip(query):
    tariffs = get_tariffs()

    if not tariffs:
        await query.edit_message_text(
            "👑 Hozircha VIP tariflar mavjud emas.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Orqaga", callback_data="home")]
            ]),
        )
        return

    buttons = []

    for tariff in tariffs:
        buttons.append([
            InlineKeyboardButton(
                f"{tariff['name']} — {money(tariff['price'])}",
                callback_data=f"vip_view:{tariff['id']}",
            )
        ])

    buttons.append([
        InlineKeyboardButton("⬅️ Orqaga", callback_data="home")
    ])

    await query.edit_message_text(
        "👑 <b>VIP TARIFLARI</b>\n\n"
        "O‘zingizga kerakli VIP tarifni tanlang:",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="HTML",
    )


async def vip_view(query, tariff_id):
    tariff = get_tariff(tariff_id)

    if not tariff:
        await query.answer("VIP topilmadi.", show_alert=True)
        return

    text = (
        f"👑 <b>{tariff['name']}</b>\n\n"
        f"💰 Narxi: <b>{money(tariff['price'])}</b>\n"
        f"⏳ Muddat: <b>{tariff['days']} kun</b>\n\n"
        f"📝 {tariff['description'] or 'VIP imkoniyatlari mavjud.'}"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🛒 Sotib olish",
                callback_data=f"vip_buy:{tariff_id}",
            )
        ],
        [
            InlineKeyboardButton(
                "⬅️ VIP tariflar",
                callback_data="vip",
            )
        ],
    ])

    await query.edit_message_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML",
    )


async def vip_buy(query, tariff_id):
    user_id = query.from_user.id
    tariff = get_tariff(tariff_id)

    if not tariff:
        await query.answer("VIP topilmadi.", show_alert=True)
        return

    balance = get_balance(user_id)

    if balance < tariff["price"]:
        await query.answer(
            "❌ Balansingiz yetarli emas.",
            show_alert=True,
        )

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "💳 Balans to‘ldirish",
                    callback_data="deposit",
                )
            ],
            [
                InlineKeyboardButton(
                    "⬅️ Orqaga",
                    callback_data=f"vip_view:{tariff_id}",
                )
            ],
        ])

        await query.edit_message_text(
            f"❌ <b>Balans yetarli emas.</b>\n\n"
            f"👑 VIP: {tariff['name']}\n"
            f"💰 Narxi: {money(tariff['price'])}\n"
            f"💵 Sizning balansingiz: {money(balance)}",
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        return

    purchase_id = create_vip_purchase(
        user_id,
        tariff_id,
    )

    if not purchase_id:
        await query.answer(
            "Xatolik yuz berdi.",
            show_alert=True,
        )
        return

    remove_balance(
        user_id,
        tariff["price"],
        f"{tariff['name']} sotib olish",
        purchase_id,
    )

    # Hozircha admin tasdig‘i kerak.
    # Keyin serverga avtomatik VIP berishni ulaymiz.

    await context_send_admin(
        query.get_bot(),
        (
            "🛒 <b>YANGI VIP BUYURTMA</b>\n\n"
            f"👤 User: @{query.from_user.username or 'username yo‘q'}\n"
            f"🆔 ID: <code>{user_id}</code>\n\n"
            f"👑 VIP: {tariff['name']}\n"
            f"💰 Summa: {money(tariff['price'])}\n"
            f"⏳ Muddat: {tariff['days']} kun\n"
            f"🧾 Buyurtma ID: <code>{purchase_id}</code>"
        ),
    )

    await query.edit_message_text(
        "✅ <b>Buyurtma qabul qilindi!</b>\n\n"
        f"👑 {tariff['name']}\n"
        f"💰 {money(tariff['price'])}\n"
        f"⏳ {tariff['days']} kun\n\n"
        "⏳ VIP berilishi kutilmoqda.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏠 Asosiy menyu", callback_data="home")]
        ]),
        parse_mode="HTML",
    )


async def context_send_admin(bot, text):
    try:
        await bot.send_message(
            chat_id=ADMIN_ID,
            text=text,
            parse_mode="HTML",
        )
    except Exception as e:
        logging.error(f"Admin xabar xatosi: {e}")


# =========================================================
# BALANCE
# =========================================================

async def show_balance(query):
    user_id = query.from_user.id
    balance = get_balance(user_id)
    vip = get_active_vip(user_id)

    text = (
        "💰 <b>MENING BALANSIM</b>\n\n"
        f"💵 Balans: <b>{money(balance)}</b>\n"
    )

    if vip:
        text += (
            f"\n👑 Aktiv VIP: <b>{vip['name']}</b>\n"
            f"⏳ Tugash: {vip['expires_at'][:19]}"
        )
    else:
        text += "\n👑 Aktiv VIP: Yo‘q"

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "💳 Balans to‘ldirish",
                callback_data="deposit",
            )
        ],
        [
            InlineKeyboardButton(
                "📜 Tarix",
                callback_data="transactions",
            )
        ],
        [
            InlineKeyboardButton(
                "⬅️ Orqaga",
                callback_data="home",
            )
        ],
    ])

    await query.edit_message_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML",
    )


# =========================================================
# DEPOSIT
# =========================================================

async def deposit_start(query):
    user_states[query.from_user.id] = "deposit_amount"

    await query.edit_message_text(
        "💳 <b>BALANS TO‘LDIRISH</b>\n\n"
        "💰 Qancha summa to‘ldirmoqchisiz?\n\n"
        "Masalan: <code>50000</code>",
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "❌ Bekor qilish",
                    callback_data="balance",
                )
            ]
        ]),
        parse_mode="HTML",
    )


async def create_deposit(update, amount):
    user_id = update.effective_user.id

    if amount <= 0:
        await update.message.reply_text(
            "❌ Summa noto‘g‘ri."
        )
        return

    payment_id = create_payment(
        user_id,
        amount,
        method="manual",
    )

    user_states.pop(user_id, None)

    card = get_setting(
        "card_number",
        "Karta raqami sozlanmagan",
    )

    owner = get_setting(
        "card_owner",
        "",
    )

    await update.message.reply_text(
        "💳 <b>TO‘LOV</b>\n\n"
        f"💰 Summa: <b>{money(amount)}</b>\n\n"
        f"💳 Karta: <code>{card}</code>\n"
        f"👤 Egasi: {owner}\n\n"
        "To‘lovni amalga oshirgach, "
        "chek/skrinshotni shu yerga yuboring.\n\n"
        f"🧾 To‘lov ID: <code>{payment_id}</code>",
        parse_mode="HTML",
    )

    await context_send_admin(
        update.get_bot(),
        (
            "💳 <b>YANGI TO‘LOV</b>\n\n"
            f"👤 User: @{update.effective_user.username or 'username yo‘q'}\n"
            f"🆔 ID: <code>{user_id}</code>\n"
            f"💰 Summa: <b>{money(amount)}</b>\n"
            f"🧾 To‘lov ID: <code>{payment_id}</code>"
        ),
    )


# =========================================================
# PROMO
# =========================================================

async def promo_start(query):
    user_states[query.from_user.id] = "promo"

    await query.edit_message_text(
        "🎁 <b>PROMOKOD</b>\n\n"
        "Promokodingizni yozing:",
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "❌ Bekor qilish",
                    callback_data="home",
                )
            ]
        ]),
        parse_mode="HTML",
    )


# =========================================================
# ADMIN PANEL
# =========================================================

async def show_admin(query):
    if not is_admin(query.from_user.id):
        await query.answer(
            "❌ Ruxsat yo‘q.",
            show_alert=True,
        )
        return

    await query.edit_message_text(
        "👑 <b>ADMIN PANEL</b>\n\n"
        "Kerakli bo‘limni tanlang:",
        reply_markup=admin_menu(),
        parse_mode="HTML",
    )


async def admin_stats(query):
    stats = get_statistics()

    text = (
        "📊 <b>STATISTIKA</b>\n\n"
        f"👥 Userlar: <b>{stats['total_users']}</b>\n"
        f"👑 Aktiv VIP: <b>{stats['total_vips']}</b>\n"
        f"💰 Tushum: <b>{money(stats['total_deposits'])}</b>\n"
        f"🎁 Promokod bonuslari: <b>{money(stats['total_promo'])}</b>"
    )

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "⬅️ Admin panel",
                    callback_data="admin",
                )
            ]
        ]),
        parse_mode="HTML",
    )


async def admin_users(query):
    users = get_all_users()

    text = (
        f"👥 <b>USERLAR</b>\n\n"
        f"Jami: <b>{len(users)}</b>\n\n"
    )

    for user in users[:20]:
        username = (
            f"@{user['username']}"
            if user["username"]
            else "username yo‘q"
        )

        text += (
            f"👤 {username}\n"
            f"🆔 <code>{user['telegram_id']}</code>\n"
            f"💰 {money(user['balance'])}\n\n"
        )

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "⬅️ Admin panel",
                    callback_data="admin",
                )
            ]
        ]),
        parse_mode="HTML",
    )


async def admin_vip(query):
    tariffs = get_all_tariffs()

    buttons = []

    for tariff in tariffs:
        status = "🟢" if tariff["active"] else "🔴"

        buttons.append([
            InlineKeyboardButton(
                f"{status} {tariff['name']} — {money(tariff['price'])}",
                callback_data=f"admin_tariff:{tariff['id']}",
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            "⬅️ Admin panel",
            callback_data="admin",
        )
    ])

    await query.edit_message_text(
        "👑 <b>VIP BOSHQARISH</b>\n\n"
        "O‘zgartirmoqchi bo‘lgan tarifni tanlang:",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="HTML",
    )


async def admin_tariff(query, tariff_id):
    tariff = get_tariff(tariff_id)

    if not tariff:
        await query.answer(
            "Tarif topilmadi.",
            show_alert=True,
        )
        return

    text = (
        f"👑 <b>{tariff['name']}</b>\n\n"
        f"💰 Narx: <b>{money(tariff['price'])}</b>\n"
        f"⏳ Muddat: <b>{tariff['days']} kun</b>\n"
        f"📝 {tariff['description']}\n\n"
        "Nimani o‘zgartiramiz?"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "💰 Narx",
                callback_data=f"edit_price:{tariff_id}",
            ),
            InlineKeyboardButton(
                "⏳ Muddat",
                callback_data=f"edit_days:{tariff_id}",
            ),
        ],
        [
            InlineKeyboardButton(
                "🟢/🔴 Aktivlik",
                callback_data=f"toggle_tariff:{tariff_id}",
            )
        ],
        [
            InlineKeyboardButton(
                "⬅️ VIP boshqarish",
                callback_data="admin_vip",
            )
        ],
    ])

    await query.edit_message_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML",
    )


async def admin_payments(query):
    payments = get_pending_payments()

    if not payments:
        text = "💳 <b>TO‘LOVLAR</b>\n\n⏳ Kutilayotgan to‘lovlar yo‘q."
        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "⬅️ Admin panel",
                    callback_data="admin",
                )
            ]
        ])

        await query.edit_message_text(
            text,
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        return

    buttons = []

    for payment in payments:
        buttons.append([
            InlineKeyboardButton(
                f"💳 #{payment['id']} — {money(payment['amount'])}",
                callback_data=f"payment:{payment['id']}",
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            "⬅️ Admin panel",
            callback_data="admin",
        )
    ])

    await query.edit_message_text(
        "💳 <b>KUTILAYOTGAN TO‘LOVLAR</b>",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="HTML",
    )


async def admin_payment(query, payment_id):
    from database import get_payment

    payment = get_payment(payment_id)

    if not payment:
        await query.answer(
            "To‘lov topilmadi.",
            show_alert=True,
        )
        return

    text = (
        "💳 <b>TO‘LOV</b>\n\n"
        f"🧾 ID: <code>{payment['id']}</code>\n"
        f"👤 User ID: <code>{payment['telegram_id']}</code>\n"
        f"💰 Summa: <b>{money(payment['amount'])}</b>\n"
        f"💳 Usul: {payment['method']}\n"
        f"📅 Sana: {payment['created_at']}"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ Tasdiqlash",
                callback_data=f"approve_payment:{payment_id}",
            ),
            InlineKeyboardButton(
                "❌ Rad etish",
                callback_data=f"reject_payment:{payment_id}",
            ),
        ],
        [
            InlineKeyboardButton(
                "⬅️ To‘lovlar",
                callback_data="admin_payments",
            )
        ],
    ])

    await query.edit_message_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML",
    )


async def admin_appeals(query):
    appeals = get_open_appeals()

    if not appeals:
        text = "📩 <b>MUROJAATLAR</b>\n\nYangi murojaatlar yo‘q."
        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "⬅️ Admin panel",
                    callback_data="admin",
                )
            ]
        ])

        await query.edit_message_text(
            text,
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        return

    buttons = []

    for appeal in appeals:
        buttons.append([
            InlineKeyboardButton(
                f"📩 #{appeal['id']} — {appeal['username'] or 'user'}",
                callback_data=f"appeal_view:{appeal['id']}",
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            "⬅️ Admin panel",
            callback_data="admin",
        )
    ])

    await query.edit_message_text(
        "📩 <b>YANGI MUROJAATLAR</b>",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="HTML",
    )


async def appeal_view(query, appeal_id):
    appeal = get_appeal(appeal_id)

    if not appeal:
        await query.answer(
            "Murojaat topilmadi.",
            show_alert=True,
        )
        return

    text = (
        f"📩 <b>MUROJAAT #{appeal['id']}</b>\n\n"
        f"👤 @{appeal['username'] or 'username yo‘q'}\n"
        f"🆔 <code>{appeal['telegram_id']}</code>\n"
        f"📅 {appeal['created_at']}\n\n"
        f"💬 <b>Xabar:</b>\n{appeal['message']}"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "💬 Javob berish",
                callback_data=f"reply_appeal:{appeal_id}",
            )
        ],
        [
            InlineKeyboardButton(
                "⬅️ Murojaatlar",
                callback_data="admin_appeals",
            )
        ],
    ])

    await query.edit_message_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML",
    )


# =========================================================
# CALLBACKS
# =========================================================

async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    user_id = query.from_user.id

    # HOME
    if data == "home":
        user_states.pop(user_id, None)
        await show_home(update, context)
        return

    # ADMIN
    if data == "admin":
        await show_admin(query)
        return

    # VIP
    if data == "vip":
        await show_vip(query)
        return

    if data.startswith("vip_view:"):
        tariff_id = int(data.split(":")[1])
        await vip_view(query, tariff_id)
        return

    if data.startswith("vip_buy:"):
        tariff_id = int(data.split(":")[1])
        await vip_buy(query, tariff_id)
        return

    # BALANCE
    if data == "balance":
        await show_balance(query)
        return

    # DEPOSIT
    if data == "deposit":
        await deposit_start(query)
        return

    # PROMO
    if data == "promo":
        await promo_start(query)
        return

    # APPEAL
    if data == "appeal":
        user_states[user_id] = "appeal"

        await query.edit_message_text(
            "👨‍💼 <b>ADMIN BILAN BOG‘LANISH</b>\n\n"
            "Xabaringizni yozing:",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "❌ Bekor qilish",
                        callback_data="home",
                    )
                ]
            ]),
            parse_mode="HTML",
        )
        return

    # TRANSACTIONS
    if data == "transactions":
        from database import get_transactions

        transactions = get_transactions(user_id)

        text = "📜 <b>BALANS TARIXI</b>\n\n"

        if not transactions:
            text += "Hali tranzaksiyalar yo‘q."
        else:
            for tx in transactions[:15]:
                sign = "+" if tx["amount"] > 0 else ""

                text += (
                    f"{sign}{money(tx['amount'])}\n"
                    f"📝 {tx['description']}\n"
                    f"📅 {tx['created_at'][:19]}\n\n"
                )

        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "⬅️ Balans",
                        callback_data="balance",
                    )
                ]
            ]),
            parse_mode="HTML",
        )
        return

    # SIMPLE SECTIONS
    if data == "server":
        await query.edit_message_text(
            "🎮 <b>SERVER</b>\n\n"
            "⏳ Server integratsiyasi keyin ulanadi.\n\n"
            "Hozircha bu bo‘lim tayyor.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "⬅️ Orqaga",
                        callback_data="home",
                    )
                ]
            ]),
            parse_mode="HTML",
        )
        return

    if data == "purchases":
        await query.edit_message_text(
            "📜 <b>XARIDLARIM</b>\n\n"
            "VIP xaridlar tarixi keyingi bosqichda to‘liq ko‘rsatiladi.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "⬅️ Orqaga",
                        callback_data="home",
                    )
                ]
            ]),
            parse_mode="HTML",
        )
        return

    if data == "rating":
        await query.edit_message_text(
            "🏆 <b>REYTING</b>\n\n"
            "Server reytingi keyin ulanadi.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "⬅️ Orqaga",
                        callback_data="home",
                    )
                ]
            ]),
            parse_mode="HTML",
        )
        return

    if data == "news":
        await query.edit_message_text(
            "📢 <b>YANGILIKLAR</b>\n\n"
            "Hozircha yangiliklar yo‘q.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "⬅️ Orqaga",
                        callback_data="home",
                    )
                ]
            ]),
            parse_mode="HTML",
        )
        return

    if data == "rules":
        await query.edit_message_text(
            "ℹ️ <b>SERVER QOIDALARI</b>\n\n"
            "Qoidalar admin panelidan keyinchalik sozlanadi.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "⬅️ Orqaga",
                        callback_data="home",
                    )
                ]
            ]),
            parse_mode="HTML",
        )
        return

    # =====================================================
    # ADMIN CALLBACKS
    # =====================================================

    if data.startswith("admin_") or data.startswith("edit_") \
            or data.startswith("toggle_") \
            or data.startswith("payment:") \
            or data.startswith("approve_payment:") \
            or data.startswith("reject_payment:") \
            or data.startswith("appeal_view:") \
            or data.startswith("reply_appeal:"):

        if not is_admin(user_id):
            await query.answer(
                "❌ Ruxsat yo‘q.",
                show_alert=True,
            )
            return

    if data == "admin_users":
        await admin_users(query)
        return

    if data == "admin_vip":
        await admin_vip(query)
        return

    if data.startswith("admin_tariff:"):
        tariff_id = int(data.split(":")[1])
        await admin_tariff(query, tariff_id)
        return

    if data.startswith("edit_price:"):
        tariff_id = int(data.split(":")[1])
        user_states[user_id] = f"edit_price:{tariff_id}"

        await query.edit_message_text(
            "💰 Yangi VIP narxini yozing.\n\n"
            "Masalan: <code>75000</code>",
            parse_mode="HTML",
        )
        return

    if data.startswith("edit_days:"):
        tariff_id = int(data.split(":")[1])
        user_states[user_id] = f"edit_days:{tariff_id}"

        await query.edit_message_text(
            "⏳ Yangi VIP muddatini yozing.\n\n"
            "Masalan: <code>30</code>",
            parse_mode="HTML",
        )
        return

    if data.startswith("toggle_tariff:"):
        tariff_id = int(data.split(":")[1])
        tariff = get_tariff(tariff_id)

        if tariff:
            update_tariff(
                tariff_id,
                active=0 if tariff["active"] else 1,
            )

        await admin_vip(query)
        return

    if data == "admin_balance":
        await query.edit_message_text(
            "💰 <b>BALANSLAR</b>\n\n"
            "User balansini boshqarish bo‘limi keyingi bosqichda "
            "to‘liq qilinadi.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "⬅️ Admin panel",
                        callback_data="admin",
                    )
                ]
            ]),
            parse_mode="HTML",
        )
        return

    if data == "admin_payments":
        await admin_payments(query)
        return

    if data.startswith("payment:"):
        payment_id = int(data.split(":")[1])
        await admin_payment(query, payment_id)
        return

    if data.startswith("approve_payment:"):
        payment_id = int(data.split(":")[1])

        success = approve_payment(
            payment_id,
            ADMIN_ID,
        )

        if success:
            await query.answer(
                "✅ To‘lov tasdiqlandi.",
                show_alert=True,
            )
        else:
            await query.answer(
                "❌ To‘lovni tasdiqlab bo‘lmadi.",
                show_alert=True,
            )

        await admin_payments(query)
        return

    if data.startswith("reject_payment:"):
        payment_id = int(data.split(":")[1])

        reject_payment(
            payment_id,
            ADMIN_ID,
        )

        await query.answer(
            "❌ To‘lov rad etildi.",
            show_alert=True,
        )

        await admin_payments(query)
        return

    if data == "admin_promos":
        user_states[user_id] = "admin_create_promo"

        await query.edit_message_text(
            "🎁 <b>PROMOKOD YARATISH</b>\n\n"
            "Format:\n"
            "<code>KOD BONUS LIMIT</code>\n\n"
            "Masalan:\n"
            "<code>VIP50 50000 10</code>",
            parse_mode="HTML",
        )
        return

    if data == "admin_appeals":
        await admin_appeals(query)
        return

    if data.startswith("appeal_view:"):
        appeal_id = int(data.split(":")[1])
        await appeal_view(query, appeal_id)
        return

    if data.startswith("reply_appeal:"):
        appeal_id = int(data.split(":")[1])
        user_states[user_id] = f"reply_appeal:{appeal_id}"

        await query.edit_message_text(
            "💬 Userga yuboriladigan javobni yozing:",
        )
        return

    if data == "admin_stats":
        await admin_stats(query)
        return

    if data == "admin_settings":
        await query.edit_message_text(
            "⚙️ <b>SOZLAMALAR</b>\n\n"
            f"💳 Karta: {get_setting('card_number', '—')}\n"
            f"👤 Egasi: {get_setting('card_owner', '—')}\n"
            f"💸 Minimal chiqarish: "
            f"{money(int(get_setting('min_withdraw', '100000')))}",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "⬅️ Admin panel",
                        callback_data="admin",
                    )
                ]
            ]),
            parse_mode="HTML",
        )
        return

    if data == "admin_broadcast":
        user_states[user_id] = "admin_broadcast"

        await query.edit_message_text(
            "📢 Barcha userlarga yuboriladigan xabarni yozing:",
        )
        return


# =========================================================
# TEXT MESSAGES
# =========================================================

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text.strip()

    save_user(user)

    state = user_states.get(user.id)

    if not state:
        await update.message.reply_text(
            "Menyudan kerakli bo‘limni tanlang:",
            reply_markup=main_menu(),
        )
        return

    # -----------------------------------------------------
    # DEPOSIT AMOUNT
    # -----------------------------------------------------

    if state == "deposit_amount":
        try:
            amount = int(text.replace(" ", ""))
        except ValueError:
            await update.message.reply_text(
                "❌ Faqat raqam yozing.\nMasalan: 50000"
            )
            return

        await create_deposit(update, amount)
        return

    # -----------------------------------------------------
    # PROMO
    # -----------------------------------------------------

    if state == "promo":
        success, result = use_promo(
            text,
            user.id,
        )

        user_states.pop(user.id, None)

        if success:
            await update.message.reply_text(
                f"🎉 Promokod qabul qilindi!\n\n"
                f"💰 Bonus: {money(int(result))}",
                reply_markup=main_menu(),
            )
        else:
            await update.message.reply_text(
                f"❌ {result}",
                reply_markup=main_menu(),
            )

        return

    # -----------------------------------------------------
    # USER APPEAL
    # -----------------------------------------------------

    if state == "appeal":
        appeal_id = create_appeal(
            user.id,
            user.username,
            text,
        )

        user_states.pop(user.id, None)

        await update.message.reply_text(
            "✅ Xabaringiz adminga yuborildi.\n\n"
            f"📩 Murojaat ID: #{appeal_id}",
            reply_markup=main_menu(),
        )

        await context_send_admin(
            update.get_bot(),
            (
                "📩 <b>YANGI MUROJAAT</b>\n\n"
                f"👤 User: @{user.username or 'username yo‘q'}\n"
                f"🆔 ID: <code>{user.id}</code>\n"
                f"📩 Murojaat: <code>#{appeal_id}</code>\n\n"
                f"💬 {text}"
            ),
        )
        return

    # -----------------------------------------------------
    # ADMIN EDIT PRICE
    # -----------------------------------------------------

    if state.startswith("edit_price:"):
        if not is_admin(user.id):
            return

        tariff_id = int(state.split(":")[1])

        try:
            price = int(text.replace(" ", ""))
        except ValueError:
            await update.message.reply_text(
                "❌ Faqat raqam yozing."
            )
            return

        if price <= 0:
            await update.message.reply_text(
                "❌ Narx 0 dan katta bo‘lishi kerak."
            )
            return

        update_tariff(
            tariff_id,
            price=price,
        )

        user_states.pop(user.id, None)

        await update.message.reply_text(
            f"✅ VIP narxi o‘zgartirildi.\n\n"
            f"💰 Yangi narx: {money(price)}",
            reply_markup=admin_menu(),
        )
        return

    # -----------------------------------------------------
    # ADMIN EDIT DAYS
    # -----------------------------------------------------

    if state.startswith("edit_days:"):
        if not is_admin(user.id):
            return

        tariff_id = int(state.split(":")[1])

        try:
            days = int(text)
        except ValueError:
            await update.message.reply_text(
                "❌ Faqat raqam yozing."
            )
            return

        if days <= 0:
            await update.message.reply_text(
                "❌ Muddat 0 dan katta bo‘lishi kerak."
            )
            return

        update_tariff(
            tariff_id,
            days=days,
        )

        user_states.pop(user.id, None)

        await update.message.reply_text(
            f"✅ VIP muddati o‘zgartirildi.\n\n"
            f"⏳ Yangi muddat: {days} kun",
            reply_markup=admin_menu(),
        )
        return

    # -----------------------------------------------------
    # ADMIN CREATE PROMO
    # -----------------------------------------------------

    if state == "admin_create_promo":
        if not is_admin(user.id):
            return

        parts = text.split()

        if len(parts) != 3:
            await update.message.reply_text(
                "❌ Format noto‘g‘ri.\n\n"
                "Misol:\n"
                "<code>VIP50 50000 10</code>",
                parse_mode="HTML",
            )
            return

        code = parts[0]

        try:
            bonus = int(parts[1])
            max_uses = int(parts[2])
        except ValueError:
            await update.message.reply_text(
                "❌ Bonus va limit raqam bo‘lishi kerak."
            )
            return

        promo_id = create_promo(
            code,
            bonus,
            max_uses,
        )

        if not promo_id:
            await update.message.reply_text(
                "❌ Bu promokod allaqachon mavjud."
            )
            return

        user_states.pop(user.id, None)

        await update.message.reply_text(
            "✅ Promokod yaratildi!\n\n"
            f"🎁 Kod: <code>{code.upper()}</code>\n"
            f"💰 Bonus: {money(bonus)}\n"
            f"🔢 Limit: {max_uses}",
            reply_markup=admin_menu(),
            parse_mode="HTML",
        )
        return

    # -----------------------------------------------------
    # ADMIN REPLY
    # -----------------------------------------------------

    if state.startswith("reply_appeal:"):
        if not is_admin(user.id):
            return

        appeal_id = int(state.split(":")[1])

        appeal = get_appeal(appeal_id)

        if not appeal:
            await update.message.reply_text(
                "❌ Murojaat topilmadi."
            )
            return

        reply = text

        try:
            await context.bot.send_message(
                chat_id=appeal["telegram_id"],
                text=(
                    "👨‍💼 <b>ADMIN JAVOBI</b>\n\n"
                    f"{reply}"
                ),
                parse_mode="HTML",
            )

            reply_appeal(
                appeal_id,
                reply,
            )

            user_states.pop(user.id, None)

            await update.message.reply_text(
                "✅ Javob userga yuborildi.",
                reply_markup=admin_menu(),
            )

        except Exception as e:
            logging.error(e)

            await update.message.reply_text(
                "❌ Userga xabar yuborishda xatolik."
            )

        return

    # -----------------------------------------------------
    # ADMIN BROADCAST
    # -----------------------------------------------------

    if state == "admin_broadcast":
        if not is_admin(user.id):
            return

        users = get_all_users()

        success = 0
        failed = 0

        for target in users:
            try:
                await context.bot.send_message(
                    chat_id=target["telegram_id"],
                    text=text,
                )
                success += 1
            except Exception:
                failed += 1

        user_states.pop(user.id, None)

        await update.message.reply_text(
            "📢 <b>XABAR YUBORILDI</b>\n\n"
            f"✅ Yetkazildi: {success}\n"
            f"❌ Yetkazilmadi: {failed}",
            reply_markup=admin_menu(),
            parse_mode="HTML",
        )

        return


# =========================================================
# PHOTO / RECEIPT
# =========================================================

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    state = user_states.get(user.id)

    if state != "receipt":
        await update.message.reply_text(
            "Avval balans to‘ldirish bo‘limidan foydalaning."
        )
        return

    # Bu qismni keyingi bosqichda payment bilan to‘liq bog‘laymiz.
    await update.message.reply_text(
        "📸 Chek qabul qilindi.\n"
        "⏳ Admin tekshirishi kutilmoqda."
    )


# =========================================================
# ERROR
# =========================================================

async def error_handler(update, context):
    logging.error(
        "Exception while handling update:",
        exc_info=context.error,
    )


# =========================================================
# MAIN
# =========================================================

def main():
    init_database()

    if BOT_TOKEN == "BOT_TOKENINGNI_SHU_YERGA":
        print("❌ BOT_TOKENni main.py ichida o‘zgartiring.")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CallbackQueryHandler(callbacks)
    )

    app.add_handler(
        MessageHandler(
            filters.PHOTO,
            photo_handler,
        )
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            text_handler,
        )
    )

    app.add_error_handler(error_handler)

    print("===================================")
    print("🤖 CS 1.6 BOT ISHGA TUSHYAPTI")
    print("👑 Admin panel: READY")
    print("👑 VIP: READY")
    print("💰 Balance: READY")
    print("💳 Payments: READY")
    print("🎁 Promo: READY")
    print("📩 Appeals: READY")
    print("🎮 Server: KEYIN ULANADI")
    print("===================================")

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
