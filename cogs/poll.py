"""
cogs/poll.py  ·  Votações completas do Yellow Devil

Comandos:
  h!poll criar            — wizard interativo completo
  h!poll listar           — enquetes ativas no servidor
  h!poll info <id>        — ver enquete com placar atual
  h!poll encerrar <id>    — encerrar manualmente + resultado
  h!poll resultado <id>   — ver resultado sem encerrar
  h!poll deletar <id>     — apagar enquete
  h!poll meu              — suas enquetes

Features:
  • Duração configurável (minutos, horas ou dias)
  • Até 10 opções
  • Modo anônimo (esconde quem votou em quê)
  • Múltipla escolha
  • Mínimo de votos para exibir resultado
  • Encerramento automático com postagem do resultado
  • Atualização automática do placar em tempo real
  • Anti-fraude: 1 voto por usuário por opção (modo normal)
  • Reações como interface de votação
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import discord
from discord.ext import commands, tasks

from utils.embeds import (
    OPTION_EMOJIS, OPTION_LETTERS,
    erro_embed, info_embed, poll_embed, resultado_embed, sucesso_embed, aviso_embed,
    Icon, Color, _now, _tempo_restante, _fmt_dt,
)
from utils.storage import get_store


def _sid() -> str:
    return "P-" + uuid.uuid4().hex[:6].upper()


def _parse_duracao(s: str) -> Optional[timedelta]:
    """
    Aceita: 30m  2h  1d  90  (minutos se só número)
    """
    s = s.strip().lower()
    try:
        if s.endswith("d"):
            return timedelta(days=float(s[:-1]))
        if s.endswith("h"):
            return timedelta(hours=float(s[:-1]))
        if s.endswith("m"):
            return timedelta(minutes=float(s[:-1]))
        return timedelta(minutes=float(s))
    except Exception:
        return None


def _guild_polls(store: object, guild_id: int) -> dict:
    return store.get(str(guild_id), {})


def _save_poll(store, guild_id: int, pid: str, data: dict) -> None:
    gdata = _guild_polls(store, guild_id)
    gdata[pid] = data
    store.set(str(guild_id), gdata)


class Poll(commands.Cog, name="Votações"):
    """Enquetes completas com duração, múltipla escolha e resultado automático."""

    def __init__(self, bot: commands.AutoShardedBot):
        self.bot   = bot
        self._store = get_store("polls")
        self._encerrar_loop.start()
        self._atualizar_loop.start()

    def cog_unload(self):
        self._encerrar_loop.cancel()
        self._atualizar_loop.cancel()

    # ── Configuração ─────────────────────────────────────────────
    def _cfg(self, guild_id: int):
        cog = self.bot.cogs.get("Configuração")
        return (lambda k: cog.get(guild_id, k)) if cog else (lambda k: None)

    async def _canal_resultados(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        cfg = self._cfg(guild.id)
        cid = cfg("canal_resultados") or cfg("canal_polls")
        if cid:
            ch = guild.get_channel(int(cid))
            if ch:
                return ch
        return None

    # ── Wizard helper ─────────────────────────────────────────────
    async def _ask(
        self,
        ctx: commands.Context,
        titulo: str,
        pergunta: str,
        timeout: float = 90.0,
        optional: bool = False,
    ) -> Optional[str]:
        desc = f"{Icon.SPARKLE}  {pergunta}"
        if optional:
            desc += "\n*(envie `-` para pular)*"
        em = discord.Embed(
            title=f"{Icon.POLL}  {titulo}",
            description=desc,
            color=Color.POLL_ABERTA,
        )
        await ctx.send(embed=em)

        def check(m):
            return m.author == ctx.author and m.channel == ctx.channel

        try:
            msg = await self.bot.wait_for("message", check=check, timeout=timeout)
            txt = msg.content.strip()
            if optional and txt == "-":
                return None
            return txt
        except asyncio.TimeoutError:
            await ctx.send(embed=erro_embed("Tempo esgotado. Criação cancelada.", self.bot.user))
            return "TIMEOUT"

    async def _ask_bool(self, ctx, titulo, pergunta) -> Optional[bool]:
        resp = await self._ask(ctx, titulo, pergunta + "\n`sim` ou `não`")
        if resp in (None, "TIMEOUT"):
            return None
        return resp.lower() in ("sim", "s", "yes", "y", "1")

    # ════════════════════  COMANDOS  ════════════════════════════════

    @commands.group(name="poll", aliases=["enquete", "votacao", "votação"],
                    invoke_without_command=True)
    @commands.guild_only()
    async def poll(self, ctx: commands.Context):
        await ctx.send(embed=info_embed(
            "Comandos de Votação",
            (
                f"{Icon.FOGUETE}  `h!poll criar` — wizard de criação\n"
                f"{Icon.LISTA}  `h!poll listar` — enquetes ativas\n"
                f"{Icon.GRAFICO}  `h!poll info <id>` — placar atual\n"
                f"{Icon.RESULTADO}  `h!poll resultado <id>` — resultado\n"
                f"{Icon.ENCERRADO}  `h!poll encerrar <id>` — encerrar e postar resultado\n"
                f"{Icon.ESTRELA}  `h!poll meu` — suas enquetes\n"
                f"{Icon.ERRO}  `h!poll deletar <id>` — apagar"
            ),
            self.bot.user,
        ))

    # ── CRIAR ─────────────────────────────────────────────────────
    @poll.command(name="criar")
    @commands.guild_only()
    async def poll_criar(self, ctx: commands.Context):
        """Wizard interativo para criar uma enquete."""

        intro = discord.Embed(
            title=f"{Icon.POLL}  Criação de Enquete",
            description=(
                "```ansi\n"
                "\u001b[1;34m╔══════════════════════════════════════╗\u001b[0m\n"
                "\u001b[1;34m║      NOVA ENQUETE  ·  YELLOW DEVIL         ║\u001b[0m\n"
                "\u001b[1;34m╚══════════════════════════════════════╝\u001b[0m\n"
                "\u001b[0;37mResponda cada pergunta no chat.\u001b[0m\n"
                "\u001b[0;31mEnvie  cancelar  a qualquer momento.\u001b[0m\n"
                "```"
            ),
            color=Color.POLL_ABERTA,
        )
        await ctx.send(embed=intro)

        def can(v):
            return v in (None, "TIMEOUT") or str(v).lower() == "cancelar"

        # 1. Pergunta
        pergunta = await self._ask(ctx, "Passo 1/5  ·  Pergunta",
                                   "Qual é a **pergunta** da enquete?")
        if can(pergunta): return

        # 2. Opções
        opcoes_raw = await self._ask(
            ctx, "Passo 2/5  ·  Opções",
            "Quais as **opções**? Separe com `;`\n"
            "Exemplo: `Motor A; Motor B; Motor C`\n"
            "*(mínimo 2, máximo 10)*"
        )
        if can(opcoes_raw): return
        opcoes = [o.strip() for o in opcoes_raw.split(";") if o.strip()]
        if len(opcoes) < 2:
            await ctx.send(embed=erro_embed("Mínimo de 2 opções.", self.bot.user)); return
        if len(opcoes) > 10:
            await ctx.send(embed=erro_embed("Máximo de 10 opções.", self.bot.user)); return

        # 3. Duração
        dur_raw = await self._ask(
            ctx, "Passo 3/5  ·  Duração",
            "Por quanto tempo a enquete fica aberta?\n"
            "Exemplos: `30m` `2h` `1d` `90` *(= 90 minutos)*"
        )
        if can(dur_raw): return
        duracao = _parse_duracao(dur_raw)
        if not duracao:
            await ctx.send(embed=erro_embed("Formato inválido. Use `30m`, `2h`, `1d`.", self.bot.user)); return
        if duracao.total_seconds() < 60:
            await ctx.send(embed=erro_embed("Duração mínima: 1 minuto.", self.bot.user)); return
        if duracao.total_seconds() > 60 * 60 * 24 * 30:
            await ctx.send(embed=erro_embed("Duração máxima: 30 dias.", self.bot.user)); return

        # 4. Múltipla escolha?
        multipla = await self._ask_bool(ctx, "Passo 4/5  ·  Múltipla Escolha",
                                        "Permitir **múltipla escolha**?")
        if multipla is None: return

        # 5. Anônima?
        anonima = await self._ask_bool(ctx, "Passo 5/5  ·  Anonimato",
                                       "A enquete deve ser **anônima**?\n"
                                       "*(ninguém saberá em quem cada pessoa votou)*")
        if anonima is None: return

        # ── Montar e salvar ───────────────────────────────────────
        now     = _now()
        fim     = now + duracao
        pid     = _sid()

        poll_data = {
            "pergunta":      pergunta,
            "opcoes":        opcoes,
            "votos":         {OPTION_LETTERS[i]: 0 for i in range(len(opcoes))},
            "votantes":      {},   # user_id → [letras] ou {} se anônima
            "total_votantes":0,
            "multipla":      multipla,
            "anonima":       anonima,
            "criador":       ctx.author.display_name,
            "criador_id":    str(ctx.author.id),
            "data_inicio":   now.isoformat(),
            "data_fim":      fim.isoformat(),
            "encerrada":     False,
            "msg_id":        None,
            "canal_id":      None,
            "resultado_msg": None,
        }

        _save_poll(self._store, ctx.guild.id, pid, poll_data)
        await self._store.save()

        # ── Embed e reações ───────────────────────────────────────
        em = poll_embed(
            poll_id=pid,
            pergunta=pergunta,
            opcoes=opcoes,
            votos=poll_data["votos"],
            criador=ctx.author.display_name,
            data_inicio=now.isoformat(),
            data_fim=fim.isoformat(),
            anonima=anonima,
            multipla=multipla,
            encerrada=False,
            total_votantes=0,
            bot_user=self.bot.user,
        )
        em.set_author(name=f"ID: {pid}  ·  Criado por {ctx.author.display_name}",
                      icon_url=ctx.author.display_avatar.url)

        # Canal de destino
        cfg = self._cfg(ctx.guild.id)
        cid = cfg("canal_polls")
        canal = ctx.guild.get_channel(int(cid)) if cid else None
        destino = canal or ctx.channel

        ping_role = cfg("cargo_ping_poll")
        content   = f"<@&{ping_role}> {Icon.POLL}  **Nova enquete aberta!**" if ping_role else None

        msg = await destino.send(content=content, embed=em)

        # Adicionar reações de votação
        for i in range(len(opcoes)):
            await msg.add_reaction(OPTION_EMOJIS[i])

        # Salvar msg_id
        poll_data["msg_id"]  = str(msg.id)
        poll_data["canal_id"]= str(destino.id)
        _save_poll(self._store, ctx.guild.id, pid, poll_data)
        await self._store.save()

        if canal and canal != ctx.channel:
            await ctx.send(embed=sucesso_embed(
                f"Enquete **{pid}** criada em {canal.mention}!\n"
                f"Encerra em: `{_fmt_dt(fim.isoformat())}`",
                self.bot.user,
            ))

    # ── LISTAR ───────────────────────────────────────────────────
    @poll.command(name="listar")
    @commands.guild_only()
    async def poll_listar(self, ctx: commands.Context):
        gdata   = _guild_polls(self._store, ctx.guild.id)
        ativas  = {k: v for k, v in gdata.items() if not v.get("encerrada")}

        if not ativas:
            await ctx.send(embed=info_embed(
                "Nenhuma enquete ativa",
                "Crie uma nova com `h!poll criar`!",
                self.bot.user,
            ))
            return

        linhas = []
        for pid, p in list(ativas.items())[:10]:
            tr = _tempo_restante(p["data_fim"])
            tv = p.get("total_votantes", 0)
            linhas.append(
                f"`{pid}`  {Icon.POLL}  **{p['pergunta']}**\n"
                f"{Icon.RELOGIO}  {tr}  ·  {tv} votante(s)"
            )

        await ctx.send(embed=info_embed(
            f"{Icon.LISTA}  Enquetes Ativas ({len(ativas)})",
            "\n\n".join(linhas),
            self.bot.user,
        ))

    # ── INFO / PLACAR ─────────────────────────────────────────────
    @poll.command(name="info", aliases=["placar", "ver"])
    @commands.guild_only()
    async def poll_info(self, ctx: commands.Context, pid: str):
        gdata = _guild_polls(self._store, ctx.guild.id)
        pid   = pid.upper()
        if not pid.startswith("P-"): pid = "P-" + pid
        p = gdata.get(pid)
        if not p:
            await ctx.send(embed=erro_embed(f"Enquete `{pid}` não encontrada.", self.bot.user))
            return

        em = poll_embed(
            poll_id=pid, pergunta=p["pergunta"], opcoes=p["opcoes"],
            votos=p["votos"], criador=p["criador"],
            data_inicio=p["data_inicio"], data_fim=p["data_fim"],
            anonima=p["anonima"], multipla=p["multipla"],
            encerrada=p["encerrada"],
            total_votantes=p.get("total_votantes", 0),
            bot_user=self.bot.user,
        )
        await ctx.send(embed=em)

    # ── RESULTADO ─────────────────────────────────────────────────
    @poll.command(name="resultado", aliases=["res"])
    @commands.guild_only()
    async def poll_resultado(self, ctx: commands.Context, pid: str):
        gdata = _guild_polls(self._store, ctx.guild.id)
        pid   = pid.upper()
        if not pid.startswith("P-"): pid = "P-" + pid
        p = gdata.get(pid)
        if not p:
            await ctx.send(embed=erro_embed(f"Enquete `{pid}` não encontrada.", self.bot.user))
            return

        em = resultado_embed(
            poll_id=pid, pergunta=p["pergunta"], opcoes=p["opcoes"],
            votos=p["votos"], total_votantes=p.get("total_votantes", 0),
            criador=p["criador"],
            data_inicio=p["data_inicio"], data_fim=p["data_fim"],
            anonima=p["anonima"], bot_user=self.bot.user,
        )
        await ctx.send(embed=em)

    # ── ENCERRAR ──────────────────────────────────────────────────
    @poll.command(name="encerrar", aliases=["fechar", "close"])
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def poll_encerrar(self, ctx: commands.Context, pid: str):
        gdata = _guild_polls(self._store, ctx.guild.id)
        pid   = pid.upper()
        if not pid.startswith("P-"): pid = "P-" + pid
        p = gdata.get(pid)
        if not p:
            await ctx.send(embed=erro_embed(f"Enquete `{pid}` não encontrada.", self.bot.user))
            return
        if p.get("encerrada"):
            await ctx.send(embed=aviso_embed("Esta enquete já está encerrada.", self.bot.user))
            return

        await self._encerrar_poll(ctx.guild, pid, p, manual=True)
        await ctx.send(embed=sucesso_embed(f"Enquete `{pid}` encerrada! Resultado postado.", self.bot.user))

    # ── MEU ───────────────────────────────────────────────────────
    @poll.command(name="meu", aliases=["minhas"])
    @commands.guild_only()
    async def poll_meu(self, ctx: commands.Context):
        gdata = _guild_polls(self._store, ctx.guild.id)
        minhas = {k: v for k, v in gdata.items()
                  if v.get("criador_id") == str(ctx.author.id)}

        if not minhas:
            await ctx.send(embed=info_embed("Nenhuma enquete", "Você ainda não criou enquetes.", self.bot.user))
            return

        linhas = []
        for pid, p in list(minhas.items())[:10]:
            status = f"{Icon.ENCERRADO} Encerrada" if p.get("encerrada") else f"{Icon.RELOGIO} {_tempo_restante(p['data_fim'])}"
            linhas.append(f"`{pid}`  **{p['pergunta']}**\n{status}")

        await ctx.send(embed=info_embed(
            f"{Icon.LISTA}  Suas Enquetes ({len(minhas)})",
            "\n\n".join(linhas),
            self.bot.user,
        ))

    # ── DELETAR ───────────────────────────────────────────────────
    @poll.command(name="deletar", aliases=["delete", "apagar"])
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def poll_deletar(self, ctx: commands.Context, pid: str):
        gdata = _guild_polls(self._store, ctx.guild.id)
        pid   = pid.upper()
        if not pid.startswith("P-"): pid = "P-" + pid
        if pid not in gdata:
            await ctx.send(embed=erro_embed(f"Enquete `{pid}` não encontrada.", self.bot.user))
            return
        gdata.pop(pid)
        self._store.set(str(ctx.guild.id), gdata)
        await self._store.save()
        await ctx.send(embed=sucesso_embed(f"Enquete `{pid}` apagada.", self.bot.user))

    # ════════════════════  SISTEMA DE REAÇÕES  ══════════════════════

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if payload.user_id == self.bot.user.id:
            return
        await self._processar_reacao(payload, remover=False)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):
        if payload.user_id == self.bot.user.id:
            return
        await self._processar_reacao(payload, remover=True)

    async def _processar_reacao(self, payload: discord.RawReactionActionEvent, remover: bool):
        emoji_str = str(payload.emoji)
        if emoji_str not in OPTION_EMOJIS:
            return

        letra = OPTION_LETTERS[OPTION_EMOJIS.index(emoji_str)]
        gdata = _guild_polls(self._store, payload.guild_id)

        # Achar poll pela msg_id
        poll_id = None
        p       = None
        for pid, poll in gdata.items():
            if poll.get("msg_id") == str(payload.message_id):
                poll_id = pid
                p       = poll
                break

        if not p or p.get("encerrada"):
            return
        if letra not in {OPTION_LETTERS[i] for i in range(len(p["opcoes"]))}:
            return

        uid = str(payload.user_id)
        votantes: dict = p.setdefault("votantes", {})

        if remover:
            # Remove voto
            if uid in votantes and letra in votantes[uid]:
                votantes[uid].remove(letra)
                p["votos"][letra] = max(0, p["votos"].get(letra, 0) - 1)
                if not votantes[uid]:
                    del votantes[uid]
                    p["total_votantes"] = max(0, p.get("total_votantes", 1) - 1)
        else:
            # Adicionar voto
            if uid not in votantes:
                votantes[uid] = []
                p["total_votantes"] = p.get("total_votantes", 0) + 1

            if not p.get("multipla") and votantes[uid]:
                # Modo único: remove voto anterior via API
                guild   = self.bot.get_guild(payload.guild_id)
                canal   = guild.get_channel(int(p["canal_id"])) if guild else None
                if canal:
                    try:
                        msg = await canal.fetch_message(payload.message_id)
                        for old_letra in votantes[uid]:
                            old_emoji = OPTION_EMOJIS[OPTION_LETTERS.index(old_letra)]
                            await msg.remove_reaction(old_emoji, discord.Object(id=payload.user_id))
                        p["votos"][votantes[uid][0]] = max(0, p["votos"].get(votantes[uid][0], 0) - 1)
                    except Exception:
                        pass
                votantes[uid] = []

            if letra not in votantes[uid]:
                votantes[uid].append(letra)
                p["votos"][letra] = p["votos"].get(letra, 0) + 1

        _save_poll(self._store, payload.guild_id, poll_id, p)
        await self._store.save()

    # ════════════════════  LOOPS AUTOMÁTICOS  ═══════════════════════

    @tasks.loop(seconds=30)
    async def _encerrar_loop(self):
        """Encerra automaticamente polls vencidas."""
        now   = _now()
        all_d = self._store.all()
        for gid_str, gdata in all_d.items():
            for pid, p in list(gdata.items()):
                if p.get("encerrada"):
                    continue
                try:
                    fim = datetime.fromisoformat(p["data_fim"])
                    if now >= fim:
                        guild = self.bot.get_guild(int(gid_str))
                        if guild:
                            await self._encerrar_poll(guild, pid, p)
                except Exception:
                    pass

    @tasks.loop(minutes=2)
    async def _atualizar_loop(self):
        """Atualiza embed das polls ativas com placar em tempo real."""
        all_d = self._store.all()
        for gid_str, gdata in all_d.items():
            guild = self.bot.get_guild(int(gid_str))
            if not guild:
                continue
            for pid, p in list(gdata.items()):
                if p.get("encerrada") or not p.get("msg_id") or not p.get("canal_id"):
                    continue
                try:
                    canal = guild.get_channel(int(p["canal_id"]))
                    if not canal:
                        continue
                    msg = await canal.fetch_message(int(p["msg_id"]))
                    em  = poll_embed(
                        poll_id=pid, pergunta=p["pergunta"], opcoes=p["opcoes"],
                        votos=p["votos"], criador=p["criador"],
                        data_inicio=p["data_inicio"], data_fim=p["data_fim"],
                        anonima=p["anonima"], multipla=p["multipla"],
                        encerrada=False,
                        total_votantes=p.get("total_votantes", 0),
                        bot_user=self.bot.user,
                    )
                    await msg.edit(embed=em)
                except Exception:
                    pass

    @_encerrar_loop.before_loop
    @_atualizar_loop.before_loop
    async def _before(self):
        await self.bot.wait_until_ready()

    # ════════════════════  LÓGICA DE ENCERRAMENTO  ══════════════════

    async def _encerrar_poll(self, guild: discord.Guild, pid: str, p: dict, manual: bool = False):
        """Marca poll como encerrada, edita embed e posta resultado."""
        p["encerrada"] = True
        _save_poll(self._store, guild.id, pid, p)
        await self._store.save()

        # Editar mensagem original com embed "encerrada"
        if p.get("msg_id") and p.get("canal_id"):
            try:
                canal = guild.get_channel(int(p["canal_id"]))
                if canal:
                    msg = await canal.fetch_message(int(p["msg_id"]))
                    em_closed = poll_embed(
                        poll_id=pid, pergunta=p["pergunta"], opcoes=p["opcoes"],
                        votos=p["votos"], criador=p["criador"],
                        data_inicio=p["data_inicio"], data_fim=p["data_fim"],
                        anonima=p["anonima"], multipla=p["multipla"],
                        encerrada=True,
                        total_votantes=p.get("total_votantes", 0),
                        bot_user=self.bot.user,
                    )
                    await msg.edit(embed=em_closed)
            except Exception:
                pass

        # Postar resultado
        em_res = resultado_embed(
            poll_id=pid, pergunta=p["pergunta"], opcoes=p["opcoes"],
            votos=p["votos"], total_votantes=p.get("total_votantes", 0),
            criador=p["criador"],
            data_inicio=p["data_inicio"], data_fim=p["data_fim"],
            anonima=p["anonima"], bot_user=self.bot.user,
        )

        cfg = self._cfg(guild.id)
        canal_res = await self._canal_resultados(guild)
        canal_orig = guild.get_channel(int(p["canal_id"])) if p.get("canal_id") else None
        destino = canal_res or canal_orig

        ping_role = cfg("cargo_ping_poll")
        content = (
            f"<@&{ping_role}> {Icon.CONFETE}  **Enquete encerrada!**"
            if ping_role else
            f"{Icon.CONFETE}  **Enquete encerrada!  ·  Resultado:**"
        )

        if destino:
            try:
                res_msg = await destino.send(content=content, embed=em_res)
                p["resultado_msg"] = str(res_msg.id)
                _save_poll(self._store, guild.id, pid, p)
                await self._store.save()
            except Exception:
                pass


async def setup(bot: commands.AutoShardedBot):
    await bot.add_cog(Poll(bot))
