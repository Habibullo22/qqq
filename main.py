import asyncio
import logging

import a2s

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
    get_payment,
    approve_payment,
    reject_payment,
    create_promo,
    use_promo,
    create_appeal,
    get_open_appeals,
    get_appeal,
    reply_appeal,
    get_statistics,
    remove_balance,
    get_setting,
    get_all_users,
    get_all_tariffs,
    update_tariff,
    get_transactions,
)


# =========================================================
# SOZLAMALAR
# =========================================================

BOT_TOKEN = "BOT_TOKENINGNI_SHU_YERGA"

# Bu yerga o'zingning Telegram ID'ingni yoz
ADMIN_ID = 123456789

SERVER_IP = "89.39.94.40"
SERVER_PORT = 27077

SERVER_ADDRESS = (SERVER_IP, SERVER_PORT)


# =========================================================
# LOG
# =========================================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)


# =========================================================
# USER HOLATLARI
# =========================================================

user_states = {}


# =========================================================
# YORDAMCHI
# =========================================================

def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


def money(amount: int) -> str:
    return f"{int(amount):,}".replace(",", " ") + " so'm"


async def send_admin(bot, text):
    try:
        await bot.send_message(
            chat_id=ADMIN_ID,
            text=text,
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Admin xabar yuborishda xato: {e}")


# =========================================================
# USER MENU
# =========================================================

def main_menu():

    return InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "🎮 Server",
                callback_data="server"
            ),

            InlineKeyboardButton(
                "👑 VIP",
                callback_data="vip"
            ),
        ],

        [
            InlineKeyboardButton(
                "💰 Balans",
                callback_data="balance"
            ),

            InlineKeyboardButton(
                "💳 Balans to‘ldirish",
                callback_data="deposit"
            ),
        ],

        [
            InlineKeyboardButton(
                "📜 Tranzaksiyalar",
                callback_data="transactions"
            ),

            InlineKeyboardButton(
                "🎁 Promokod",
                callback_data="promo"
            ),
        ],

        [
            InlineKeyboardButton(
                "🏆 Reyting",
                callback_data="rating"
            ),

            InlineKeyboardButton(
                "📢 Yangiliklar",
                callback_data="news"
            ),
        ],

        [
            InlineKeyboardButton(
                "👨‍💼 Admin bilan bog‘lanish",
                callback_data="appeal"
            ),
        ],

        [
            InlineKeyboardButton(
                "ℹ️ Qoidalar",
                callback_data="rules"
            ),
        ],
    ])


# =========================================================
# ADMIN MENU
# =========================================================

def admin_menu():

    return InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "👥 Userlar",
                callback_data="admin_users"
            ),

            InlineKeyboardButton(
                "👑 VIP boshqarish",
                callback_data="admin_vip"
            ),
        ],

        [
            InlineKeyboardButton(
                "💰 Balanslar",
                callback_data="admin_balance"
            ),

            InlineKeyboardButton(
                "💳 To‘lovlar",
                callback_data="admin_payments"
            ),
        ],

        [
            InlineKeyboardButton(
                "🎁 Promokod",
                callback_data="admin_promos"
            ),

            InlineKeyboardButton(
                "📩 Murojaatlar",
                callback_data="admin_appeals"
            ),
        ],

        [
            InlineKeyboardButton(
                "📊 Statistika",
                callback_data="admin_stats"
            ),

            InlineKeyboardButton(
                "⚙️ Sozlamalar",
                callback_data="admin_settings"
            ),
        ],

        [
            InlineKeyboardButton(
                "📢 Xabar yuborish",
                callback_data="admin_broadcast"
            ),
        ],

        [
            InlineKeyboardButton(
                "⬅️ User menyusi",
                callback_data="home"
            ),
        ],
    ])


# =========================================================
# HOME
# =========================================================

