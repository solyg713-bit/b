import asyncio
import json
import os
import random
import re
import time
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

# ============ عدّل هنا براحتك ===========OKEN = "MTU4MzA2NDIxNDMwNDU5MTk1Ng.GO1vEJ.URDaFQLKyXaAGIa95VnDDYBrUzBiSJbKyF4bhU"
# (اسم الرتبة، اللون، الصلاحيات) مرتبين من الأعلى للأقل
ROLES = [
    ("👑 الإدارة", 0xE74C3C, discord.Permissions(manage_guild=True, manage_channels=True,
        manage_roles=True, manage_messages=True, kick_members=True,
        ban_members=True, moderate_members=True)),
    ("🛡️ المشرفين", 0x3498DB, discord.Permissions(manage_messages=True,
        kick_members=True, moderate_members=True)),
    ("🎧 الدعم", 0x2ECC71, discord.Permissions(manage_messages=True)),
    ("🎉 منظم الفعاليات", 0xE91E63, discord.Permissions.none()),
    ("🎨 المصمم", 0x9B59B6, discord.Permissions.none()),
    ("🎮 جيمر", 0x1ABC9C, discord.Permissions.none()),
    ("👑 أسطورة | لفل 50", 0xFFD700, discord.Permissions.none()),
    ("💎 ماسي | لفل 30", 0x00E5FF, discord.Permissions.none()),
    ("🥇 ذهبي | لفل 20", 0xF1C40F, discord.Permissions.none()),
    ("🥈 فضي | لفل 10", 0xBDC3C7, discord.Permissions.none()),
    ("🥉 برونزي | لفل 5", 0xCD7F32, discord.Permissions.none()),
    ("⭐ عضو", 0x95A5A6, discord.Permissions.none()),
]
# اللفل : الرتبة اللي ياخدها
LEVEL_ROLES = {5: "🥉 برونزي | لفل 5", 10: "🥈 فضي | لفل 10", 20: "🥇 ذهبي | لفل 20",
               30: "💎 ماسي | لفل 30", 50: "👑 أسطورة | لفل 50"}
LEVEL_CHANNEL = "🎖️・اللفلات"
WELCOME_CHANNEL = "👋・الترحيب"
STAFF = ["👑 الإدارة", "🛡️ المشرفين", "🎧 الدعم"]
MEMBER_ROLE = "⭐ عضو"

# النوع: public للكل / readonly قراءة بس / staff للإدارة بس
LAYOUT = [
    ("📌 المعلومات", "readonly", ["👋・الترحيب", "📜・القوانين", "📢・الإعلانات", "🎖️・اللفلات"], []),
    ("📝 التقديمات", "readonly", ["📝・قدّم-هنا"], []),
    ("💬 العام", "public", ["💬・الشات", "📸・الصور", "🤖・الأوامر", "😂・الميمز", "💡・الاقتراحات"], []),
    ("🎮 الألعاب", "public", ["🎮・جيمرز", "🔎・دور-على-تيم", "🎬・الكليبات"], ["🎮 سكواد 1", "🎮 سكواد 2"]),
    ("🎉 الفعاليات", "readonly", ["🎁・الجيف-أواي", "📅・الفعاليات"], []),
    ("🔊 الرومات الصوتية", "public", [], ["🔊 عام 1", "🔊 عام 2", "🎵 مزيكا", "📚 مذاكرة"]),
    ("🔒 الإدارة", "staff", ["🗂️・شات-الإدارة", "📥・مراجعة-التقديمات", "📋・السجل"], ["🔒 اجتماع"]),
]

# كل تقديم: لحد 5 أسئلة، والسؤال لحد 45 حرف
APPLICATIONS = {
    "mod": ("🛡️ تقديم مشرف", "🛡️ المشرفين",
            ["اسمك وسنك؟", "بتفتح كام ساعة في اليوم؟", "خبرتك في الإشراف؟",
             "لو اتنين اتخانقوا هتعمل إيه؟", "ليه نختارك؟"]),
    "support": ("🎧 تقديم دعم", "🎧 الدعم",
                ["اسمك وسنك؟", "بتفتح كام ساعة في اليوم؟", "ليه عايز تبقى دعم؟"]),
}

RULES = ("**📜 القوانين**\n1. الاحترام للكل.\n2. ممنوع السبام والإعلانات.\n"
         "3. ممنوع المحتوى المخل.\n4. ممنوع الإساءة لسيرفرات أو أشخاص.\n"
         "5. قرارات الإدارة تتناقش في الخاص.")
