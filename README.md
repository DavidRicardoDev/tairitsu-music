# 🎧 Tairitsu Music Bot

![Tairitsu Music Bot](https://img.shields.io/badge/Discord-Bot-7289DA?style=for-the-badge&logo=discord&logoColor=white) 
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![yt-dlp](https://img.shields.io/badge/yt--dlp-FF0000?style=for-the-badge&logo=youtube&logoColor=white)

Un bot de música potente y personalizado para Discord, construido con `discord.py`, `yt-dlp` y `FFmpeg`. Inspirado en Tairitsu (Arcaea).

---

## ✨ Características

- **Reproducción desde YouTube:** Soporta enlaces de videos y playlists completas.
- **Queue System:** Sistema de cola interactivo para ver qué canciones se reproducen a continuación.
- **Saltos y Desconexión:** Controles fáciles (`/skip`, `/leave`).
- **Slash Commands Integrados:** Experiencia moderna interactuando directamente a través de comandos nativos de Discord `/`.
- **Soporte Actualizado (2025):** Configurado con parámetros especiales de `yt-dlp` para evadir las últimas restricciones de YouTube sobre bots de música *(geo-bypass, po-token compatibles, etc.)*.

---

## 🚀 Instalación y Uso Local

Para correr este bot en tu propia máquina (Windows):

### Requisitos Previos
1. Tener **Python 3.10+** instalado.
2. Contar con `ffmpeg.exe` en la raíz del proyecto (donde está `maniac.py`).

### 1. Instalar dependencias
```bash
pip install discord.py yt-dlp python-dotenv PyNaCl
```

### 2. Configurar Token
Asegúrate de crear un archivo `.env` en la raíz del proyecto con el token de tu bot de Discord:
```env
discord_token=EL_TOKEN_DE_TU_BOT_AQUI
```

### 3. Ejecutar el Bot
Ejecutar el archivo principal para iniciar el ciclo del programa:
```bash
python main.py
```

---

## 💻 Comandos Disponibles

| Comando | Descripción |
| :--- | :--- |
| `/play <URL>` | Añade una canción o playlist de YouTube a la cola de reproducción. |
| `/queue` | Muestra la lista de canciones en espera. |
| `/skip` | Salta a la siguiente pista de la cola. |
| `/leave` | Detiene la música, limpia la cola y desconecta al bot del canal de voz. |
| `/help` | Muestra un panel de ayuda detallado. |

---

## 🔗 Alternativas a Spotify (Gratis)
Actualmente, integrar música directamente desde Spotify requiere cuentas premium y complicadas APIs de terceros. **La mejor alternativa gratuita** (que es además el estándar de la industria para bots) es tomar el nombre y autor de la canción de la URL de Spotify y **buscarla automáticamente en YouTube usando yt-dlp**.

*(¡Próximas iteraciones del código podrían incluir la extracción automática de datos de Spotify API usando su plan gratuito para desarrolladores!)*

---

*Desarrollado con ❤️ por **DavidRicardoDev** (ShyLuns).*
