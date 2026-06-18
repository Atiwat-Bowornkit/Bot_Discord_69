import os
import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import yt_dlp as youtube_dl
from keep_alive import keep_alive

# Define intents
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# yt-dlp configuration
youtube_dl.utils.bug_reports_message = lambda: ''

ytdl_format_options = {
    'format': 'bestaudio/best',
    'outtmpl': '%(extractor)s-%(id)s-%(title)s.%(ext)s',
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch',  # Search youtube with keywords if URL not provided
    'source_address': '0.0.0.0',
}

ffmpeg_options = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn',
}

ytdl = youtube_dl.YoutubeDL(ytdl_format_options)

class YTDLSource(discord.PCMVolumeTransformer):
    def __init__(self, source, *, data, volume=0.5):
        super().__init__(source, volume)
        self.data = data
        self.title = data.get('title')
        self.url = data.get('url')

    @classmethod
    async def from_url(cls, url, *, loop=None, stream=False):
        loop = loop or asyncio.get_event_loop()
        data = await loop.run_in_executor(None, lambda: ytdl.extract_info(url, download=not stream))

        if 'entries' in data:
            data = data['entries'][0]

        filename = data['url'] if stream else ytdl.prepare_filename(data)
        
        # Use local ffmpeg binary if present (e.g. downloaded in build.sh)
        ffmpeg_bin = './ffmpeg' if os.path.exists('./ffmpeg') else 'ffmpeg'
        
        return cls(discord.FFmpegPCMAudio(filename, executable=ffmpeg_bin, **ffmpeg_options), data=data)

class MusicPlayer:
    def __init__(self, bot, guild, channel, voice_client):
        self.bot = bot
        self.guild = guild
        self.channel = channel
        self.voice_client = voice_client
        self.queue = asyncio.Queue()
        self.next = asyncio.Event()
        self.current = None
        self.task = self.bot.loop.create_task(self.player_loop())

    async def player_loop(self):
        await self.bot.wait_until_ready()

        while not self.bot.is_closed():
            self.next.clear()

            try:
                # Disconnect after 5 minutes of inactivity
                async with asyncio.timeout(300):
                    source = await self.queue.get()
            except TimeoutError:
                vc = self.guild.voice_client
                if vc and vc.is_connected():
                    await self.channel.send("💤 ไม่เล่นเพลงนานเกิน 5 นาทีแล้วจ้า บอทขอออกจากห้องน้าา")
                    await vc.disconnect()
                self.destroy()
                return

            self.current = source
            
            # Recheck voice client
            vc = self.guild.voice_client
            if not vc or not vc.is_connected():
                break

            vc.play(source, after=lambda e: self.bot.loop.call_soon_threadsafe(self.next.set))
            await self.channel.send(f'🎵 กำลังเล่นเพลง: **{source.title}**')
            
            await self.next.wait()
            self.current = None

    def destroy(self):
        cog = self.bot.get_cog('Music')
        if cog and self.guild.id in cog.players:
            del cog.players[self.guild.id]
        if self.task:
            self.task.cancel()

