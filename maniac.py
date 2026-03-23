import discord
import os
import asyncio
import yt_dlp
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
from dotenv import load_dotenv
import urllib.request
import urllib.parse
import re
from datetime import timedelta

load_dotenv()
TOKEN = os.getenv('discord_token')

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=">", intents=intents)

voice_clients = {}
song_queues = {}

# ======================================================================
# CONFIGURACIÓN VISUAL
# ======================================================================
COLOR_MAIN = discord.Color.from_str("#4A90E2")
COLOR_ERROR = discord.Color.from_str("#E74C3C")
COLOR_SUCCESS = discord.Color.from_str("#2ECC71")

# ======================================================================
# YT-DLP CONFIG 2025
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
            "player_client": ["ios_music", "android_music", "default"]
        }
    }
}

ytdl = yt_dlp.YoutubeDL(yt_dlp_options)

ffmpeg_base_options = {
    "options": "-vn"
}

# ======================================================================
# UTILIDADES
# ======================================================================
def limpiar_url_youtube(url):
    try:
        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query)
        vid = query.get("v", [None])[0]
        if vid:
            return f"https://www.youtube.com/watch?v={vid}"
    except Exception:
        pass
    return url

def parse_spotify_url(url):
    """Extrae metadatos de Spotify escaneando la página web pública."""
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        html = urllib.request.urlopen(req).read().decode('utf-8')
        title_match = re.search(r'<meta property="og:title" content="(.*?)"', html)
        if title_match:
            title = title_match.group(1).replace('&#39;', "'").replace('&amp;', '&')
            title = re.sub(r' - song and lyrics by .*? \| Spotify', '', title)
            title = re.sub(r' - song by .*? \| Spotify', '', title)
            title = title.replace(' | Spotify', '')
            
            if "/track/" in url:
                desc_match = re.search(r'<meta property="og:description" content="(.*?)"', html)
                if desc_match:
                    desc = desc_match.group(1).replace('&#39;', "'").replace('&amp;', '&')
                    artist = desc.split(' · ')[0]
                    return f"{title} {artist}"
                return title
            elif "/playlist/" in url or "/album/" in url:
                return f"{title} playlist"
    except Exception as e:
        print("Error escaneando Spotify:", e)
    return None

def format_duration(seconds):
    if not seconds:
        return "Desconocida"
    return str(timedelta(seconds=int(seconds)))

# ======================================================================
# REPRODUCIR LA SIGUIENTE CANCION
# ======================================================================
async def play_next_song(guild_id):
    if guild_id in song_queues and song_queues[guild_id]:
        next_song = song_queues[guild_id].pop(0)
        voice_client = voice_clients[guild_id]

        def download_song():
            dl_opts = yt_dlp_options.copy()
            dl_opts["outtmpl"] = f"temp_{guild_id}.%(ext)s"
            # Limpiar descargas anteriores del servidor
            for f in os.listdir("."):
                if f.startswith(f"temp_{guild_id}."):
                    try:
                        os.remove(f)
                    except Exception:
                        pass
            with yt_dlp.YoutubeDL(dl_opts) as ydl:
                info = ydl.extract_info(next_song["webpage_url"], download=True)
                return ydl.prepare_filename(info)

        # Descargamos la canción a un archivo temporal (evita todos los errores 403 de streaming)
        filename = await asyncio.to_thread(download_song)
        song_ffmpeg_options = ffmpeg_base_options.copy()

        # Open a file to capture ffmpeg logs
        stderr_file = open('ffmpeg_error.log', 'w')
        player = discord.FFmpegPCMAudio(filename, executable="./ffmpeg.exe", stderr=stderr_file, **song_ffmpeg_options)

        def after_playing(err):
            stderr_file.close()
            try:
                os.remove(filename)  # Borramos la canción terminada
            except Exception as e:
                print(f"No se pudo borrar {filename}: {e}")
                
            fut = asyncio.run_coroutine_threadsafe(play_next_song(guild_id), bot.loop)
            try:
                fut.result()
            except Exception as e:
                print("Error al seguir con la siguiente canción:", e)

        voice_client.play(player, after=after_playing)

        channel = bot.get_channel(next_song["channel_id"])
        if channel:
            embed = discord.Embed(
                title="🎶 Reproduciendo Ahora",
                description=f"[{next_song['title']}]({next_song['webpage_url']})",
                color=COLOR_SUCCESS
            )
            embed.add_field(name="Duración", value=next_song['duration'], inline=True)
            embed.add_field(name="Pedido por", value=next_song['requester'], inline=True)
            if next_song['thumbnail']:
                embed.set_thumbnail(url=next_song['thumbnail'])
            
            await channel.send(embed=embed)
    else:
        # El queue está vacío pero el bot sigue conectado. No hacemos nada (se desconectará con /leave)
        pass

