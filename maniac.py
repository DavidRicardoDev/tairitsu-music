import discord
import os
import asyncio
import yt_dlp
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
import urllib.parse

load_dotenv()
TOKEN = os.getenv('discord_token')

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=">", intents=intents)

voice_clients = {}
song_queues = {}

# ======================================================================
# YT-DLP CONFIG 2025 (REQUIERE ESTO PARA QUE FUNCIONE YOUTUBE HOY DÍA)
# ======================================================================

yt_dlp_options = {
    "format": "bestaudio/best",
    "quiet": True,
    "extract_flat": False,
    "nocheckcertificate": True,
    "ignoreerrors": False,
    "retries": 5,
    "geo_bypass": True,
    "forceipv4": True,
    "default_search": "auto",
    "extractor_args": {
        "youtube": {
            "player_client": "default"   # <--- lo más importante
        }
    }
}

ytdl = yt_dlp.YoutubeDL(yt_dlp_options)

ffmpeg_options = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options": "-vn"
}


# ======================================================================
# EXTRAE SOLO FORMATOS DE AUDIO 100% COMPATIBLES
# ======================================================================
def get_audio_format(info):
    """Devuelve una URL de AUDIO válida."""
    formats = info.get("formats", [])
    for f in formats:
        if f.get("acodec") != "none" and f.get("url"):
            return f["url"]
    return None


# ======================================================================
# LIMPIAR URL (opcional)
# ======================================================================
def limpiar_url_youtube(url):
    parsed = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parsed.query)
    vid = query.get("v", [None])[0]
    if vid:
        return f"https://www.youtube.com/watch?v={vid}"
    return url


# ======================================================================
# REPRODUCIR LA SIGUIENTE CANCION
# ======================================================================
async def play_next_song(guild_id):
    if guild_id in song_queues and song_queues[guild_id]:

        next_song = song_queues[guild_id].pop(0)
        voice_client = voice_clients[guild_id]

        player = discord.FFmpegPCMAudio(next_song["url"], **ffmpeg_options)

        def after_playing(err):
            fut = asyncio.run_coroutine_threadsafe(play_next_song(guild_id), bot.loop)
            try:
                fut.result()
            except Exception as e:
                print("Error al seguir con la siguiente canción:", e)

        voice_client.play(player, after=after_playing)

        channel = bot.get_channel(next_song["channel_id"])
        if channel:
            await channel.send(f"🎵 Reproduciendo: **{next_song['title']}**")


# ======================================================================
# READY
# ======================================================================
@bot.event
async def on_ready():
    await bot.tree.sync()
    await bot.change_presence(activity=discord.Game(name="Hikari, where are you?"))
    print(f"{bot.user} listo 🎶")

@bot.event
async def on_message(message):
    # Evitar que el bot responda a sí mismo
    if message.author.bot:
        return

    # ID del bot
    bot_id = bot.user.id

    # Verifica que el mensaje tenga SOLO la mención al bot
    if message.content.strip() == f"<@{bot_id}>" or message.content.strip() == f"<@!{bot_id}>":
        await message.channel.send("Soy Tairitsu, la reina del abismo y esposa de Hikari, si quieres escuchar musica conmigo pon /help 🩵")
        return

    # Permite que los comandos sigan funcionando
    await bot.process_commands(message)