class Music(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.players = {}

    def get_player(self, guild, channel, voice_client):
        try:
            player = self.players[guild.id]
        except KeyError:
            player = MusicPlayer(self.bot, guild, channel, voice_client)
            self.players[guild.id] = player
        return player

    # === PREFIX COMMANDS ===

    @commands.command(name='join', aliases=['connect'])
    async def join(self, ctx):
        """ให้บอทเข้าห้องเสียง"""
        if not ctx.author.voice:
            return await ctx.send("❌ คุณต้องเข้าห้องเสียงก่อนสั่งบอทนะ!")
        
        destination = ctx.author.voice.channel
        if ctx.voice_client:
            if ctx.voice_client.channel != destination:
                await ctx.voice_client.move_to(destination)
        else:
            await destination.connect()
        await ctx.send(f"🔊 เข้าห้อง **{destination.name}** เรียบร้อย!")

    @commands.command(name='play', aliases=['p'])
    async def play(self, ctx, *, search: str):
        """เล่นเพลงหรือเพิ่มเข้าคิว (ค้นหาด้วยชื่อหรือลิงก์ YouTube)"""
        if not ctx.voice_client:
            await ctx.invoke(self.join)
            if not ctx.voice_client:
                return

        async with ctx.typing():
            try:
                source = await YTDLSource.from_url(search, loop=self.bot.loop, stream=True)
            except Exception as e:
                return await ctx.send(f"❌ เกิดข้อผิดพลาดในการโหลดเพลง: {e}")

        player = self.get_player(ctx.guild, ctx.channel, ctx.voice_client)
        player.voice_client = ctx.voice_client
        await player.queue.put(source)
        
        if player.current:
            await ctx.send(f"➕ เพิ่มเพลง **{source.title}** เข้าคิวเรียบร้อย!")

    @play.error
    async def play_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send("❌ กรุณาใส่ชื่อเพลงหรือลิงก์ YouTube ด้วยนะคราบบ! เช่น `!play ชื่อเพลง` หรือ `!play <ลิงก์ YouTube>`")


    @commands.command(name='pause')
    async def pause(self, ctx):
        """หยุดเพลงชั่วคราว"""
        vc = ctx.voice_client
        if not vc or not vc.is_playing():
            return await ctx.send("❌ ตอนนี้ไม่ได้เล่นเพลงอะไรอยู่นะ")
        
        vc.pause()
        await ctx.send("⏸️ หยุดเล่นชั่วคราว")

    @commands.command(name='resume')
    async def resume(self, ctx):
        """เล่นเพลงต่อจากที่หยุดไว้"""
        vc = ctx.voice_client
        if not vc or not vc.is_paused():
            return await ctx.send("❌ เพลงไม่ได้หยุดชั่วคราวอยู่จ้า")
        
        vc.resume()
        await ctx.send("▶️ เล่นต่อ")

    @commands.command(name='skip')
    async def skip(self, ctx):
        """ข้ามเพลงที่กำลังเล่น"""
        vc = ctx.voice_client
        if not vc or not vc.is_playing():
            return await ctx.send("❌ ไม่มีเพลงกำลังเล่นให้ข้ามจ้า")
        
        vc.stop()
        await ctx.send("⏭️ ข้ามเพลงปัจจุบัน")

    @commands.command(name='stop', aliases=['leave', 'disconnect'])
    async def stop(self, ctx):
        """หยุดเล่นเพลงทั้งหมด ล้างคิว และออกจากห้องเสียง"""
        vc = ctx.voice_client
        if not vc or not vc.is_connected():
            return await ctx.send("❌ บอทไม่ได้อยู่ในห้องเสียงจ้า")

        if ctx.guild.id in self.players:
            self.players[ctx.guild.id].destroy()
            
        await vc.disconnect()
        await ctx.send("👋 ออกจากห้องเสียงเรียบร้อย!")

    # === SLASH COMMANDS ===

    @app_commands.command(name="join", description="ให้บอทเข้าห้องเสียง")
    async def slash_join(self, interaction: discord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message("❌ คุณต้องเข้าห้องเสียงก่อนสั่งบอทนะ!", ephemeral=True)
        
        destination = interaction.user.voice.channel
        voice_client = interaction.guild.voice_client
        if voice_client:
            if voice_client.channel != destination:
                await voice_client.move_to(destination)
        else:
            voice_client = await destination.connect()
            
        await interaction.response.send_message(f"🔊 เข้าห้อง **{destination.name}** เรียบร้อย!")

    @app_commands.command(name="play", description="เล่นเพลงหรือเพิ่มเข้าคิว (ค้นหาด้วยชื่อหรือลิงก์ YouTube)")
    @app_commands.describe(search="ชื่อเพลงหรือลิงก์ YouTube ที่ต้องการเล่น")
    async def slash_play(self, interaction: discord.Interaction, search: str):
        await interaction.response.defer()
        
        voice_client = interaction.guild.voice_client
        if not voice_client:
            if not interaction.user.voice:
                return await interaction.followup.send("❌ คุณต้องเข้าห้องเสียงก่อนสั่งบอทนะ!")
            destination = interaction.user.voice.channel
            voice_client = await destination.connect()
            
        try:
            source = await YTDLSource.from_url(search, loop=self.bot.loop, stream=True)
        except Exception as e:
            return await interaction.followup.send(f"❌ เกิดข้อผิดพลาดในการโหลดเพลง: {e}")

        player = self.get_player(interaction.guild, interaction.channel, voice_client)
        player.voice_client = voice_client
        await player.queue.put(source)
        
        if player.current:
            await interaction.followup.send(f"➕ เพิ่มเพลง **{source.title}** เข้าคิวเรียบร้อย!")
        else:
            await interaction.followup.send(f"🔍 ค้นพบและกำลังจะเล่น: **{source.title}**")

    @app_commands.command(name="pause", description="หยุดเพลงชั่วคราว")
    async def slash_pause(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_playing():
            return await interaction.response.send_message("❌ ตอนนี้ไม่ได้เล่นเพลงอะไรอยู่นะ", ephemeral=True)
        
        vc.pause()
        await interaction.response.send_message("⏸️ หยุดเล่นชั่วคราว")

    @app_commands.command(name="resume", description="เล่นเพลงต่อจากที่หยุดไว้")
    async def slash_resume(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_paused():
            return await interaction.response.send_message("❌ เพลงไม่ได้หยุดชั่วคราวอยู่จ้า", ephemeral=True)
        
        vc.resume()
        await interaction.response.send_message("▶️ เล่นต่อ")

    @app_commands.command(name="skip", description="ข้ามเพลงที่กำลังเล่น")
    async def slash_skip(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_playing():
            return await interaction.response.send_message("❌ ไม่มีเพลงกำลังเล่นให้ข้ามจ้า", ephemeral=True)
        
        vc.stop()
        await interaction.response.send_message("⏭️ ข้ามเพลงปัจจุบัน")

    @app_commands.command(name="stop", description="หยุดเล่นเพลงทั้งหมด ล้างคิว และออกจากห้องเสียง")
    async def slash_stop(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_connected():
            return await interaction.response.send_message("❌ บอทไม่ได้อยู่ในห้องเสียงจ้า", ephemeral=True)

        if interaction.guild.id in self.players:
            self.players[interaction.guild.id].destroy()
            
        await vc.disconnect()
        await interaction.response.send_message("👋 ออกจากห้องเสียงเรียบร้อย!")

# Prefix / General bot events
@bot.event
async def on_ready():
    print(f'Logged in as {bot.user.name} (ID: {bot.user.id})')
    print('------')
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash command(s)")
    except Exception as e:
        print(f"Failed to sync slash commands: {e}")

@bot.event
async def setup_hook():
    await bot.add_cog(Music(bot))

# Prefix command: !ping
@bot.command(name="ping")
async def ping(ctx):
    latency = round(bot.latency * 1000)
    await ctx.send(f'Pong! 🏓 ({latency}ms)')

# Slash command: /ping
@bot.tree.command(name="ping", description="Check the bot's latency")
async def slash_ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    await interaction.response.send_message(f'Pong! 🏓 ({latency}ms)')

if __name__ == "__main__":
    keep_alive()
    token = os.environ.get("DISCORD_TOKEN")
    if token:
        bot.run(token)
    else:
        print("Error: DISCORD_TOKEN environment variable is missing.")
