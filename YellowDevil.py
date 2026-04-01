"""
╔══════════════════════════════════════════════════════════════════╗
║   YELLOW DEVIL  ·  Bot de Votação                                      ║
║   Comunidade Brasileira de Gamedevs Indie                        ║
║   Compatível com ShardCloud  ·  discord.py 2.4+                  ║
╚══════════════════════════════════════════════════════════════════╝

Intents necessários (ativar no Dev Portal):
  ✅  Message Content Intent   (para ler comandos h!)
  ❌  Server Members           (não necessário)
  ❌  Presence                 (não necessário)
"""

import asyncio
import logging
import os
import sys

import discord
from discord.ext import commands

# ── Logging ──────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s  %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("Yellow Devil")

# ── Intents mínimos ───────────────────────────────────────────────
intents = discord.Intents.none()
intents.guilds         = True
intents.guild_messages = True
intents.message_content = True   # necessário para prefixo h!
intents.reactions      = True    # necessário para votos por reação


COGS = [
    "cogs.poll",
    "cogs.quickpoll",
    "cogs.config",
    "cogs.help",
]


def create_bot() -> commands.AutoShardedBot:
    return commands.AutoShardedBot(
        command_prefix="h!",
        intents=intents,
        help_command=None,
        max_messages=512,              # mínimo para capturar reações
        chunk_guilds_at_startup=False,
        member_cache_flags=discord.MemberCacheFlags.none(),
    )


bot = create_bot()


@bot.event
async def on_ready():
    log.info(f"✅  Yellow Devil online como {bot.user} (shards: {bot.shard_count})")
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="🗳️ votações da comunidade",
        )
    )


async def main():
    async with bot:
        for cog in COGS:
            try:
                await bot.load_extension(cog)
                log.info(f"  ↳ cog carregada: {cog}")
            except Exception as e:
                log.error(f"  ✗ falha ao carregar {cog}: {e}")

        token = os.environ.get("DISCORD_TOKEN")
        if not token:
            log.critical("DISCORD_TOKEN não definida. Abortando.")
            sys.exit(1)

        await bot.start(token)


if __name__ == "__main__":
    asyncio.run(main())
