import requests
import discord
from discord.ext import tasks, commands
import os
import asyncio
import random
import time
from datetime import datetime, timedelta

# --- 설정값 ---
TOKEN = os.environ.get('DISCORD_BOT_TOKEN')
CHANNEL_ID = 1483703185662152795
# ----------------

if not TOKEN:
    raise RuntimeError("DISCORD_BOT_TOKEN environment variable is not set.")

CGV_THEATERS = {"0013": "영등포 (ScreenX)", "0011": "용산 (IMAX/4DX)"}
MEGA_THEATERS = {
    "4651": "메가박스 하남스타필드 (MX4D/돌비)",
    "1222": "메가박스 남양주현대아울렛 (돌비)"
}
KEYWORDS = ["귀멸", "무한성", "귀칼", "DEMON SLAYER", "특전", "DOLBY", "MX4D"]


def create_bot():
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix="!", intents=intents)

    @bot.command()
    async def 테스트(ctx):
        await ctx.send("✅ **60초 감시 모드 가동 중!**\n현재 영등포, 용산, 하남, 남양주를 훑고 있습니다. 🔥")

    async def send_alert(theater_name, date, word, link):
        channel = bot.get_channel(CHANNEL_ID)
        if channel:
            formatted_date = f"{date[4:6]}/{date[6:8]}"
            await channel.send(
                f"🚨 **[긴급 감지!] {theater_name} / {formatted_date}** 🚨\n"
                f"🎬 키워드 포착: `{word}`\n"
                f"지금 바로 예매창으로 돌진하세요! @everyone\n🔗 {link}"
            )

    @tasks.loop(seconds=60)
    async def check_theaters():
        today = datetime.now()
        date_list = [(today + timedelta(days=i)).strftime("%Y%m%d") for i in range(14)]

        # 1. CGV 감시
        for t_code, t_name in CGV_THEATERS.items():
            for date in date_list:
                try:
                    url = f"http://m.cgv.co.kr/Schedule/GetScheduleList.aspx?tc={t_code}&ymd={date}&f=0"
                    res = requests.get(url, timeout=5)
                    found = next((w for w in KEYWORDS if w.upper() in res.text.upper()), None)
                    if found:
                        await send_alert(t_name, date, found, "http://m.cgv.co.kr")
                    await asyncio.sleep(random.uniform(0.1, 0.3))
                except:
                    pass

        # 2. 메가박스 감시
        for m_code, m_name in MEGA_THEATERS.items():
            for date in date_list:
                try:
                    url = "https://www.megabox.co.kr/on/oh/ohc/Brch/scheduleList.do"
                    data = {"brchNo": m_code, "playDe": date, "detailType": "ALL"}
                    res = requests.post(url, data=data, timeout=5).json()
                    movie_list = res.get('megaList', [])
                    for movie in movie_list:
                        title = movie.get('movieNm', '')
                        found = next((w for w in KEYWORDS if w.upper() in title.upper()), None)
                        if found:
                            await send_alert(m_name, date, found, "https://m.megabox.co.kr")
                    await asyncio.sleep(random.uniform(0.1, 0.3))
                except:
                    pass

        await asyncio.sleep(random.uniform(1, 5))

    @check_theaters.before_loop
    async def before_check():
        await bot.wait_until_ready()

    @check_theaters.error
    async def check_theaters_error(error):
        print(f"[Task Error] check_theaters 오류: {error} — 재시작 시도 중...")
        if not check_theaters.is_running():
            check_theaters.restart()

    @bot.event
    async def on_ready():
        print('Logged in as {0.user}'.format(bot))
        print(f"[{bot.user.name}] 60초 감시 모드 가동: 영등포/용산/하남/남양주")
        if not check_theaters.is_running():
            check_theaters.start()

    return bot


# --- 자동 재시작 루프 ---
while True:
    try:
        bot = create_bot()
        bot.run(TOKEN, reconnect=True)
    except KeyboardInterrupt:
        print("[Bot] 사용자에 의해 종료됩니다.")
        break
    except Exception as e:
        print(f"[Error] 봇 충돌 감지: {e}")
        print("[Restart] 5초 후 자동 재시작...")
        time.sleep(5)