async def show_home(update, context):

    text = (
        "🎮 <b>CS 1.6 SERVER BOT</b>\n\n"
        "Assalomu alaykum!\n"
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
# START
# =========================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user

    save_user(user)

    user_states.pop(user.id, None)

    if is_admin(user.id):

        keyboard = InlineKeyboardMarkup([

            [
                InlineKeyboardButton(
                    "👑 Admin panel",
                    callback_data="admin"
                )
            ],

            [
                InlineKeyboardButton(
                    "👤 User menyusi",
                    callback_data="home"
                )
            ],
        ])

        await update.message.reply_text(
            "👋 Salom, admin!\n\n"
            "Kerakli bo‘limni tanlang:",
            reply_markup=keyboard,
        )

        return

    await show_home(update, context)


# =========================================================
# SERVER QUERY
# =========================================================

async def get_server_info():

    try:

        info = await asyncio.to_thread(
            a2s.info,
            SERVER_ADDRESS,
            timeout=3,
        )

        return {
            "online": True,
            "name": info.server_name,
            "map": info.map_name,
            "players": info.player_count,
            "max_players": info.max_players,
        }

    except Exception as e:

        logger.warning(
            f"Server query xatosi: {e}"
        )

        return {
            "online": False,
            "name": None,
            "map": None,
            "players": 0,
            "max_players": 0,
        }


# =========================================================
# SERVER MENU
# =========================================================

async def show_server(query):

    server = await get_server_info()

    if server["online"]:

        text = (
            "🎮 <b>CS 1.6 SERVER</b>\n\n"

            "🟢 Holat: <b>ONLINE</b>\n"

            f"🏷️ Server: "
            f"<b>{server['name']}</b>\n"

            f"🗺️ Map: "
            f"<b>{server['map']}</b>\n"

            f"👥 O‘yinchilar: "
            f"<b>{server['players']}/"
            f"{server['max_players']}</b>\n\n"

            f"🌐 IP: "
            f"<code>{SERVER_IP}:{SERVER_PORT}</code>"
        )

    else:

        text = (
            "🎮 <b>CS 1.6 SERVER</b>\n\n"

            "🔴 Holat: <b>OFFLINE</b>\n\n"

            "⚠️ Serverdan ma’lumot olib bo‘lmadi.\n\n"

            f"🌐 IP: "
            f"<code>{SERVER_IP}:{SERVER_PORT}</code>"
        )

    keyboard = InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "🔄 Yangilash",
                callback_data="server"
            )
        ],

        [
            InlineKeyboardButton(
                "⬅️ Orqaga",
                callback_data="home"
            )
        ],
    ])

    await query.edit_message_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML",
    )


# =========================================================
# VIP
# =========================================================

async def show_vip(query):

    tariffs = get_tariffs()

    if not tariffs:

        await query.edit_message_text(
            "👑 Hozircha VIP tariflari yo‘q.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "⬅️ Orqaga",
                        callback_data="home"
                    )
                ]
            ]),
        )

        return

    buttons = []

    for tariff in tariffs:

        buttons.append([

            InlineKeyboardButton(
                f"{tariff['name']} — "
                f"{money(tariff['price'])}",

                callback_data=
                f"vip_view:{tariff['id']}",
            )

        ])

    buttons.append([

        InlineKeyboardButton(
            "⬅️ Orqaga",
            callback_data="home"
        )

    ])

    await query.edit_message_text(

        "👑 <b>VIP TARIFLARI</b>\n\n"
        "Kerakli tarifni tanlang:",

        reply_markup=
        InlineKeyboardMarkup(buttons),

        parse_mode="HTML",
    )


# =========================================================
# VIP VIEW
# =========================================================

async def vip_view(query, tariff_id):

    tariff = get_tariff(tariff_id)

    if not tariff:

        await query.answer(
            "VIP topilmadi.",
            show_alert=True,
        )

        return

    text = (

        f"👑 <b>{tariff['name']}</b>\n\n"

        f"💰 Narxi: "
        f"<b>{money(tariff['price'])}</b>\n"

        f"⏳ Muddat: "
        f"<b>{tariff['days']} kun</b>\n\n"

        f"📝 {tariff['description'] or 'VIP imkoniyatlari'}"
    )

    keyboard = InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "🛒 Sotib olish",
                callback_data=
                f"vip_buy:{tariff_id}"
            )
        ],

        [
            InlineKeyboardButton(
                "⬅️ VIP tariflar",
                callback_data="vip"
            )
        ],
    ])

    await query.edit_message_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML",
    )


# =========================================================
# VIP BUY
# =========================================================

async def vip_buy(query, tariff_id):

    user_id = query.from_user.id

    tariff = get_tariff(tariff_id)

    if not tariff:

        await query.answer(
            "VIP topilmadi.",
            show_alert=True,
        )

        return

    balance = get_balance(user_id)

    if balance < tariff["price"]:

        await query.edit_message_text(

            "❌ <b>Balansingiz yetarli emas.</b>\n\n"

            f"👑 VIP: {tariff['name']}\n"

            f"💰 Narxi: "
            f"<b>{money(tariff['price'])}</b>\n"

            f"💵 Balans: "
            f"<b>{money(balance)}</b>",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "💳 Balans to‘ldirish",
                        callback_data="deposit"
                    )
                ],

                [
                    InlineKeyboardButton(
                        "⬅️ Orqaga",
                        callback_data=
                        f"vip_view:{tariff_id}"
                    )
                ],
            ]),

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

    await send_admin(
        query.get_bot(),

        (
            "🛒 <b>YANGI VIP BUYURTMA</b>\n\n"

            f"👤 User: "
            f"@{query.from_user.username or 'yo‘q'}\n"

            f"🆔 ID: "
            f"<code>{user_id}</code>\n\n"

            f"👑 VIP: "
            f"<b>{tariff['name']}</b>\n"

            f"💰 Summa: "
            f"<b>{money(tariff['price'])}</b>\n"

            f"⏳ Muddat: "
            f"<b>{tariff['days']} kun</b>\n"

            f"🧾 Buyurtma: "
            f"<code>#{purchase_id}</code>"
        ),
    )

    await query.edit_message_text(

        "✅ <b>Buyurtma qabul qilindi!</b>\n\n"

        f"👑 {tariff['name']}\n"
        f"💰 {money(tariff['price'])}\n"
        f"⏳ {tariff['days']} kun\n\n"

        "⏳ Admin tomonidan tekshirilmoqda.",

        reply_markup=InlineKeyboardMarkup([

            [
                InlineKeyboardButton(
                    "🏠 Asosiy menyu",
                    callback_data="home"
                )
            ]

        ]),

        parse_mode="HTML",
    )


