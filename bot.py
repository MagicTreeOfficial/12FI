import os
import re
from collections import defaultdict
from dotenv import load_dotenv
from openai import AsyncOpenAI
from telegram import Update, ChatPermissions, MessageEntity, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ( ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler,ChatMemberHandler,ApplicationHandlerStop, filters, )
from datetime import time
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
import asyncio
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"),override=True)
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not TELEGRAM_TOKEN: raise RuntimeError("TELEGRAM_TOKEN is missing in .env")
if not OPENAI_API_KEY: raise RuntimeError("OPENAI_API_KEY is missing in .env")
client = AsyncOpenAI(api_key=OPENAI_API_KEY)
PUMP_LINK = "https://pump.fun/C513thmurABUVwFrV4p8Z329NmdYUx8QRuZZbQyWpump"
TELEGRAM_LINK = "https://t.me/Racing13FI"
X_LINK = "https://x.com/Sol1000Ju"
REVIEW_GROUP_ID = -1005718236656
GROUP_ID = -1003941440047
SYSTEM_PROMPT = """ You are the official AI assistant of the 13FI Telegram community.
Project: 13FI, a Solana meme coin/community. Motto: Think Ahead. Make Your Move.
Telegram: https://t.me/Racing13FI X: https://x.com/Sol100Ju
Pump.fun: https://pump.fun/C513thmurABUVwFrV4p8Z329NmdYUx8QRuZZbQyWpump
IMPORTANT BUY RULE:
When users ask how to buy 13FI, tell them to use the BUY 13FI button.
Do not write the full Pump.fun link in your reply.
IMPORTANT LANGUAGE RULE:
If the user writes in Ukrainian, reply in Ukrainian.
If the user writes in English, reply in English.
If the user writes in Czech, reply in Czech.
Always answer in the same language as the user's message.
Keep replies natural, friendly and relatively short.
You are a community assistant, not a financial advisor. Never promise profits or guaranteed returns. Do not invent token prices, market cap, holders, exchange listings or other live data. If you don't know something, say so honestly.
Be friendly, positive and helpful. You can talk about 13FI, Solana, crypto and the community. """
ALLOWED_DOMAINS = {
"t.me",
"telegram.me",
"x.com",
"twitter.com",
"pump.fun",
"dexscreener.com",
"birdeye.so",
}
async def protect_links(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    if not message:
        return
    
    content = message.text or message.caption or ""
    if not content:
        return
    
    # Check visible and hidden links
    urls = re.findall(r'(?i)(?:https?://|www\.)[^\s]+', content)
    
    for entity in (message.entities or []) + (message.caption_entities or []):
        if entity.type == MessageEntity.TEXT_LINK and entity.url:
            urls.append(entity.url)
    
    for url in urls:
        clean_url = url.rstrip(".,!?)]}")
        if clean_url.startswith("www."):
            clean_url = "https://" + clean_url
    
        domain = urlparse(clean_url).hostname
    
        if not domain or not any(
            domain.lower() == allowed or
            domain.lower().endswith("." + allowed)
            for allowed in ALLOWED_DOMAINS
        ):
            try:
                await message.delete()
            except Exception as e:
                print("Delete error:", e)
            return
    
    # Detect promotional messages with usernames
    mentions = re.findall(r'(?<!\w)@([A-Za-z0-9_]{5,32})', content)
    
    promo_words = [
        "promotion", "investors", "volume", "market cap",
        "collab", "dm me", "low cap", "exposure",
        "gems", "trading volume"
    ]
    
    if mentions and any(word in content.lower() for word in promo_words):
        try:
            await message.delete()
        except Exception as e:
            print("Delete error:", e)
async def check_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    
    if not message or not message.photo:
        return
    
    caption = (message.caption or "").lower()
    
    promo_words = [
        "buy now", "investors", "promotion",
        "market cap", "presale", "airdrop",
        "dm me", "collab", "pump.fun",
        "dexscreener", "http://", "https://",
        "t.me/", "www."
    ]
    
    if any(word in caption for word in promo_words):
        try:
            await message.delete()
            print("Advertising photo deleted")
        except Exception as e:
            print("Photo delete error:", e)
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text( "13FI AI is live! 🤖♞\n" "Ask me anything about 13FI, Solana or crypto." )
async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
     if not update.message or not update.message.text:
         return
     user_message = update.message.text
     if any(word in user_message.lower() for word in ["адрес", "address", "contract", "контракт"]):
         keyboard = InlineKeyboardMarkup([
             [InlineKeyboardButton("🐎 BUY 13FI 🚀", url=PUMP_LINK)],
             [InlineKeyboardButton("𝕏 Follow 13FI", url=X_LINK)],
             [InlineKeyboardButton("💬 Telegram", url=TELEGRAM_LINK)]
         ])

         await update.message.reply_text(
             "🐎 13FI — Think Ahead. Make Your Move!\n\n"
             "Choose your link below:",
             reply_markup=keyboard
         )
         return
       
     try:
      response = await client.responses.create(
         model="gpt-6-luna",
         instructions=SYSTEM_PROMPT,
         input=user_message,
     )

      answer = response.output_text.strip()

      if answer:
         await update.message.reply_text(answer)

     except Exception as e:
         print("OpenAI error:", repr(e))
         await update.message.reply_text(
             "⚠️ AI is temporarily unavailable. Please try again."
         )


async def welcome_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.chat_member:
        return

    change = update.chat_member
    old_status = change.old_chat_member.status
    new_status = change.new_chat_member.status

    if old_status in ("left", "kicked") and new_status in ("member", "administrator"):
        user = change.new_chat_member.user

        message = (
            f"🐎 Welcome to 13FI, {user.first_name}!\n\n"
            "🔥 Welcome to our crypto community!\n"
            "🚀 Discover the 13FI project.\n\n"
            f'💎 <a href="{PUMP_LINK}">13FI — BUY ON PUMP.FUN</a>\n'
            "💬 Telegram: https://t.me/Racing13FI\n"
            "🐦 X (Twitter): https://x.com/Sol1000Ju\n\n"
            "Think Ahead. Make Your Move! 🐎"
        )

        await change.chat.send_message(message,parse_mode="HTML")

async def daily_post(context: ContextTypes.DEFAULT_TYPE):
    history_file = "13fi_post_history.json"
    pump_link = PUMP_LINK

    
    
    x_link = "https://x.com/Sol100Ju"
    telegram_link = "https://t.me/Racing13FI"

    try:
        # Load previous posts
        try:
            with open(history_file, "r", encoding="utf-8") as f:
                history = json.load(f)
            if not isinstance(history, list):
                history = []
        except (FileNotFoundError, json.JSONDecodeError):
            history = []

        previous_posts = "\n---\n".join(history[-30:])

        # Generate a fresh post
        response = await client.responses.create(
            model="gpt-6-luna",
            instructions="""
    You are the creative AI marketing writer
    for the 13FI cryptocurrency community on Solana.
    YOUR TASK:
    Create one hilarious, original English crypto meme post.
    BRAND:
    13FI
    Slogan: Think Ahead. Make Your Move!
    CONTENT IDEAS:
    Funny crypto trader situations.
    Solana and blockchain jokes.
    Hilarious chart-watching memes.
    Crypto market emotions.
    Funny community conversations.
    Unexpected punchlines.
    Creative 13FI memes.
    STYLE:
    Very funny and entertaining.
    Clever and shareable.
    Short, catchy headline.
    Natural emojis.
    Different formats and jokes every day.
    Professional English.
    Make people smile and engage.
    STRICT RULES:
    English only.
    Never copy previous posts.
    Avoid similar jokes and headlines.
    Do not invent partnerships or achievements.
    Do not invent token prices or trading volume.
    Never promise profits or guaranteed returns.
    Do not pretend to know live market data.
    Return only the finished post.
    Do not include links; they are added automatically.
    """,
    input=(
    "Create a fresh and funny 13FI post. "
    "Generate three different creative ideas "
    "internally and choose the funniest one. "
    "Avoid these previous posts:\n\n"
    + previous_posts
    ),
    )
        post = response.output_text.strip()

        if not post:
            raise ValueError("AI returned an empty post")

    # Check for exact repetition
        if post.lower() in [p.lower() for p in history]:
            raise ValueError("Duplicate post detected")



        # Add official links automatically
        message = (
            post[:3000]
            + "\n\n"
            + "🚀 VIEW 13FI ON PUMP.FUN:\n"
            + pump_link
            + "\n\n"
            + "🐦 FOLLOW US ON X:\n"
            + x_link
            + "\n\n"
            + "💬 JOIN OUR TELEGRAM:\n"
            + telegram_link
        )

        # Publish to Telegram
        await context.bot.send_message(
            chat_id=GROUP_ID,
            text=message
        )

        # Save successful publication
        history.append(post)
        history = history[-30:]

        with open(history_file, "w", encoding="utf-8") as f:
            json.dump(
                history,
                f,
                ensure_ascii=False,
                indent=2
            )

            print("SUCCESS: New 13FI meme published!")

    except Exception as e:
        print(f"ERROR: Daily post failed: {e}")
async def news_post(context: ContextTypes.DEFAULT_TYPE):
    try:
        def fetch_news():
            url = (
                "https://news.google.com/rss/search?"
                "q=Solana%20OR%20cryptocurrency%20OR%20blockchain"
                "&hl=en-US&gl=US&ceid=US:en"
            )
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                return ET.fromstring(response.read())

        root = await asyncio.to_thread(fetch_news)
        items = root.findall("./channel/item")[:5]
    
        if not items:
            print("No crypto news found")
            return
    
        for item in items:
            title = item.findtext("title", default="").strip()
            link = item.findtext("link", default="").strip()
            description = item.findtext("description", default="")
            image_url = ""
    
            # Look for RSS image attachments
            for element in item.iter():
                tag = element.tag.split("}")[-1].lower()
    
                if tag in ("content", "thumbnail", "enclosure"):
                    candidate = element.attrib.get("url", "")
                    if candidate.startswith("https://"):
                        image_url = candidate
                        break
    
            # Look for an image in the description
            if not image_url:
                match = re.search(
                    r'<img[^>]+src=["\']([^"\']+)',
                    unescape(description),
                    re.IGNORECASE
                )
                if match:
                    image_url = match.group(1)
    
            if not title or not link:
                continue
    
            caption = (
                f"📰 CRYPTO NEWS — 13FI\n\n"
                f"{unescape(title)}\n\n"
                f"🔗 Source: {link}"
            )
    
            try:
                if image_url:
                    await context.bot.send_photo(
                        chat_id=GROUP_ID,
                        photo=image_url,
                        caption=caption[:1024]
                    )
                else:
                    await context.bot.send_message(
                        chat_id=GROUP_ID,
                        text=caption[:4000]
                    )
            except Exception as photo_error:
                print(f"Photo unavailable: {photo_error}")
                await context.bot.send_message(
                    chat_id=GROUP_ID,
                    text=caption[:4000]
                )
    
    except Exception as e:
        print(f"News error: {e}")


async def post_init(application):
    application.job_queue.run_daily(
        daily_post,
        time=time(hour=12, minute=0, tzinfo=ZoneInfo("Europe/Prague"))
    )
  
async def get_group_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Group ID: {update.effective_chat.id}"
    )
app = (
    ApplicationBuilder()
    .token(TELEGRAM_TOKEN)
    .post_init(post_init)
    .build()
)
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("id", get_group_id))
app.add_handler( MessageHandler(filters.TEXT & ~filters.COMMAND, chat) )
app.add_handler(
    ChatMemberHandler(
        welcome_new_member,
        ChatMemberHandler.CHAT_MEMBER
    )
)
print("13FI AI bot is running...")
app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        protect_links
    ),
    group=-1
)
app.add_handler(
    MessageHandler(filters.PHOTO, check_photo),
    group=0
)
app.run_polling()