# ======================================================================
# EVENTOS
# ======================================================================
@bot.event
async def on_ready():
    await bot.tree.sync()
    await bot.change_presence(activity=discord.Game(name="Hikari, where are you?"))
    print(f"{bot.user} listo 🎶")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    bot_id = bot.user.id
    if message.content.strip() == f"<@{bot_id}>" or message.content.strip() == f"<@!{bot_id}>":
        embed = discord.Embed(
            title="¡Hola! 🩵",
            description="Soy **Tairitsu**, la reina del abismo y esposa de Hikari.\nSi quieres escuchar música conmigo, usa el comando `/help`.",
            color=COLOR_MAIN
        )
        embed.set_footer(text="Desarrollado para sumergirnos en la melodía.")
        await message.channel.send(embed=embed)
        return

    await bot.process_commands(message)

# ======================================================================
# COMANDOS (SLASH COMMANDS)
# ======================================================================
@bot.tree.command(name="play", description="Reproduce una canción o playlist desde YouTube.")
@app_commands.describe(url="Enlace de YouTube de la canción o lista de reproducción")
async def play(interaction: discord.Interaction, url: str):
    await interaction.response.defer()
    guild_id = interaction.guild.id
    user = interaction.user

    if not user.voice:
        embed = discord.Embed(title="⚠️ Error", description="Debes estar en un canal de voz para reproducir música.", color=COLOR_ERROR)
        return await interaction.followup.send(embed=embed, ephemeral=True)

    if guild_id not in song_queues:
        song_queues[guild_id] = []

    try:
        if guild_id not in voice_clients or not voice_clients[guild_id].is_connected():
            voice_clients[guild_id] = await user.voice.channel.connect()

        # 1. Detección de Plataforma y Limpieza
        is_search = False
        is_spotify = "open.spotify.com" in url

        if is_spotify:
            spotify_query = await asyncio.to_thread(parse_spotify_url, url)
            if not spotify_query:
                embed = discord.Embed(title="❌ Error", description="No pude leer la pista de Spotify. Asegúrate de que sea pública.", color=COLOR_ERROR)
                return await interaction.followup.send(embed=embed)
            url = f"ytsearch:{spotify_query}"
            is_search = True

        elif not url.startswith("http"):
            # Si el usuario escribió texto plano ("Never gonna give you up")
            url = f"ytsearch:{url}"
            is_search = True
            
        else:
            url = limpiar_url_youtube(url)

        # 2. Extracción de Información
        data = await asyncio.to_thread(ytdl.extract_info, url, download=False)

        if not data:
            embed = discord.Embed(title="❌ Error", description="No se pudo extraer información del enlace proporcionado.", color=COLOR_ERROR)
            return await interaction.followup.send(embed=embed)

        # 3. Procesamiento
        # Si es una búsqueda de YT-DLP, nos devolverá una 'playlist' con 1 archivo. Lo extraemos para tratarlo como canción única.
        if "entries" in data and is_search and data["entries"]:
            data = data["entries"][0]

        # Playlist support (Si NO era una búsqueda, sino un link genuino de playlist de YT)
        if "entries" in data:
            count = 0
            for entry in data["entries"]:
                if not entry:
                    continue

                song_queues[guild_id].append({
                    "webpage_url": entry.get("webpage_url", entry.get("url")),
                    "title": entry.get("title", "Sin título"),
                    "thumbnail": entry.get("thumbnail"),
                    "duration": format_duration(entry.get("duration")),
                    "channel_id": interaction.channel.id,
                    "requester": user.display_name
                })
                count += 1

            embed = discord.Embed(title="📜 Playlist Añadida", description=f"Se añadieron **{count}** canciones al queue de manera exitosa.", color=COLOR_MAIN)
            embed.set_thumbnail(url=data.get("thumbnail") if "thumbnail" in data else discord.Embed.Empty)
            await interaction.followup.send(embed=embed)

            if not voice_clients[guild_id].is_playing():
                await play_next_song(guild_id)
            return

        # Single song support
        song_info = {
            "webpage_url": data.get("webpage_url", data.get("url")),
            "title": data.get("title", "Sin título"),
            "thumbnail": data.get("thumbnail"),
            "duration": format_duration(data.get("duration")),
            "channel_id": interaction.channel.id,
            "requester": user.display_name
        }
        
        song_queues[guild_id].append(song_info)

        if is_spotify:
            embed = discord.Embed(title="🎵 Spotify (Extraído a YouTube)", description=f"[{song_info['title']}]({song_info['webpage_url']})", color=discord.Color.from_str("#1DB954"))
        elif is_search:
            embed = discord.Embed(title="🔍 Resultado de Búsqueda", description=f"[{song_info['title']}]({song_info['webpage_url']})", color=COLOR_MAIN)
        else:
            embed = discord.Embed(title="🎵 Añadido al Queue", description=f"[{song_info['title']}]({song_info['webpage_url']})", color=COLOR_MAIN)
            
        embed.add_field(name="Duración", value=song_info['duration'], inline=True)
        embed.add_field(name="Posición en Cola", value=f"#{len(song_queues[guild_id])}", inline=True)
        if song_info['thumbnail']:
            embed.set_thumbnail(url=song_info['thumbnail'])
            
        await interaction.followup.send(embed=embed)

        if not voice_clients[guild_id].is_playing():
            await play_next_song(guild_id)

    except Exception as e:
        print("ERROR PLAY:", e)
        embed = discord.Embed(title="❌ Error Inesperado", description=f"Ocurrió un error al procesar la solicitud:\n```{str(e)[:500]}```", color=COLOR_ERROR)
        return await interaction.followup.send(embed=embed)