# =========================================================
# BALANCE
# =========================================================

async def show_balance(query):

    user_id = query.from_user.id

    balance = get_balance(user_id)

    vip = get_active_vip(user_id)

    text = (

        "💰 <b>MENING BALANSIM</b>\n\n"

        f"💵 Balans: "
        f"<b>{money(balance)}</b>\n"
    )

    if vip:

        text += (

            "\n👑 Aktiv VIP: "
            f"<b>{vip['name']}</b>\n"

            f"⏳ Tugash: "
            f"{vip['expires_at'][:19]}"
        )

    else:

        text += "\n👑 Aktiv VIP: Yo‘q"

    keyboard = InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "💳 Balans to‘ldirish",
                callback_data="deposit"
            )
        ],

        [
            InlineKeyboardButton(
                "📜 Tranzaksiyalar",
                callback_data="transactions"
            )
        ],

        [
            InlineKeyboardButton(
                "⬅️ Orqaga",
                callback_data="home"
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

    user_states[query.from_user.id] = \
        "deposit_amount"

    await query.edit_message_text(

        "💳 <b>BALANS TO‘LDIRISH</b>\n\n"

        "💰 Qancha pul tashlamoqchisiz?\n\n"

        "Masalan:\n"
        "<code>50000</code>",

        reply_markup=InlineKeyboardMarkup([

            [
                InlineKeyboardButton(
                    "❌ Bekor qilish",
                    callback_data="balance"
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
        "Karta sozlanmagan",
    )

    owner = get_setting(
        "card_owner",
        "",
    )

    await update.message.reply_text(

        "💳 <b>TO‘LOV</b>\n\n"

        f"💰 Summa: "
        f"<b>{money(amount)}</b>\n\n"

        f"💳 Karta: "
        f"<code>{card}</code>\n"

        f"👤 Egasi: {owner}\n\n"

        "To‘lovni amalga oshiring.\n"
        "Keyin chekni yuboring.\n\n"

        f"🧾 To‘lov ID: "
        f"<code>#{payment_id}</code>",

        parse_mode="HTML",
    )

    await send_admin(

        update.get_bot(),

        (
            "💳 <b>YANGI TO‘LOV</b>\n\n"

            f"👤 User: "
            f"@{update.effective_user.username or 'yo‘q'}\n"

            f"🆔 ID: "
            f"<code>{user_id}</code>\n"

            f"💰 Summa: "
            f"<b>{money(amount)}</b>\n"

            f"🧾 To‘lov: "
            f"<code>#{payment_id}</code>"
        ),
    )


# =========================================================
# PROMO
# =========================================================

async def promo_start(query):

    user_states[query.from_user.id] = "promo"

    await query.edit_message_text(

        "🎁 <b>PROMOKOD</b>\n\n"
        "Promokodni yozing:",

        reply_markup=InlineKeyboardMarkup([

            [
                InlineKeyboardButton(
                    "❌ Bekor qilish",
                    callback_data="home"
                )
            ]

        ]),

        parse_mode="HTML",
    )


# =========================================================
# TRANSACTIONS
# =========================================================

async def show_transactions(query):

    transactions = get_transactions(
        query.from_user.id
    )

    text = "📜 <b>TRANZAKSIYALAR</b>\n\n"

    if not transactions:

        text += "Hali tranzaksiyalar yo‘q."

    else:

        for tx in transactions[:20]:

            amount = tx["amount"]

            sign = "+" if amount > 0 else ""

            text += (

                f"{sign}{money(amount)}\n"

                f"📝 {tx['description']}\n"

                f"📅 {tx['created_at'][:19]}\n\n"
            )

    await query.edit_message_text(

        text,

        reply_markup=InlineKeyboardMarkup([

            [
                InlineKeyboardButton(
                    "⬅️ Balans",
                    callback_data="balance"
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


# =========================================================
# ADMIN USERS
# =========================================================

async def admin_users(query):

    users = get_all_users()

    text = (

        "👥 <b>USERLAR</b>\n\n"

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
                    callback_data="admin"
                )
            ]

        ]),

        parse_mode="HTML",
    )


# =========================================================
# ADMIN VIP
# =========================================================

async def admin_vip(query):

    tariffs = get_all_tariffs()

    buttons = []

    for tariff in tariffs:

        status = "🟢" if tariff["active"] else "🔴"

        buttons.append([

            InlineKeyboardButton(

                f"{status} "
                f"{tariff['name']} — "
                f"{money(tariff['price'])}",

                callback_data=
                f"admin_tariff:{tariff['id']}",
            )

        ])

    buttons.append([

        InlineKeyboardButton(
            "⬅️ Admin panel",
            callback_data="admin"
        )

    ])

    await query.edit_message_text(

        "👑 <b>VIP BOSHQARISH</b>\n\n"
        "Tarifni tanlang:",

        reply_markup=
        InlineKeyboardMarkup(buttons),

        parse_mode="HTML",
    )


# =========================================================
# ADMIN TARIFF
# =========================================================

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

        f"💰 Narx: "
        f"<b>{money(tariff['price'])}</b>\n"

        f"⏳ Muddat: "
        f"<b>{tariff['days']} kun</b>\n\n"

        f"📝 {tariff['description']}"
    )

    keyboard = InlineKeyboardMarkup([

        [

            InlineKeyboardButton(
                "💰 Narx",
                callback_data=
                f"edit_price:{tariff_id}"
            ),

            InlineKeyboardButton(
                "⏳ Muddat",
                callback_data=
                f"edit_days:{tariff_id}"
            ),

        ],

        [

            InlineKeyboardButton(
                "🟢 / 🔴 Aktiv",
                callback_data=
                f"toggle_tariff:{tariff_id}"
            )

        ],

        [

            InlineKeyboardButton(
                "⬅️ VIP",
                callback_data="admin_vip"
            )

        ],
    ])

    await query.edit_message_text(

        text,

        reply_markup=keyboard,

        parse_mode="HTML",
    )


# =========================================================
# ADMIN PAYMENTS
# =========================================================

async def admin_payments(query):

    payments = get_pending_payments()

    if not payments:

        await query.edit_message_text(

            "💳 <b>TO‘LOVLAR</b>\n\n"
            "⏳ Kutilayotgan to‘lovlar yo‘q.",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "⬅️ Admin panel",
                        callback_data="admin"
                    )
                ]

            ]),

            parse_mode="HTML",
        )

        return

    buttons = []

    for payment in payments:

        buttons.append([

            InlineKeyboardButton(

                f"💳 #{payment['id']} — "
                f"{money(payment['amount'])}",

                callback_data=
                f"payment:{payment['id']}",
            )

        ])

    buttons.append([

        InlineKeyboardButton(
            "⬅️ Admin panel",
            callback_data="admin"
        )

    ])

    await query.edit_message_text(

        "💳 <b>KUTILAYOTGAN TO‘LOVLAR</b>",

        reply_markup=
        InlineKeyboardMarkup(buttons),

        parse_mode="HTML",
    )


# =========================================================
# ADMIN PAYMENT
# =========================================================

async def admin_payment(query, payment_id):

    payment = get_payment(payment_id)

    if not payment:

        await query.answer(
            "To‘lov topilmadi.",
            show_alert=True,
        )

        return

    text = (

        "💳 <b>TO‘LOV</b>\n\n"

        f"🧾 ID: "
        f"<code>#{payment['id']}</code>\n"

        f"👤 User ID: "
        f"<code>{payment['telegram_id']}</code>\n"

        f"💰 Summa: "
        f"<b>{money(payment['amount'])}</b>\n"

        f"💳 Usul: "
        f"{payment['method']}\n"

        f"📅 Sana: "
        f"{payment['created_at']}"
    )

    keyboard = InlineKeyboardMarkup([

        [

            InlineKeyboardButton(
                "✅ Tasdiqlash",
                callback_data=
                f"approve_payment:{payment_id}"
            ),

            InlineKeyboardButton(
                "❌ Rad etish",
                callback_data=
                f"reject_payment:{payment_id}"
            ),

        ],

        [

            InlineKeyboardButton(
                "⬅️ To‘lovlar",
                callback_data="admin_payments"
            )

        ],
    ])

    await query.edit_message_text(

        text,

        reply_markup=keyboard,

        parse_mode="HTML",
    )


# =========================================================
# ADMIN APPEALS
# =========================================================

async def admin_appeals(query):

    appeals = get_open_appeals()

    if not appeals:

        await query.edit_message_text(

            "📩 <b>MUROJAATLAR</b>\n\n"
            "Yangi murojaatlar yo‘q.",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "⬅️ Admin panel",
                        callback_data="admin"
                    )
                ]

            ]),

            parse_mode="HTML",
        )

        return

    buttons = []

    for appeal in appeals:

        buttons.append([

            InlineKeyboardButton(

                f"📩 #{appeal['id']} — "
                f"{appeal['username'] or 'user'}",

                callback_data=
                f"appeal_view:{appeal['id']}",
            )

        ])

    buttons.append([

        InlineKeyboardButton(
            "⬅️ Admin panel",
            callback_data="admin"
        )

    ])

    await query.edit_message_text(

        "📩 <b>YANGI MUROJAATLAR</b>",

        reply_markup=
        InlineKeyboardMarkup(buttons),

        parse_mode="HTML",
    )


