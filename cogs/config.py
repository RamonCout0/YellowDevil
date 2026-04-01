"""
cogs/config.py  ·  Configuração do Yellow Devil por servidor

Chaves disponíveis:
  canal_polls       — canal padrão para enquetes
  canal_resultados  — canal para postar resultados (opcional)
  cargo_ping_poll   — cargo mencionado em novas enquetes
"""

from __future__ import annotations
import discord
from discord.ext import commands
from utils.storage import get_store
from utils.embeds import sucesso_embed, erro_embed, info_embed, Icon, Color, _now, _footer

CONFIG_KEYS = {
    "canal_polls":      "ID do canal onde enquetes são postadas",
    "canal_resultados": "ID do canal onde resultados são postados (opcional)",
    "cargo_ping_poll":  "ID do cargo mencionado em novas enquetes",
}


class Config(commands.Cog, name="Configuração"):
    def __init__(self, bot):
        self.bot = bot
        self._cfg = get_store("config")

    def _gdata(self, gid) -> dict:
        return self._cfg.get(str(gid), {})

    def _save(self, gid, data):
        self._cfg.set(str(gid), data)

    def get(self, guild_id: int, chave: str):
        return self._gdata(guild_id).get(chave)

    @commands.group(name="config", invoke_without_command=True)
    @commands.guild_only()
    async def config_group(self, ctx):
        await ctx.send(embed=info_embed(
            "Configuração",
            "`h!config set <chave> <valor>` — definir\n"
            "`h!config show` — ver configurações\n"
            "`h!config reset` — resetar tudo",
            self.bot.user,
        ))

    @config_group.command(name="set")
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def cfg_set(self, ctx, chave: str, *, valor: str):
        if chave not in CONFIG_KEYS:
            keys = "\n".join(f"`{k}` — {v}" for k, v in CONFIG_KEYS.items())
            await ctx.send(embed=erro_embed(f"Chave inválida. Disponíveis:\n\n{keys}", self.bot.user))
            return
        data = self._gdata(ctx.guild.id)
        data[chave] = valor
        self._save(ctx.guild.id, data)
        await self._cfg.save()
        await ctx.send(embed=sucesso_embed(f"**{chave}** → `{valor}`", self.bot.user))

    @config_group.command(name="show")
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def cfg_show(self, ctx):
        data = self._gdata(ctx.guild.id)
        if not data:
            await ctx.send(embed=info_embed("Configuração vazia", "Use `h!config set`.", self.bot.user))
            return
        linhas = "\n".join(f"{Icon.ESTRELA}  **{k}**: `{v}`" for k, v in data.items())
        await ctx.send(embed=info_embed("Configuração atual", linhas, self.bot.user))

    @config_group.command(name="reset")
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def cfg_reset(self, ctx):
        self._cfg.delete(str(ctx.guild.id))
        await self._cfg.save()
        await ctx.send(embed=sucesso_embed("Configuração resetada.", self.bot.user))


async def setup(bot):
    await bot.add_cog(Config(bot))
