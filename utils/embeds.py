"""
utils/embeds.py  ·  Biblioteca visual da Hanako
Toda formatação, cores e blocos ANSI passam por aqui.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Optional

import discord


# ════════════════════════════  PALETA  ══════════════════════════════
class Color:
    POLL_ABERTA   = 0x5865F2   # azul  — enquete ativa
    POLL_ENCERRADA= 0x2B2D31   # cinza — encerrada
    VENCEDOR      = 0xFFD700   # ouro  — resultado
    EMPATE        = 0x00B0F4   # ciano — empate
    RAPIDA        = 0xFF4B6E   # rosa  — quickpoll
    SUCESSO       = 0x57F287
    ERRO          = 0xED4245
    INFO          = 0x00B0F4
    AVISO         = 0xFFC300
    CONFIG        = 0x9B59B6


# ════════════════════════════  ÍCONES  ══════════════════════════════
class Icon:
    POLL      = "🗳️"
    VOTO      = "✅"
    RESULTADO = "🏆"
    EMPATE    = "🤝"
    RELOGIO   = "⏰"
    CALENDARIO= "📅"
    GRAFICO   = "📊"
    FOGUETE   = "🚀"
    SPARKLE   = "✨"
    ESTRELA   = "⭐"
    FOGO      = "🔥"
    INFO      = "ℹ️"
    ERRO      = "❌"
    OK        = "✅"
    ENCERRADO = "🔒"
    ALVO      = "🎯"
    LISTA     = "📋"
    CONFIG    = "⚙️"
    CONFETE   = "🎊"
    COROA     = "👑"
    MEDALHA   = "🥇"
    AVISO     = "⚠️"


# ════════════════════  EMOJIS DE OPÇÃO (A–J)  ═══════════════════════
OPTION_EMOJIS = ["🇦","🇧","🇨","🇩","🇪","🇫","🇬","🇭","🇮","🇯"]
OPTION_LETTERS = ["A","B","C","D","E","F","G","H","I","J"]

# Emojis de reação para quickpoll sim/não
YESNO_EMOJIS = {"sim": "👍", "nao": "👎"}

# ════════════════════════════  HELPERS  ══════════════════════════════
FOOTER_TEXTO = "Hanako  ·  Votações da Comunidade Indie BR"


def _footer(bot_user=None) -> dict:
    icon = bot_user.display_avatar.url if bot_user else discord.Embed.Empty
    return {"text": FOOTER_TEXTO, "icon_url": icon}


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _fmt_dt(iso: str) -> str:
    try:
        dt = datetime.fromisoformat(iso)
        return dt.strftime("%d/%m/%Y às %H:%M UTC")
    except Exception:
        return iso


def _tempo_restante(iso_fim: str) -> str:
    try:
        fim = datetime.fromisoformat(iso_fim)
        now = _now()
        diff = (fim - now).total_seconds()
        if diff <= 0:
            return "Encerrada"
        h = int(diff // 3600)
        m = int((diff % 3600) // 60)
        if h >= 24:
            d = h // 24
            return f"{d}d {h%24}h restantes"
        if h > 0:
            return f"{h}h {m}min restantes"
        return f"{m}min restantes"
    except Exception:
        return "—"


# ═══════════════════════  BARRA DE PROGRESSO  ════════════════════════
def _barra(pct: float, largura: int = 18) -> str:
    """
    Barra de progresso com blocos Unicode.
    pct: 0.0 – 1.0
    Retorna ex: ████████░░░░░░░░░░  44%
    """
    filled = round(pct * largura)
    empty  = largura - filled
    bar    = "█" * filled + "░" * empty
    return f"{bar}  {pct*100:.1f}%"


# ════════════════════  EMBED PRINCIPAL DE POLL  ══════════════════════
def poll_embed(
    *,
    poll_id: str,
    pergunta: str,
    opcoes: list[str],
    votos: dict[str, int],          # {"A": 3, "B": 1, …}
    criador: str,
    data_inicio: str,
    data_fim: str,
    anonima: bool = False,
    multipla: bool = False,
    minimo_votos: int = 0,
    encerrada: bool = False,
    total_votantes: int = 0,
    bot_user=None,
) -> discord.Embed:

    total = sum(votos.values()) or 1
    cor   = Color.POLL_ENCERRADA if encerrada else Color.POLL_ABERTA
    status_str = f"{Icon.ENCERRADO}  ENCERRADA" if encerrada else f"{Icon.RELOGIO}  {_tempo_restante(data_fim)}"

    # Cabeçalho ANSI
    status_ansi_cor = "\u001b[1;31m" if encerrada else "\u001b[1;32m"
    desc = (
        "```ansi\n"
        f"\u001b[1;34m╔══════════════════════════════════════╗\u001b[0m\n"
        f"\u001b[1;34m║          ENQUETE DA COMUNIDADE       ║\u001b[0m\n"
        f"\u001b[1;34m╚══════════════════════════════════════╝\u001b[0m\n"
        f"{status_ansi_cor}{status_str}\u001b[0m"
        + (f"  ·  \u001b[0;36m{total_votantes} votante(s)\u001b[0m" if total_votantes else "")
        + "\n```\n"
    )

    # Flags
    flags = []
    if anonima:  flags.append("`🕵️ Anônima`")
    if multipla: flags.append("`🗂️ Múltipla escolha`")
    if minimo_votos: flags.append(f"`📊 Mín. {minimo_votos} votos p/ resultado`")
    if flags:
        desc += "  ".join(flags) + "\n"

    em = discord.Embed(
        title=f"{Icon.POLL}  {pergunta}",
        description=desc,
        color=cor,
        timestamp=_now(),
    )

    # Opções com barra de progresso
    for i, opcao in enumerate(opcoes):
        letra = OPTION_LETTERS[i]
        emoji = OPTION_EMOJIS[i]
        qtd   = votos.get(letra, 0)
        pct   = qtd / total
        barra = _barra(pct)

        em.add_field(
            name=f"{emoji}  {opcao}",
            value=(
                f"```\n{barra}\n{qtd} voto(s)\n```"
            ),
            inline=False,
        )

    # Rodapé de datas
    em.add_field(
        name=f"{Icon.CALENDARIO}  Início",
        value=f"```\n{_fmt_dt(data_inicio)}\n```",
        inline=True,
    )
    em.add_field(
        name=f"{Icon.RELOGIO}  Encerra",
        value=f"```\n{_fmt_dt(data_fim)}\n```",
        inline=True,
    )
    em.add_field(
        name=f"{Icon.LISTA}  ID",
        value=f"```\n{poll_id}\n```",
        inline=True,
    )

    em.set_author(name=f"Criado por {criador}", icon_url=discord.Embed.Empty)
    em.set_footer(**_footer(bot_user))
    return em


# ════════════════════════  EMBED DE RESULTADO  ═══════════════════════
def resultado_embed(
    *,
    poll_id: str,
    pergunta: str,
    opcoes: list[str],
    votos: dict[str, int],
    total_votantes: int,
    criador: str,
    data_inicio: str,
    data_fim: str,
    anonima: bool = False,
    bot_user=None,
) -> discord.Embed:

    total = sum(votos.values()) or 1

    # Ordenar por votos
    ranking = sorted(
        [(OPTION_LETTERS[i], opcoes[i], votos.get(OPTION_LETTERS[i], 0))
         for i in range(len(opcoes))],
        key=lambda x: x[2],
        reverse=True,
    )

    max_votos = ranking[0][2]
    vencedores = [r for r in ranking if r[2] == max_votos]
    empate     = len(vencedores) > 1

    # Cor e título
    cor    = Color.EMPATE if empate else Color.VENCEDOR
    titulo = (
        f"{Icon.EMPATE}  Empate!  ·  {pergunta}"
        if empate else
        f"{Icon.RESULTADO}  Resultado  ·  {pergunta}"
    )

    # Bloco ANSI do vencedor
    if empate:
        venc_nomes = " & ".join(f'"{r[1]}"' for r in vencedores)
        ansi_bloco = (
            "```ansi\n"
            f"\u001b[1;36m╔══════════════════════════════════════╗\u001b[0m\n"
            f"\u001b[1;36m║           RESULTADO FINAL            ║\u001b[0m\n"
            f"\u001b[1;36m╚══════════════════════════════════════╝\u001b[0m\n"
            f"\u001b[1;37mEMPATE entre {venc_nomes}\u001b[0m\n"
            f"\u001b[0;36m{max_votos} voto(s) cada  ·  {total_votantes} votante(s) no total\u001b[0m\n"
            "```"
        )
    else:
        venc = vencedores[0]
        pct_venc = venc[2] / total * 100
        ansi_bloco = (
            "```ansi\n"
            f"\u001b[1;33m╔══════════════════════════════════════╗\u001b[0m\n"
            f"\u001b[1;33m║           RESULTADO FINAL            ║\u001b[0m\n"
            f"\u001b[1;33m╚══════════════════════════════════════╝\u001b[0m\n"
            f"\u001b[1;37m{Icon.COROA}  \"{venc[1]}\"\u001b[0m\n"
            f"\u001b[1;33m{venc[2]} voto(s)  ·  {pct_venc:.1f}%  ·  {total_votantes} votante(s)\u001b[0m\n"
            "```"
        )

    em = discord.Embed(
        title=titulo,
        description=ansi_bloco,
        color=cor,
        timestamp=_now(),
    )

    # Ranking completo
    pos_emojis = ["🥇", "🥈", "🥉"] + ["4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
    prev_votos = None
    pos_real   = 0

    for idx, (letra, nome, qtd) in enumerate(ranking):
        if qtd != prev_votos:
            pos_real  = idx
        prev_votos = qtd

        pct   = qtd / total
        barra = _barra(pct)
        emoji_pos = pos_emojis[pos_real] if pos_real < len(pos_emojis) else "▪️"
        destaque = "**" if pos_real == 0 and not empate else ""

        em.add_field(
            name=f"{emoji_pos}  {destaque}{nome}{destaque}",
            value=f"```\n{barra}\n{qtd} voto(s)\n```",
            inline=False,
        )

    em.add_field(
        name=f"{Icon.CALENDARIO}  Período",
        value=f"```\n{_fmt_dt(data_inicio)} → {_fmt_dt(data_fim)}\n```",
        inline=False,
    )
    em.add_field(
        name=f"{Icon.LISTA}  ID",
        value=f"```\n{poll_id}\n```",
        inline=True,
    )
    em.add_field(
        name=f"{Icon.POLL}  Total de votos",
        value=f"```\n{sum(votos.values())}\n```",
        inline=True,
    )

    em.set_author(name=f"Criado por {criador}")
    em.set_footer(**_footer(bot_user))
    return em


# ════════════════════════  EMBED QUICKPOLL  ══════════════════════════
def quickpoll_embed(
    *,
    pergunta: str,
    criador: str,
    data_fim: str,
    bot_user=None,
) -> discord.Embed:

    em = discord.Embed(
        title=f"{Icon.POLL}  {pergunta}",
        description=(
            "```ansi\n"
            f"\u001b[1;35m╔══════════════════════════════════════╗\u001b[0m\n"
            f"\u001b[1;35m║         VOTAÇÃO RÁPIDA               ║\u001b[0m\n"
            f"\u001b[1;35m╚══════════════════════════════════════╝\u001b[0m\n"
            f"\u001b[0;37mReaja com 👍 para SIM ou 👎 para NÃO\u001b[0m\n"
            f"\u001b[0;36m{Icon.RELOGIO}  {_tempo_restante(data_fim)}\u001b[0m\n"
            "```"
        ),
        color=Color.RAPIDA,
        timestamp=_now(),
    )
    em.set_author(name=f"Pergunta de {criador}")
    em.add_field(
        name=f"{Icon.RELOGIO}  Encerra em",
        value=f"```\n{_fmt_dt(data_fim)}\n```",
        inline=True,
    )
    em.set_footer(**_footer(bot_user))
    return em


def quickpoll_resultado_embed(
    *,
    pergunta: str,
    sim: int,
    nao: int,
    criador: str,
    bot_user=None,
) -> discord.Embed:
    total = sim + nao or 1
    pct_sim = sim / total
    pct_nao = nao / total

    if sim > nao:
        cor     = Color.SUCESSO
        titulo  = f"{Icon.RESULTADO}  Aprovado!  ·  {pergunta}"
        ansi_cor= "\u001b[1;32m"
        resultado_str = "APROVADO"
    elif nao > sim:
        cor     = Color.ERRO
        titulo  = f"{Icon.ENCERRADO}  Reprovado  ·  {pergunta}"
        ansi_cor= "\u001b[1;31m"
        resultado_str = "REPROVADO"
    else:
        cor     = Color.EMPATE
        titulo  = f"{Icon.EMPATE}  Empate  ·  {pergunta}"
        ansi_cor= "\u001b[1;36m"
        resultado_str = "EMPATE"

    em = discord.Embed(
        title=titulo,
        description=(
            "```ansi\n"
            f"{ansi_cor}━━━━━━  {resultado_str}  ━━━━━━\u001b[0m\n"
            "```"
        ),
        color=cor,
        timestamp=_now(),
    )
    em.add_field(
        name="👍  Sim",
        value=f"```\n{_barra(pct_sim)}\n{sim} voto(s)\n```",
        inline=False,
    )
    em.add_field(
        name="👎  Não",
        value=f"```\n{_barra(pct_nao)}\n{nao} voto(s)\n```",
        inline=False,
    )
    em.set_author(name=f"Pergunta de {criador}")
    em.set_footer(**_footer(bot_user))
    return em


# ════════════════════════  EMBEDS UTILITÁRIOS  ═══════════════════════
def sucesso_embed(texto: str, bot_user=None) -> discord.Embed:
    em = discord.Embed(description=f"{Icon.OK}  {texto}", color=Color.SUCESSO)
    em.set_footer(**_footer(bot_user))
    return em


def erro_embed(texto: str, bot_user=None) -> discord.Embed:
    em = discord.Embed(description=f"{Icon.ERRO}  {texto}", color=Color.ERRO)
    em.set_footer(**_footer(bot_user))
    return em


def info_embed(titulo: str, desc: str, bot_user=None) -> discord.Embed:
    em = discord.Embed(title=f"{Icon.INFO}  {titulo}", description=desc,
                       color=Color.INFO, timestamp=_now())
    em.set_footer(**_footer(bot_user))
    return em


def aviso_embed(texto: str, bot_user=None) -> discord.Embed:
    em = discord.Embed(description=f"{Icon.AVISO}  {texto}", color=Color.AVISO)
    em.set_footer(**_footer(bot_user))
    return em