# =========================================================
# APPEAL VIEW
# =========================================================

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

        f"👤 @{appeal['username'] or 'yo‘q'}\n"

        f"🆔 <code>{appeal['telegram_id']}</code>\n"

        f"📅 {appeal['created_at']}\n\n"

        f"💬 <b>Xabar:</b>\n"
        f"{appeal['message']}"
    )

    keyboard = InlineKeyboardMarkup([

        [

            InlineKeyboardButton(
                "💬 Javob berish",
                callback_data=
                f"reply_appeal:{appeal_id}"
            )

        ],

        [

            InlineKeyboardButton(
                "⬅️ Murojaatlar",
                callback_data="admin_appeals"
            )

        ],
    ])

    await query.edit_message_text(

        text,

        reply_markup=keyboard,

        parse_mode="HTML",
    )


# =========================================================
# ADMIN STATS
# =========================================================

async def admin_stats(query):

    stats = get_statistics()

    text = (

        "📊 <b>STATISTIKA</b>\n\n"

        f"👥 Userlar: "
        f"<b>{stats['total_users']}</b>\n"

        f"👑 Aktiv VIP: "
        f"<b>{stats['total_vips']}</b>\n"

        f"💰 Tushum: "
        f"<b>{money(stats['total_deposits'])}</b>\n"

        f"🎁 Promo bonus: "
        f"<b>{money(stats['total_promo'])}</b>"
    )

    await query.edit_message_text(

        text,

        reply_markup=InlineKeyboardMarkup([

            [
                InlineKeyboardButton(
                    "⬅️ Admin panel",
                    callback_data="admin"
                )
            ]

        ]),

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

    # -----------------------------------------------------
    # HOME
    # -----------------------------------------------------

    if data == "home":

        user_states.pop(user_id, None)

        await show_home(
            update,
            context
        )

        return

    # -----------------------------------------------------
    # SERVER
    # -----------------------------------------------------

    if data == "server":

        await show_server(query)

        return

    # -----------------------------------------------------
    # ADMIN
    # -----------------------------------------------------

    if data == "admin":

        await show_admin(query)

        return

    # -----------------------------------------------------
    # VIP
    # -----------------------------------------------------

    if data == "vip":

        await show_vip(query)

        return

    if data.startswith("vip_view:"):

        tariff_id = int(
            data.split(":")[1]
        )

        await vip_view(
            query,
            tariff_id
        )

        return

    if data.startswith("vip_buy:"):

        tariff_id = int(
            data.split(":")[1]
        )

        await vip_buy(
            query,
            tariff_id
        )

        return

    # -----------------------------------------------------
    # BALANCE
    # -----------------------------------------------------

    if data == "balance":

        await show_balance(query)

        return

    # -----------------------------------------------------
    # DEPOSIT
    # -----------------------------------------------------

    if data == "deposit":

        user_states[user_id] = \
            "deposit_amount"

        await deposit_start(query)

        return

    # -----------------------------------------------------
    # TRANSACTIONS
    # -----------------------------------------------------

    if data == "transactions":

        await show_transactions(query)

        return

    # -----------------------------------------------------
    # PROMO
    # -----------------------------------------------------

    if data == "promo":

        user_states[user_id] = "promo"

        await promo_start(query)

        return

    # -----------------------------------------------------
    # APPEAL
    # -----------------------------------------------------

    if data == "appeal":

        user_states[user_id] = "appeal"

        await query.edit_message_text(

            "👨‍💼 <b>ADMIN BILAN BOG‘LANISH</b>\n\n"

            "Xabaringizni yozing:",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "❌ Bekor qilish",
                        callback_data="home"
                    )
                ]

            ]),

            parse_mode="HTML",
        )

        return

    # -----------------------------------------------------
    # SIMPLE
    # -----------------------------------------------------

    if data == "rating":

        await query.edit_message_text(

            "🏆 <b>REYTING</b>\n\n"
            "Server reytingi keyin ulanadi.",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "⬅️ Orqaga",
                        callback_data="home"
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
                        callback_data="home"
                    )
                ]

            ]),

            parse_mode="HTML",
        )

        return

    if data == "rules":

        await query.edit_message_text(

            "ℹ️ <b>SERVER QOIDALARI</b>\n\n"
            "Qoidalar keyin admin panelidan "
            "sozlanadi.",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "⬅️ Orqaga",
                        callback_data="home"
                    )
                ]

            ]),

            parse_mode="HTML",
        )

        return

    # =====================================================
    # ADMIN CHECK
    # =====================================================

    admin_callbacks = (

        "admin_",
        "edit_",
        "toggle_",
        "payment:",
        "approve_payment:",
        "reject_payment:",
        "appeal_view:",
        "reply_appeal:",
    )

    if data.startswith(admin_callbacks):

        if not is_admin(user_id):

            await query.answer(
                "❌ Ruxsat yo‘q.",
                show_alert=True,
            )

            return

    # =====================================================
    # ADMIN USERS
    # =====================================================

    if data == "admin_users":

        await admin_users(query)

        return

    # =====================================================
    # ADMIN VIP
    # =====================================================

    if data == "admin_vip":

        await admin_vip(query)

        return

    if data.startswith("admin_tariff:"):

        tariff_id = int(
            data.split(":")[1]
        )

        await admin_tariff(
            query,
            tariff_id
        )

        return

    # =====================================================
    # EDIT PRICE
    # =====================================================

    if data.startswith("edit_price:"):

        tariff_id = int(
            data.split(":")[1]
        )

        user_states[user_id] = \
            f"edit_price:{tariff_id}"

        await query.edit_message_text(

            "💰 <b>YANGI VIP NARXI</b>\n\n"

            "Narxni yozing.\n\n"

            "Masalan:\n"
            "<code>75000</code>",

            parse_mode="HTML",
        )

        return

    # =====================================================
    # EDIT DAYS
    # =====================================================

    if data.startswith("edit_days:"):

        tariff_id = int(
            data.split(":")[1]
        )

        user_states[user_id] = \
            f"edit_days:{tariff_id}"

        await query.edit_message_text(

            "⏳ <b>YANGI VIP MUDDATI</b>\n\n"

            "Kun sonini yozing.\n\n"

            "Masalan:\n"
            "<code>30</code>",

            parse_mode="HTML",
        )

        return

    # =====================================================
    # TOGGLE VIP
    # =====================================================

    if data.startswith("toggle_tariff:"):

        tariff_id = int(
            data.split(":")[1]
        )

        tariff = get_tariff(tariff_id)

        if tariff:

            update_tariff(

                tariff_id,

                active=
                0 if tariff["active"] else 1
            )

        await admin_vip(query)

        return

    # =====================================================
    # ADMIN BALANCE
    # =====================================================

    if data == "admin_balance":

        await query.edit_message_text(

            "💰 <b>BALANS BOSHQARISH</b>\n\n"

            "Bu bo‘limda keyingi bosqichda:\n\n"

            "➕ User balansiga pul qo‘shish\n"
            "➖ User balansidan pul ayirish\n"
            "🔎 User ID orqali qidirish\n",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "⬅️ Admin panel",
                        callback_data="admin"
                    )
                ]

            ]),

            parse_mode="HTML",
        )

        return

    # =====================================================
    # ADMIN PAYMENTS
    # =====================================================

    if data == "admin_payments":

        await admin_payments(query)

        return

    if data.startswith("payment:"):

        payment_id = int(
            data.split(":")[1]
        )

        await admin_payment(
            query,
            payment_id
        )

        return

    if data.startswith("approve_payment:"):

        payment_id = int(
            data.split(":")[1]
        )

        success = approve_payment(
            payment_id,
            ADMIN_ID
        )

        if success:

            await query.answer(
                "✅ To‘lov tasdiqlandi.",
                show_alert=True,
            )

        else:

            await query.answer(
                "❌ Tasdiqlab bo‘lmadi.",
                show_alert=True,
            )

        await admin_payments(query)

        return

    if data.startswith("reject_payment:"):

        payment_id = int(
            data.split(":")[1]
        )

        reject_payment(
            payment_id,
            ADMIN_ID
        )

        await query.answer(
            "❌ To‘lov rad etildi.",
            show_alert=True,
        )

        await admin_payments(query)

        return

    # =====================================================
    # ADMIN PROMO
    # =====================================================

    if data == "admin_promos":

        user_states[user_id] = \
            "admin_create_promo"

        await query.edit_message_text(

            "🎁 <b>PROMOKOD YARATISH</b>\n\n"

            "Format:\n"
            "<code>KOD BONUS LIMIT</code>\n\n"

            "Misol:\n"
            "<code>VIP50 50000 10</code>",

            parse_mode="HTML",
        )

        return

    # =====================================================
    # ADMIN APPEALS
    # =====================================================

    if data == "admin_appeals":

        await admin_appeals(query)

        return

    if data.startswith("appeal_view:"):

        appeal_id = int(
            data.split(":")[1]
        )

        await appeal_view(
            query,
            appeal_id
        )

        return

    if data.startswith("reply_appeal:"):

        appeal_id = int(
            data.split(":")[1]
        )

        user_states[user_id] = \
            f"reply_appeal:{appeal_id}"

        await query.edit_message_text(

            "💬 Userga yuboriladigan "
            "javobni yozing:"

        )

        return

    # =====================================================
    # ADMIN STATS
    # =====================================================

    if data == "admin_stats":

        await admin_stats(query)

        return

    # =====================================================
    # ADMIN SETTINGS
    # =====================================================

    if data == "admin_settings":

        card = get_setting(
            "card_number",
            "—"
        )

        owner = get_setting(
            "card_owner",
            "—"
        )

        min_withdraw = int(
            get_setting(
                "min_withdraw",
                "100000"
            )
        )

        await query.edit_message_text(

            "⚙️ <b>SOZLAMALAR</b>\n\n"

            f"💳 Karta: <code>{card}</code>\n"

            f"👤 Egasi: {owner}\n"

            f"💸 Minimal chiqarish: "
            f"<b>{money(min_withdraw)}</b>",

            reply_markup=InlineKeyboardMarkup([

                [
                    InlineKeyboardButton(
                        "⬅️ Admin panel",
                        callback_data="admin"
                    )
                ]

            ]),

            parse_mode="HTML",
        )

        return

    # =====================================================
    # BROADCAST
    # =====================================================

    if data == "admin_broadcast":

        user_states[user_id] = \
            "admin_broadcast"

        await query.edit_message_text(

            "📢 <b>XABAR YUBORISH</b>\n\n"

            "Barcha userlarga yuboriladigan "
            "xabarni yozing:",

            parse_mode="HTML",
        )

        return


