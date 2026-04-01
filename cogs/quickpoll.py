"""
cogs/quickpoll.py  ·  Votações rápidas sim/não

Comandos:
  h!voto <pergunta> [duração]     — cria votação rápida sim/não
  h!votarapido <pergunta> [dur]   — alias
  h!vr <pergunta> [dur]           — alias curto

Exemplos:
  h!voto "Fazer live essa semana?" 1h
  h!voto "Gostaram da jam?" 30m
  h!voto "Topam uma nova regra?" 2d
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import discord
from discord.ext import commands, tasks

from utils.embeds import (
    Icon, Color,
    quickpoll_embed, quickpoll_resultado_embed,
    sucesso_embed, erro_embed, info_embed,
    _now, _tempo_restante,
)
from utils.storage import get_store


def _sid() -> str:
    return "Q-" + uuid.uuid4().hex[:5].upper()


def _parse_dur(s: str):
    s = s.strip().lower()
    try:
        if s.endswith("d"):  return timedelta(days=float(s[:-1]))
        if s.endswith("h"):  return timedelta(hours=float(s[:-1]))
        if s.endswith("m"):  return timedelta(minutes=float(s[:-1]))
        return timedelta(minutes=float(s))
    except Exception:
        return None


class QuickPoll(commands.Cog, name="Votação Rápida"):
    """Votações sim/não rápidas via reação."""

    def __init__(self, bot: commands.AutoShardedBot):
        self.bot    = bot
        self._store = get_store("quickpolls")
        self._check.start()

    def cog_unload(self):
        self._check.cancel()

    def _guild_qp(self, guild_id) -> dict:
        return self._store.get(str(guild_id), {})

    def _save_qp(self, guild_id, qid, data):
        gdata = self._guild_qp(guild_id)
        gdata[qid] = data
        self._store.set(str(guild_id), gdata)

    @commands.command(name="voto", aliases=["qpoll", "votarapido", "vr"])
    @commands.guild_only()
    async def voto(self, ctx: commands.Context, pergunta: str, duracao: str = "10m"):
        """
        Votação rápida sim/não.
        h!voto "Pergunta?" [duração]
        """
        dur = _parse_dur(duracao)
        if not dur:
            await ctx.send(embed=erro_embed("Duração inválida. Exemplos: `10m` `1h` `2d`", self.bot.user))
            return
        if dur.total_seconds() < 60:
            await ctx.send(embed=erro_embed("Duração mínima: 1 minuto.", self.bot.user))
            return
        if dur.total_seconds() > 60 * 60 * 24 * 7:
            await ctx.send(embed=erro_embed("Duração máxima: 7 dias.", self.bot.user))
            return

        now = _now()
        fim = now + dur
        qid = _sid()

        em = quickpoll_embed(
            pergunta=pergunta,
            criador=ctx.author.display_name,
            data_fim=fim.isoformat(),
            bot_user=self.bot.user,
        )
        em.set_author(name=f"ID: {qid}  ·  por {ctx.author.display_name}",
                      icon_url=ctx.author.display_avatar.url)

        msg = await ctx.send(embed=em)
        await msg.add_reaction("👍")
        await msg.add_reaction("👎")

        qp_data = {
            "pergunta":  pergunta,
            "criador":   ctx.author.display_name,
            "criador_id":str(ctx.author.id),
            "data_fim":  fim.isoformat(),
            "msg_id":    str(msg.id),
            "canal_id":  str(ctx.channel.id),
            "encerrada": False,
        }
        self._save_qp(ctx.guild.id, qid, qp_data)
        await self._store.save()

    # ── Encerramento automático ───────────────────────────────────
    @tasks.loop(seconds=30)
    async def _check(self):
        now   = _now()
        all_d = self._store.all()
        for gid_str, gdata in all_d.items():
            for qid, qp in list(gdata.items()):
                if qp.get("encerrada"):
                    continue
                try:
                    fim = datetime.fromisoformat(qp["data_fim"])
                    if now >= fim:
                        guild = self.bot.get_guild(int(gid_str))
                        if guild:
                            await self._encerrar_qp(guild, qid, qp)
                except Exception:
                    pass

    async def _encerrar_qp(self, guild, qid, qp):
        qp["encerrada"] = True
        self._save_qp(guild.id, qid, qp)
        await self._store.save()

        try:
            canal = guild.get_channel(int(qp["canal_id"]))
            if not canal:
                return
            msg = await canal.fetch_message(int(qp["msg_id"]))

            sim = nao = 0
            for reaction in msg.reactions:
                if str(reaction.emoji) == "👍":
                    sim = max(0, reaction.count - 1)  # -1 pelo bot
                elif str(reaction.emoji) == "👎":
                    nao = max(0, reaction.count - 1)

            em = quickpoll_resultado_embed(
                pergunta=qp["pergunta"],
                sim=sim, nao=nao,
                criador=qp["criador"],
                bot_user=self.bot.user,
            )
            em.set_author(name=f"ID: {qid}  ·  Resultado final")
            await canal.send(
                content=f"{Icon.CONFETE}  **Votação encerrada!**",
                embed=em,
            )
            # Editar mensagem original pra marcar como encerrada
            em_orig = discord.Embed(
                title=f"{Icon.ENCERRADO}  ~~{qp['pergunta']}~~",
                description=f"```ansi\n\u001b[1;31mVotação encerrada\u001b[0m\n```",
                color=Color.POLL_ENCERRADA,
            )
            await msg.edit(embed=em_orig)
        except Exception:
            pass

    @_check.before_loop
    async def _before(self):
        await self.bot.wait_until_ready()


async def setup(bot: commands.AutoShardedBot):
    await bot.add_cog(QuickPoll(bot))