REVIEW = "📥・مراجعة-التقديمات"
# =========================================


DATA_FILE = "data.json"
LOG_CHANNEL = "📋・السجل"
CUR = "🪙"
SHOP = {"vip": ("💎 VIP", 5000), "star": ("🌟 نجم", 2000), "cookie": ("🍪 كوكي", 100)}
INVITE = re.compile(r"(discord\.gg|discord(app)?\.com/invite)/\S+", re.I)


def load():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


DB = load()


def save():
    with open(DATA_FILE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(DB, f, ensure_ascii=False)
    os.replace(DATA_FILE + ".tmp", DATA_FILE)


def user(guild_id, user_id):
    return DB.setdefault(f"{guild_id}:{user_id}", {
        "coins": 0, "xp": 0, "warns": [], "items": [], "daily": 0, "work": 0})


def level(xp):
    return int((xp / 100) ** 0.5)


def embed(title, text="", color=0x5865F2):
    return discord.Embed(title=title, description=text, color=color)


async def log(guild, text):
    ch = discord.utils.get(guild.text_channels, name=LOG_CHANNEL)
    if ch:
        await ch.send(embed=embed("📋 سجل", text), allowed_mentions=discord.AllowedMentions.none())


async def allowed(i, member):
    """يمنع إنك تعاقب حد رتبته زيك أو أعلى"""
    if member == i.user or member == i.guild.owner or (
            i.user != i.guild.owner and member.top_role >= i.user.top_role):
        await i.response.send_message("مينفعش تعمل كده مع العضو ده.", ephemeral=True)
        return False
    return True


def perms(**kw):
    return app_commands.default_permissions(**kw)


# ================= التيكتات =================
class TicketPanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🎫 افتح تيكت", style=discord.ButtonStyle.primary, custom_id="ticket:open")
    async def open(self, i: discord.Interaction, _):
        await i.response.defer(ephemeral=True)
        name = f"ticket-{i.user.id}"
        old = discord.utils.get(i.guild.text_channels, name=name)
        if old:
            return await i.followup.send(f"عندك تيكت مفتوح: {old.mention}", ephemeral=True)
        see = discord.PermissionOverwrite(view_channel=True, send_messages=True)
        ow = {i.guild.default_role: discord.PermissionOverwrite(view_channel=False),
              i.user: see, i.guild.me: see}
        support = discord.utils.get(i.guild.roles, name="🎧 الدعم")
        if support:
            ow[support] = see
        ch = await i.guild.create_text_channel(name, overwrites=ow)
        await ch.send(f"أهلاً {i.user.mention}، اكتب مشكلتك. للقفل: `/close`")
        await i.followup.send(f"اتفتح: {ch.mention}", ephemeral=True)


class Systems(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cooldown = {}
        self.spam = {}

    async def cog_app_command_error(self, i, error):
        print(repr(error))
        msg = "حصل خطأ. اتأكد من صلاحيات البوت وإن رتبته فوق."
        send = i.followup.send if i.response.is_done() else i.response.send_message
        await send(msg, ephemeral=True)

    # ================= الحماية واللفلات =================
    @commands.Cog.listener()
    async def on_message(self, m):
        if m.author.bot or not m.guild:
            return
        key, now = (m.guild.id, m.author.id), time.time()
        if not m.author.guild_permissions.manage_messages:
            if INVITE.search(m.content):
                await m.delete()
                return await log(m.guild, f"اتمسح لينك دعوة من {m.author.mention}")
            recent = [t for t in self.spam.get(key, []) if now - t < 5] + [now]
            self.spam[key] = recent
            if len(recent) >= 7:
                self.spam[key] = []
                await m.author.timeout(timedelta(minutes=5), reason="سبام")
                return await log(m.guild, f"تايم أوت سبام: {m.author.mention}")
        if now - self.cooldown.get(key, 0) < 60:
            return
        self.cooldown[key] = now
        data = user(*key)
        before = level(data["xp"])
        data["xp"] += random.randint(15, 25)
        save()
        if level(data["xp"]) > before:
            new = level(data["xp"])
            text = f"🎉 مبروك {m.author.mention} وصلت **لفل {new}**"
            earned = [n for lv, n in LEVEL_ROLES.items() if new >= lv]
            role = discord.utils.get(m.guild.roles, name=earned[-1]) if earned else None
            if role and role not in m.author.roles:
                await m.author.add_roles(role)
                text += f" وخدت رتبة **{role.name}**"
            channel = discord.utils.get(m.guild.text_channels, name=LEVEL_CHANNEL) or m.channel
            await channel.send(text)

    # ================= الإشراف (12) =================
    @app_commands.command(description="حظر عضو")
    @perms(ban_members=True)
    async def ban(self, i: discord.Interaction, member: discord.Member, reason: str = "بدون سبب"):
        if await allowed(i, member):
            await member.ban(reason=reason)
            await i.response.send_message(f"🔨 اتحظر {member}")
            await log(i.guild, f"{i.user.mention} حظر {member}: {reason}")

    @app_commands.command(description="فك الحظر بالـID")
    @perms(ban_members=True)
    async def unban(self, i: discord.Interaction, user_id: str):
        await i.guild.unban(discord.Object(id=int(user_id)))
        await i.response.send_message("✅ اتفك الحظر")

    @app_commands.command(description="طرد عضو")
    @perms(kick_members=True)
    async def kick(self, i: discord.Interaction, member: discord.Member, reason: str = "بدون سبب"):
        if await allowed(i, member):
            await member.kick(reason=reason)
            await i.response.send_message(f"👢 اتطرد {member}")
            await log(i.guild, f"{i.user.mention} طرد {member}: {reason}")

    @app_commands.command(description="تايم أوت بالدقايق")
    @perms(moderate_members=True)
    async def timeout(self, i: discord.Interaction, member: discord.Member,
                      minutes: app_commands.Range[int, 1, 40320]):
        if await allowed(i, member):
            await member.timeout(timedelta(minutes=minutes))
            await i.response.send_message(f"🔇 {member.mention} لمدة {minutes} دقيقة")

    @app_commands.command(description="فك التايم أوت")
    @perms(moderate_members=True)
    async def untimeout(self, i: discord.Interaction, member: discord.Member):
        if await allowed(i, member):
            await member.timeout(None)
            await i.response.send_message("🔊 اتفك")

    @app_commands.command(description="تحذير عضو")
    @perms(moderate_members=True)
    async def warn(self, i: discord.Interaction, member: discord.Member, reason: str):
        if await allowed(i, member):
            data = user(i.guild.id, member.id)
            data["warns"].append(reason)
            save()
            await i.response.send_message(f"⚠️ {member.mention} تحذير #{len(data['warns'])}: {reason}")
            await log(i.guild, f"{i.user.mention} حذر {member.mention}: {reason}")

    @app_commands.command(description="عرض التحذيرات")
    @perms(moderate_members=True)
    async def warnings(self, i: discord.Interaction, member: discord.Member):
        items = user(i.guild.id, member.id)["warns"][-10:]
        await i.response.send_message(embed=embed("⚠️ التحذيرات", "\n".join(items) or "نضيف"), ephemeral=True)

    @app_commands.command(description="مسح التحذيرات")
    @perms(manage_guild=True)
    async def clearwarns(self, i: discord.Interaction, member: discord.Member):
        user(i.guild.id, member.id)["warns"] = []
        save()
        await i.response.send_message("✅ اتمسحت")

    @app_commands.command(description="مسح رسايل")
    @perms(manage_messages=True)
    async def clear(self, i: discord.Interaction, amount: app_commands.Range[int, 1, 100]):
        await i.response.defer(ephemeral=True)
        done = await i.channel.purge(limit=amount)
        await i.followup.send(f"🧹 اتمسح {len(done)}", ephemeral=True)

    @app_commands.command(description="سلو مود بالثواني")
    @perms(manage_channels=True)
    async def slowmode(self, i: discord.Interaction, seconds: app_commands.Range[int, 0, 21600]):
        await i.channel.edit(slowmode_delay=seconds)
        await i.response.send_message(f"🐢 {seconds} ثانية")

    async def set_lock(self, i, locked):
        ow = i.channel.overwrites_for(i.guild.default_role)
        ow.send_messages = False if locked else None
        await i.channel.set_permissions(i.guild.default_role, overwrite=ow)
        await i.response.send_message("🔒 اتقفل" if locked else "🔓 اتفتح")

    @app_commands.command(description="قفل الروم")
    @perms(manage_channels=True)
    async def lock(self, i: discord.Interaction):
        await self.set_lock(i, True)

    @app_commands.command(description="فتح الروم")
    @perms(manage_channels=True)
    async def unlock(self, i: discord.Interaction):
        await self.set_lock(i, False)

    # ================= المعلومات (6) =================
    @app_commands.command(description="سرعة البوت")
    async def ping(self, i: discord.Interaction):
        await i.response.send_message(f"🏓 {round(self.bot.latency * 1000)}ms")

    @app_commands.command(description="معلومات السيرفر")
    async def serverinfo(self, i: discord.Interaction):
        g = i.guild
        await i.response.send_message(embed=embed(g.name,
            f"الأعضاء: {g.member_count}\nالرومات: {len(g.channels)}\nالرتب: {len(g.roles)}\n"
            f"البوستات: {g.premium_subscription_count}"))

    @app_commands.command(description="معلومات عضو")
    async def userinfo(self, i: discord.Interaction, member: discord.Member = None):
        m = member or i.user
        await i.response.send_message(embed=embed(str(m),
            f"الحساب: {discord.utils.format_dt(m.created_at, 'R')}\n"
            f"دخل: {discord.utils.format_dt(m.joined_at, 'R')}\nأعلى رتبة: {m.top_role.mention}"))

    @app_commands.command(description="صورة العضو")
    async def avatar(self, i: discord.Interaction, member: discord.Member = None):
        m = member or i.user
        await i.response.send_message(embed=embed(str(m)).set_image(url=m.display_avatar.url))

    @app_commands.command(description="عدد الأعضاء")
    async def membercount(self, i: discord.Interaction):
        await i.response.send_message(f"👥 {i.guild.member_count}")

    @app_commands.command(description="كل الأوامر")
    async def help(self, i: discord.Interaction):
        names = " ".join(f"`/{c.name}`" for c in self.bot.tree.get_commands())
        await i.response.send_message(embed=embed("📖 الأوامر", names), ephemeral=True)

    # ================= الاقتصاد (8) =================
    async def reward(self, i, field, wait, amount):
        data = user(i.guild.id, i.user.id)
        ready = data[field] + wait
        if time.time() < ready:
            return await i.response.send_message(f"استنى، ارجع <t:{int(ready)}:R>", ephemeral=True)
        data[field] = time.time()
        data["coins"] += amount
        save()
        await i.response.send_message(f"💰 خدت {amount} {CUR}")

    @app_commands.command(description="رصيدك")
    async def balance(self, i: discord.Interaction, member: discord.Member = None):
        m = member or i.user
        await i.response.send_message(f"{m.display_name}: {user(i.guild.id, m.id)['coins']} {CUR}")

    @app_commands.command(description="المكافأة اليومية")
    async def daily(self, i: discord.Interaction):
        await self.reward(i, "daily", 86400, 500)

    @app_commands.command(description="اشتغل واكسب")
    async def work(self, i: discord.Interaction):
        await self.reward(i, "work", 3600, random.randint(50, 200))

    @app_commands.command(description="حوّل فلوس")
    async def pay(self, i: discord.Interaction, member: discord.Member,
                  amount: app_commands.Range[int, 1]):
        me = user(i.guild.id, i.user.id)
        if member.bot or member == i.user or me["coins"] < amount:
            return await i.response.send_message("التحويل مينفعش.", ephemeral=True)
        me["coins"] -= amount
        user(i.guild.id, member.id)["coins"] += amount
        save()
        await i.response.send_message(f"✅ حولت {amount} {CUR} لـ {member.mention}")

    @app_commands.command(description="المتجر")
    async def shop(self, i: discord.Interaction):
        text = "\n".join(f"`{k}` {n}: {p} {CUR}" for k, (n, p) in SHOP.items())
        await i.response.send_message(embed=embed("🛒 المتجر", text))

    @app_commands.command(description="اشتري من المتجر")
    @app_commands.choices(item=[app_commands.Choice(name=v[0], value=k) for k, v in SHOP.items()])
    async def buy(self, i: discord.Interaction, item: str):
        data, (name, price) = user(i.guild.id, i.user.id), SHOP[item]
        if data["coins"] < price:
            return await i.response.send_message("رصيدك مش كفاية.", ephemeral=True)
        data["coins"] -= price
        data["items"].append(name)
        save()
        await i.response.send_message(f"🛍️ اشتريت {name}")

    @app_commands.command(description="حاجاتك")
    async def inventory(self, i: discord.Interaction):
        items = user(i.guild.id, i.user.id)["items"]
        await i.response.send_message(", ".join(items[-50:]) or "فاضي", ephemeral=True)

    async def board(self, i, field, title):
        prefix = f"{i.guild.id}:"
        rows = sorted(((k[len(prefix):], v[field]) for k, v in DB.items() if k.startswith(prefix)),
                      key=lambda r: r[1], reverse=True)[:10]
        text = "\n".join(f"**{n}.** <@{u}>: {v}" for n, (u, v) in enumerate(rows, 1))
        await i.response.send_message(embed=embed(title, text or "لسه مفيش"))

    @app_commands.command(description="أغنى 10")
    async def richest(self, i: discord.Interaction):
        await self.board(i, "coins", "💰 الأغنى")

    # ================= اللفلات (2) =================
    @app_commands.command(description="لفلك")
    async def rank(self, i: discord.Interaction, member: discord.Member = None):
        m = member or i.user
        xp = user(i.guild.id, m.id)["xp"]
        await i.response.send_message(embed=embed(m.display_name, f"لفل {level(xp)} | XP {xp}"))

    @app_commands.command(description="أعلى 10 في التفاعل")
    async def top(self, i: discord.Interaction):
        await self.board(i, "xp", "🏆 المتصدرين")

    # ================= التيكتات (3) =================
    @app_commands.command(description="ابعت بانل التيكت")
    @perms(manage_guild=True)
    async def ticketpanel(self, i: discord.Interaction):
        await i.channel.send(embed=embed("🎫 الدعم", "دوس الزرار"), view=TicketPanel())
        await i.response.send_message("✅", ephemeral=True)

    @app_commands.command(description="اقفل التيكت")
    async def close(self, i: discord.Interaction):
        name = i.channel.name
        if not name.startswith("ticket-") or not (
                name == f"ticket-{i.user.id}" or i.user.guild_permissions.manage_messages):
            return await i.response.send_message("مينفعش هنا.", ephemeral=True)
        await i.response.send_message("🔒 هيتقفل خلال 5 ثواني")
        await asyncio.sleep(5)
        await i.channel.delete()

    @app_commands.command(description="ضيف عضو للتيكت")
    @perms(manage_messages=True)
    async def adduser(self, i: discord.Interaction, member: discord.Member):
        if not i.channel.name.startswith("ticket-"):
            return await i.response.send_message("ده مش تيكت.", ephemeral=True)
        await i.channel.set_permissions(member, view_channel=True, send_messages=True)
        await i.response.send_message(f"➕ {member.mention}")

    # ================= فعاليات وأدوات (4) =================
    @app_commands.command(description="جيف أواي")
    @perms(manage_guild=True)
    async def giveaway(self, i: discord.Interaction, prize: str,
                       minutes: app_commands.Range[int, 1, 1440]):
        end = int(time.time()) + minutes * 60
        await i.response.send_message(embed=embed("🎁 جيف أواي", f"{prize}\nينتهي <t:{end}:R>"))
        msg = await i.original_response()
        await msg.add_reaction("🎉")
        await asyncio.sleep(minutes * 60)
        msg = await i.channel.fetch_message(msg.id)
        users = [u async for u in msg.reactions[0].users() if not u.bot]
        await i.channel.send(f"🏆 {random.choice(users).mention} كسب {prize}" if users else "محدش شارك")

    @app_commands.command(description="تصويت")
    async def poll(self, i: discord.Interaction, question: app_commands.Range[str, 1, 300],
                   first: app_commands.Range[str, 1, 55], second: app_commands.Range[str, 1, 55]):
        p = discord.Poll(question=question, duration=timedelta(hours=24))
        p.add_answer(text=first)
        p.add_answer(text=second)
        await i.response.send_message(poll=p)

    @app_commands.command(description="إعلان")
    @perms(manage_guild=True)
    async def announce(self, i: discord.Interaction, channel: discord.TextChannel, text: str):
        await channel.send(embed=embed("📢 إعلان", text, 0xF1C40F))
        await i.response.send_message("✅", ephemeral=True)

    @app_commands.command(description="فكرني بعد كام دقيقة")
    async def remind(self, i: discord.Interaction,
                     minutes: app_commands.Range[int, 1, 1440], text: str):
        await i.response.send_message("⏰ ماشي", ephemeral=True)
        await asyncio.sleep(minutes * 60)
        await i.channel.send(f"⏰ {i.user.mention} {text}",
                             allowed_mentions=discord.AllowedMentions(users=[i.user], everyone=False, roles=False))

    # ================= ترفيه (4) =================
    @app_commands.command(description="ملك ولا كتابة")
    async def coinflip(self, i: discord.Interaction):
        await i.response.send_message(random.choice(["👑 ملك", "✍️ كتابة"]))

    @app_commands.command(description="ارمي الزهر")
    async def dice(self, i: discord.Interaction):
        await i.response.send_message(f"🎲 {random.randint(1, 6)}")

    @app_commands.command(description="حجر ورقة مقص")
    @app_commands.choices(pick=[app_commands.Choice(name=x, value=x) for x in ("حجر", "ورقة", "مقص")])
    async def rps(self, i: discord.Interaction, pick: str):
        other = random.choice(["حجر", "ورقة", "مقص"])
        wins = {"حجر": "مقص", "ورقة": "حجر", "مقص": "ورقة"}
        result = "تعادل" if pick == other else "كسبت" if wins[pick] == other else "خسرت"
        await i.response.send_message(f"أنا: {other}، {result}")

    @app_commands.command(name="8ball", description="اسأل الكورة")
    async def eightball(self, i: discord.Interaction, question: str):
        await i.response.send_message(random.choice(["أكيد", "لأ", "ممكن", "اسأل تاني", "مستحيل"]))


# ================= التقديمات والبناء =================
class ApplyModal(discord.ui.Modal):
    def __init__(self, kind):
        title, _, questions = APPLICATIONS[kind]
        super().__init__(title=title)
        self.kind = kind
        for q in questions:
            item = discord.ui.TextInput(label=q, style=discord.TextStyle.paragraph, max_length=500)
            self.add_item(item)

    async def on_submit(self, i: discord.Interaction):
        channel = discord.utils.get(i.guild.text_channels, name=REVIEW)
        if not channel:
            return await i.response.send_message("روم المراجعة مش موجود، كلم الإدارة.", ephemeral=True)
        embed = discord.Embed(title=APPLICATIONS[self.kind][0], description=i.user.mention, color=0xF1C40F)
        for item in self.children:
            embed.add_field(name=item.label, value=item.value, inline=False)
        view = discord.ui.View(timeout=None)
        view.add_item(Decision("ok", self.kind, i.user.id))
        view.add_item(Decision("no", self.kind, i.user.id))
        await channel.send(embed=embed, view=view)
        await i.response.send_message("✅ تقديمك وصل للإدارة.", ephemeral=True)


class Decision(discord.ui.DynamicItem[discord.ui.Button],
               template=r"app:(?P<action>ok|no):(?P<kind>\w+):(?P<uid>\d+)"):
    def __init__(self, action, kind, uid):
        ok = action == "ok"
        super().__init__(discord.ui.Button(
            label="قبول" if ok else "رفض",
            style=discord.ButtonStyle.success if ok else discord.ButtonStyle.danger,
            custom_id=f"app:{action}:{kind}:{uid}"))
        self.action, self.kind, self.uid = action, kind, int(uid)

    @classmethod
    async def from_custom_id(cls, i, item, match):
        return cls(match["action"], match["kind"], match["uid"])

    async def callback(self, i: discord.Interaction):
        if not i.user.guild_permissions.manage_roles:
            return await i.response.send_message("القرار للإدارة بس.", ephemeral=True)
        await i.response.defer()
        try:
            member = i.guild.get_member(self.uid) or await i.guild.fetch_member(self.uid)
        except discord.NotFound:
            return await i.followup.send("العضو خرج من السيرفر.", ephemeral=True)
        title, role_name, _ = APPLICATIONS[self.kind]
        if self.action == "ok":
            role = discord.utils.get(i.guild.roles, name=role_name)
            if not role:
                return await i.followup.send("الرتبة مش موجودة، شغّل /setup.", ephemeral=True)
            await member.add_roles(role)
        result = "✅ اتقبل" if self.action == "ok" else "❌ اترفض"
        await i.edit_original_response(content=f"{result} بواسطة {i.user.mention}", view=None)
        try:
            await member.send(f"{title} في {i.guild.name}: {result}")
        except discord.Forbidden:
            pass


class ApplyButton(discord.ui.Button):
    def __init__(self, kind):
        super().__init__(label=APPLICATIONS[kind][0], custom_id=f"apply:{kind}",
                         style=discord.ButtonStyle.primary)
        self.kind = kind

    async def callback(self, i: discord.Interaction):
        await i.response.send_modal(ApplyModal(self.kind))


class ApplyPanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        for kind in APPLICATIONS:
            self.add_item(ApplyButton(kind))


class Bot(commands.Bot):
    async def setup_hook(self):
        self.add_view(ApplyPanel())
        self.add_dynamic_items(Decision)
        self.add_view(TicketPanel())
        await self.add_cog(Systems(self))
        await self.tree.sync()


intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = Bot(command_prefix="!", intents=intents,
          allowed_contexts=app_commands.AppCommandContext(guild=True))


def overwrites_for(guild, kind):
    everyone = guild.default_role
    staff = [r for n in STAFF if (r := discord.utils.get(guild.roles, name=n))]
    if kind == "public":
        return {}
    if kind == "readonly":
        ow = {everyone: discord.PermissionOverwrite(send_messages=False)}
    else:
        ow = {everyone: discord.PermissionOverwrite(view_channel=False)}
    for role in staff:
        ow[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True)
    ow[guild.me] = discord.PermissionOverwrite(view_channel=True, send_messages=True)
    return ow


async def post_once(channel, **kwargs):
    async for m in channel.history(limit=20):
        if m.author == channel.guild.me:
            return
    await channel.send(**kwargs)


@bot.tree.command(name="setup", description="ابني السيرفر كله")
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
async def setup(i: discord.Interaction):
    if not i.user.guild_permissions.administrator:
        return await i.response.send_message("للأدمن بس.", ephemeral=True)
    await i.response.defer(ephemeral=True, thinking=True)
    guild = i.guild

    for name, color, perms in ROLES:
        if not discord.utils.get(guild.roles, name=name):
            await guild.create_role(name=name, colour=discord.Colour(color),
                                    permissions=perms, hoist=True)

    for cat_name, kind, texts, voices in LAYOUT:
        ow = overwrites_for(guild, kind)
        cat = discord.utils.get(guild.categories, name=cat_name) \
            or await guild.create_category(cat_name, overwrites=ow)
        for name in texts:
            if not discord.utils.get(cat.text_channels, name=name):
                await cat.create_text_channel(name)
        for name in voices:
            if not discord.utils.get(cat.voice_channels, name=name):
                await cat.create_voice_channel(name)

    rules = discord.utils.get(guild.text_channels, name="📜・القوانين")
    if rules:
        await post_once(rules, content=RULES)
    apply = discord.utils.get(guild.text_channels, name="📝・قدّم-هنا")
    if apply:
        await post_once(apply, content="**📝 اختار التقديم:**", view=ApplyPanel())

    await i.followup.send("✅ السيرفر اتبنى.", ephemeral=True)


@bot.event
async def on_member_join(member):
    guild = member.guild
    role = discord.utils.get(guild.roles, name=MEMBER_ROLE)
    if role:
        await member.add_roles(role)
    channel = discord.utils.get(guild.text_channels, name=WELCOME_CHANNEL)
    if not channel:
        return
    rules = discord.utils.get(guild.text_channels, name="📜・القوانين")
    card = discord.Embed(title=f"🎉 نورت {guild.name}", color=0xF1C40F,
                         description=f"أهلاً {member.mention}!\nإنت العضو رقم **{guild.member_count}** 🔥")
    if rules:
        card.add_field(name="ابدأ من هنا", value=f"اقرا {rules.mention} وبعدين ادخل الشات", inline=False)
    card.set_thumbnail(url=member.display_avatar.url)
    if guild.icon:
        card.set_footer(text=guild.name, icon_url=guild.icon.url)
    await channel.send(content=member.mention, embed=card)


@bot.event
async def on_member_remove(member):
    channel = discord.utils.get(member.guild.text_channels, name=WELCOME_CHANNEL)
    if channel:
        await channel.send(f"👋 **{member.display_name}** مشي من السيرفر.")


bot.run("MTU4MzA2NDIxNDMwNDU5MTk1Ng.GK6nPU.aXoPWkuT-PEU03jmCcCNYL4hb4SgfTBp3V77ko")