# =========================================================
# TEXT HANDLER
# =========================================================

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user

    text = update.message.text.strip()

    save_user(user)

    state = user_states.get(user.id)

    if not state:

        await update.message.reply_text(

            "Menyudan bo‘lim tanlang:",

            reply_markup=main_menu()
        )

        return

    # =====================================================
    # DEPOSIT
    # =====================================================

    if state == "deposit_amount":

        try:

            amount = int(
                text.replace(" ", "")
            )

        except ValueError:

            await update.message.reply_text(
                "❌ Faqat raqam yozing."
            )

            return

        await create_deposit(
            update,
            amount
        )

        return

    # =====================================================
    # PROMO
    # =====================================================

    if state == "promo":

        success, result = use_promo(
            text,
            user.id
        )

        user_states.pop(
            user.id,
            None
        )

        if success:

            await update.message.reply_text(

                "🎉 <b>PROMOKOD QABUL QILINDI!</b>\n\n"

                f"💰 Bonus: "
                f"<b>{money(int(result))}</b>",

                reply_markup=main_menu(),

                parse_mode="HTML",
            )

        else:

            await update.message.reply_text(

                f"❌ {result}",

                reply_markup=main_menu()
            )

        return

    # =====================================================
    # USER APPEAL
    # =====================================================

    if state == "appeal":

        appeal_id = create_appeal(

            user.id,

            user.username,

            text
        )

        user_states.pop(
            user.id,
            None
        )

        await update.message.reply_text(

            "✅ <b>Xabaringiz adminga yuborildi.</b>\n\n"

            f"📩 Murojaat: "
            f"<code>#{appeal_id}</code>",

            reply_markup=main_menu(),

            parse_mode="HTML",
        )

        await send_admin(

            context.bot,

            (
                "📩 <b>YANGI MUROJAAT</b>\n\n"

                f"👤 @{user.username or 'yo‘q'}\n"

                f"🆔 <code>{user.id}</code>\n"

                f"📩 Murojaat: "
                f"<code>#{appeal_id}</code>\n\n"

                f"💬 {text}"
            )
        )

        return

    # =====================================================
    # ADMIN EDIT PRICE
    # =====================================================

    if state.startswith("edit_price:"):

        if not is_admin(user.id):

            return

        tariff_id = int(
            state.split(":")[1]
        )

        try:

            price = int(
                text.replace(" ", "")
            )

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
            price=price
        )

        user_states.pop(
            user.id,
            None
        )

        await update.message.reply_text(

            "✅ <b>VIP narxi o‘zgartirildi.</b>\n\n"

            f"💰 Yangi narx: "
            f"<b>{money(price)}</b>",

            reply_markup=admin_menu(),

            parse_mode="HTML",
        )

        return

    # =====================================================
    # ADMIN EDIT DAYS
    # =====================================================

    if state.startswith("edit_days:"):

        if not is_admin(user.id):

            return

        tariff_id = int(
            state.split(":")[1]
        )

        try:

            days = int(text)

        except ValueError:

            await update.message.reply_text(
                "❌ Faqat raqam yozing."
            )

            return

        if days <= 0:

            await update.message.reply_text(
                "❌ Kun 0 dan katta bo‘lishi kerak."
            )

            return

        update_tariff(
            tariff_id,
            days=days
        )

        user_states.pop(
            user.id,
            None
        )

        await update.message.reply_text(

            "✅ <b>VIP muddati o‘zgartirildi.</b>\n\n"

            f"⏳ Yangi muddat: "
            f"<b>{days} kun</b>",

            reply_markup=admin_menu(),

            parse_mode="HTML",
        )

        return

    # =====================================================
    # ADMIN CREATE PROMO
    # =====================================================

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

            max_uses
        )

        if not promo_id:

            await update.message.reply_text(
                "❌ Bu promokod mavjud."
            )

            return

        user_states.pop(
            user.id,
            None
        )

        await update.message.reply_text(

            "✅ <b>PROMOKOD YARATILDI!</b>\n\n"

            f"🎁 Kod: "
            f"<code>{code.upper()}</code>\n"

            f"💰 Bonus: "
            f"<b>{money(bonus)}</b>\n"

            f"🔢 Limit: "
            f"<b>{max_uses}</b>",

            reply_markup=admin_menu(),

            parse_mode="HTML",
        )

        return

    # =====================================================
    # ADMIN REPLY
    # =====================================================

    if state.startswith("reply_appeal:"):

        if not is_admin(user.id):

            return

        appeal_id = int(
            state.split(":")[1]
        )

        appeal = get_appeal(
            appeal_id
        )

        if not appeal:

            await update.message.reply_text(
                "❌ Murojaat topilmadi."
            )

            return

        try:

            await context.bot.send_message(

                chat_id=
                appeal["telegram_id"],

                text=(

                    "👨‍💼 <b>ADMIN JAVOBI</b>\n\n"

                    f"{text}"

                ),

                parse_mode="HTML",
            )

            reply_appeal(
                appeal_id,
                text
            )

            user_states.pop(
                user.id,
                None
            )

            await update.message.reply_text(

                "✅ Javob userga yuborildi.",

                reply_markup=admin_menu()
            )

        except Exception as e:

            logger.error(e)

            await update.message.reply_text(

                "❌ Userga xabar yuborishda xato."
            )

        return

    # =====================================================
    # BROADCAST
    # =====================================================

    if state == "admin_broadcast":

        if not is_admin(user.id):

            return

        users = get_all_users()

        success = 0
        failed = 0

        for target in users:

            try:

                await context.bot.send_message(

                    chat_id=
                    target["telegram_id"],

                    text=text
                )

                success += 1

            except Exception:

                failed += 1

        user_states.pop(
            user.id,
            None
        )

        await update.message.reply_text(

            "📢 <b>XABAR YUBORILDI</b>\n\n"

            f"✅ Yetkazildi: "
            f"<b>{success}</b>\n"

            f"❌ Yetkazilmadi: "
            f"<b>{failed}</b>",

            reply_markup=admin_menu(),

            parse_mode="HTML",
        )

        return