# ======================================================================
# /play
# ======================================================================
@bot.tree.command(name="play", description="Reproduce una canción desde YouTube.")
async def play(interaction: discord.Interaction, url: str):
    await interaction.response.defer()
    guild_id = interaction.guild.id

    if not interaction.user.voice:
        return await interaction.followup.send("⚠️ Debes estar en un canal de voz.", ephemeral=True)

    if guild_id not in song_queues:
        song_queues[guild_id] = []

    try:
        # Conectar si no está conectado
        if guild_id not in voice_clients or not voice_clients[guild_id].is_connected():
            voice_clients[guild_id] = await interaction.user.voice.channel.connect()

        # Limpiar URL
        url = limpiar_url_youtube(url)

        # Obtener info
        data = await asyncio.to_thread(ytdl.extract_info, url, download=False)

        # Playlist
        if "entries" in data:
            count = 0
            for entry in data["entries"]:
                if not entry:
                    continue

                audio_url = get_audio_format(entry)
                if not audio_url:
                    continue

                song_queues[guild_id].append({
                    "url": audio_url,
                    "title": entry.get("title", "Sin título"),
                    "channel_id": interaction.channel.id,
                })
                count += 1

            return await interaction.followup.send(f"📜 Añadidas **{count}** canciones de la playlist.")

        # Canción individual
        audio_url = get_audio_format(data)
        if not audio_url:
            return await interaction.followup.send("❌ No se pudo obtener el audio (formato no compatible).")

        song_queues[guild_id].append({
            "url": audio_url,
            "title": data["title"],
            "channel_id": interaction.channel.id,
        })

        await interaction.followup.send(f"🎶 Añadido al queue: **{data['title']}**")

        # Si no está reproduciendo nada
        if not voice_clients[guild_id].is_playing():
            await play_next_song(guild_id)

    except Exception as e:
        print("ERROR PLAY:", e)
        return await interaction.followup.send(f"❌ Error: {e}")


# ======================================================================
# /queue
# ======================================================================
@bot.tree.command(name="queue", description="Muestra la lista de reproducción.")
async def queue(interaction: discord.Interaction):
    await interaction.response.defer()
    guild_id = interaction.guild.id

    if guild_id in song_queues and song_queues[guild_id]:
        embed = discord.Embed(title="🎶 Queue Actual", color=discord.Color.blue())
        for i, song in enumerate(song_queues[guild_id], start=1):
            embed.add_field(name=f"{i}.", value=song["title"], inline=False)
        return await interaction.followup.send(embed=embed)

    await interaction.followup.send("El queue está vacío.")


# ======================================================================
# /skip
# ======================================================================
@bot.tree.command(name="skip", description="Salta la canción actual.")
async def skip(interaction: discord.Interaction):
    await interaction.response.defer()
    guild_id = interaction.guild.id

    if guild_id in voice_clients and voice_clients[guild_id].is_playing():
        voice_clients[guild_id].stop()
        return await interaction.followup.send("⏩ Canción saltada.")

    await interaction.followup.send("⚠️ No hay nada reproduciéndose.")


# ======================================================================
# /leave
# ======================================================================
@bot.tree.command(name="leave", description="Desconecta al bot del canal de voz.")
async def leave(interaction: discord.Interaction):
    await interaction.response.defer()
    guild_id = interaction.guild.id

    vc = voice_clients.get(guild_id)

    if vc and vc.is_connected():
        try:
            if vc.is_playing():
                vc.stop()
            vc.cleanup()  # limpiar ffmpeg
            await vc.disconnect(force=True)
        except Exception as e:
            print("Error al desconectar:", e)

        # borrar los registros internos
        voice_clients.pop(guild_id, None)
        song_queues.pop(guild_id, None)

        return await interaction.followup.send("👋 El bot se ha desconectado correctamente.")

    return await interaction.followup.send("⚠️ No estoy conectado a ningún canal.")


# ======================================================================
# /help
# ======================================================================
@bot.tree.command(name="help", description="Lista de comandos.")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🎧 Comandos del Bot de Música",
        description="Estos son los comandos disponibles:",
        color=discord.Color.from_str("#09005C")
    )

    embed.add_field(
        name="🎵 /play <URL>",
        value="Reproduce música desde un enlace de YouTube.",
        inline=False
    )
    embed.add_field(
        name="📜 /queue",
        value="Muestra todas las canciones agregadas.",
        inline=False
    )
    embed.add_field(
        name="⏭️ /skip",
        value="Salta a la siguiente canción del queue.",
        inline=False
    )
    embed.add_field(
        name="🚪 /leave",
        value="Desconecta al bot del canal de voz.",
        inline=False
    )

    embed.set_footer(text="Mensaje de ShyLuns: Solo acepta links de YouTube. "
                          "No acepta links de playlist, debe ser su URL original. "
                          "El bot solo funciona cuando mi PC está encendida.")

    await interaction.response.send_message(embed=embed)



bot.run(TOKEN)