@bot.tree.command(name="queue", description="Muestra la lista de reproducción actual.")
async def queue(interaction: discord.Interaction):
    await interaction.response.defer()
    guild_id = interaction.guild.id

    if guild_id in song_queues and song_queues[guild_id]:
        embed = discord.Embed(title="📜 Queue de Reproducción", color=COLOR_MAIN)
        
        # Limit to 10 songs to avoid giant embeds
        songs_to_show = song_queues[guild_id][:10]
        
        description = ""
        for i, song in enumerate(songs_to_show, start=1):
            description += f"**{i}.** [{song['title']}]({song['webpage_url']}) `[{song['duration']}]`\n"

        if len(song_queues[guild_id]) > 10:
            description += f"\n*... y {len(song_queues[guild_id]) - 10} canciones más.*"

        embed.description = description
        return await interaction.followup.send(embed=embed)

    embed = discord.Embed(title="📜 Queue de Reproducción", description="El queue está vacío actualmente.", color=COLOR_MAIN)
    await interaction.followup.send(embed=embed)


@bot.tree.command(name="skip", description="Salta la canción que se está reproduciendo actualmente.")
async def skip(interaction: discord.Interaction):
    await interaction.response.defer()
    guild_id = interaction.guild.id

    if guild_id in voice_clients and voice_clients[guild_id].is_playing():
        voice_clients[guild_id].stop()
        embed = discord.Embed(title="⏩ Canción Saltada", description="Pasando a la siguiente canción en la cola...", color=COLOR_SUCCESS)
        return await interaction.followup.send(embed=embed)

    embed = discord.Embed(title="⚠️ Error", description="No hay nada reproduciéndose en este momento.", color=COLOR_ERROR)
    await interaction.followup.send(embed=embed)


@bot.tree.command(name="leave", description="Desconecta al bot del canal de voz y limpia la cola.")
async def leave(interaction: discord.Interaction):
    await interaction.response.defer()
    guild_id = interaction.guild.id

    vc = voice_clients.get(guild_id)

    if vc and vc.is_connected():
        try:
            if vc.is_playing():
                vc.stop()
            vc.cleanup()
            await vc.disconnect(force=True)
        except Exception as e:
            print("Error al desconectar:", e)

        voice_clients.pop(guild_id, None)
        song_queues.pop(guild_id, None)

        embed = discord.Embed(title="👋 Desconectado", description="Me he desconectado y la cola ha sido limpiada. ¡Hasta luego!", color=COLOR_MAIN)
        return await interaction.followup.send(embed=embed)

    embed = discord.Embed(title="⚠️ Error", description="No estoy conectado a ningún canal en este servidor.", color=COLOR_ERROR)
    return await interaction.followup.send(embed=embed)


@bot.tree.command(name="help", description="Lista de comandos disponibles.")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🎧 Tairitsu Music | Ayuda",
        description="Aquí tienes la lista de comandos disponibles para controlar la música:",
        color=COLOR_MAIN
    )

    embed.add_field(name="🎵 `/play <URL>`", value="Reproduce música desde un enlace de YouTube (soporta playlists completas).", inline=False)
    embed.add_field(name="📜 `/queue`", value="Muestra todas las canciones agregadas a la cola de reproducción.", inline=False)
    embed.add_field(name="⏭️ `/skip`", value="Salta a la siguiente canción de la cola.", inline=False)
    embed.add_field(name="🚪 `/leave`", value="Desconecta al bot del canal de voz y borra el progreso.", inline=False)

    embed.set_footer(text="Aviso por ShyLuns: El bot solo funciona mientras el servidor host siga vivo. ¡Soporta listas de reproducción!")

    await interaction.response.send_message(embed=embed)

if __name__ == "__main__":
    bot.run(TOKEN)