# =========================================================
# PHOTO
# =========================================================

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user

    state = user_states.get(user.id)

    if state != "receipt":

        await update.message.reply_text(

            "Avval balans to‘ldirish "
            "bo‘limidan foydalaning."
        )

        return

    await update.message.reply_text(

        "📸 <b>Chek qabul qilindi.</b>\n\n"
        "⏳ Admin tekshirishi kutilmoqda.",

        parse_mode="HTML",
    )


# =========================================================
# ERROR
# =========================================================

async def error_handler(update, context):

    logger.error(
        "Bot xatosi:",
        exc_info=context.error
    )


# =========================================================
# MAIN
# =========================================================

def main():

    # Database ishga tushadi
    init_database()

    if BOT_TOKEN == "BOT_TOKENINGNI_SHU_YERGA":

        print(
            "❌ BOT_TOKENni main.py ichida "
            "o‘zgartiring!"
        )

        return

    if ADMIN_ID == 123456789:

        print(
            "⚠️ ADMIN_IDni ham o‘zingiznikiga "
            "almashtiring!"
        )

    app = (
        Application
        .builder()
        .token(BOT_TOKEN)
        .build()
    )

    # START
    app.add_handler(
        CommandHandler(
            "start",
            start
        )
    )

    # BUTTONS
    app.add_handler(
        CallbackQueryHandler(
            callbacks
        )
    )

    # PHOTOS
    app.add_handler(
        MessageHandler(
            filters.PHOTO,
            photo_handler
        )
    )

    # TEXT
    app.add_handler(
        MessageHandler(
            filters.TEXT &
            ~filters.COMMAND,
            text_handler
        )
    )

    app.add_error_handler(
        error_handler
    )

    print(
        "======================================"
    )

    print(
        "🤖 CS 1.6 BOT ISHGA TUSHDI"
    )

    print(
        "👑 Admin panel: READY"
    )

    print(
        "👤 User menu: READY"
    )

    print(
        "👑 VIP: READY"
    )

    print(
        "💰 Balance: READY"
    )

    print(
        "💳 Payments: READY"
    )

    print(
        "🎁 Promo: READY"
    )

    print(
        "📩 Appeals: READY"
    )

    print(
        "🎮 Server: "
        f"{SERVER_IP}:{SERVER_PORT}"
    )

    print(
        "======================================"
    )

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


# =========================================================
# START
# =========================================================

if __name__ == "__main__":

    main()
