"""
cogs/help.py  ·  Help visual da Yellow Devil
"""
from __future__ import annotations
import discord
from discord.ext import commands
from utils.embeds import Icon, Color, _now, _footer, FOOTER_TEXTO


class Help(commands.Cog, name="Help"):
    def __init__(self, bot):
        self.bot = bot

    def _ft(self):
        return {"text": FOOTER_TEXTO, "icon_url": self.bot.user.display_avatar.url}

    @commands.command(name="help", aliases=["ajuda", "h", "?"])
    async def help_cmd(self, ctx, *, modulo: str = None):
        if modulo:
            await self._modulo(ctx, modulo.lower())
            return

        em = discord.Embed(
            title=f"{Icon.SPARKLE}  Yellow Devil  ·  Central de Ajuda",
            description=(
                "```ansi\n"
                "\u001b[1;35m╔════════════════════════════════════════════╗\u001b[0m\n"
                "\u001b[1;35m║   Yellow Devil  ·  Bot de Votações Indie   ║\u001b[0m\n"
                "\u001b[1;35m╚════════════════════════════════════════════╝\u001b[0m\n"
                "\u001b[0;37mPrefixo: \u001b[1;37mh!\u001b[0m\n"
                "```"
            ),
            color=Color.INFO,
            timestamp=_now(),
        )

        em.add_field(
            name=f"{Icon.POLL}  Enquetes  `h!help poll`",
            value=(
                "`h!poll criar` `h!poll listar` `h!poll info <id>`\n"
                "`h!poll resultado <id>` `h!poll encerrar <id>`\n"
                "`h!poll meu` `h!poll deletar <id>`"
            ),
            inline=False,
        )
        em.add_field(
            name=f"{Icon.FOGUETE}  Votação Rápida  `h!help voto`",
            value="`h!voto \"Pergunta?\" [duração]`  — votação sim/não rápida",
            inline=False,
        )
        em.add_field(
            name=f"{Icon.CONFIG}  Configuração  `h!help config`",
            value="`h!config set <chave> <valor>` `h!config show` `h!config reset`",
            inline=False,
        )
        em.add_field(
            name="━" * 35,
            value=(
                f"{Icon.RELOGIO}  Duração: `30m` `2h` `1d`\n"
                f"{Icon.LISTA}  IDs começam com `P-` (poll) ou `Q-` (quick)"
            ),
            inline=False,
        )

        em.set_thumbnail(url=self.bot.user.display_avatar.url)
        em.set_footer(**self._ft())
        await ctx.send(embed=em)

    async def _modulo(self, ctx, modulo):
        pages = {
            "poll": self._page_poll,
            "enquete": self._page_poll,
            "voto": self._page_voto,
            "config": self._page_config,
        }
        fn = pages.get(modulo)
        if fn:
            await ctx.send(embed=fn())
        else:
            em = discord.Embed(
                description=f"{Icon.ERRO}  Módulo `{modulo}` não encontrado. Tente: `poll`, `voto`, `config`.",
                color=0xED4245,
            )
            await ctx.send(embed=em)

    def _page_poll(self):
        em = discord.Embed(title=f"{Icon.POLL}  Módulo: Enquetes", color=Color.POLL_ABERTA, timestamp=_now())
        cmds = [
            ("h!poll criar",               "Abre o wizard interativo. Define pergunta, opções (separadas por `;`), duração, múltipla escolha e modo anônimo."),
            ("h!poll listar",              "Lista todas as enquetes ativas no servidor com tempo restante."),
            ("h!poll info <id>",           "Mostra o placar atual da enquete."),
            ("h!poll resultado <id>",      "Exibe o resultado com pódio e barras de progresso."),
            ("h!poll encerrar <id>",       "Encerra manualmente e posta resultado. Requer `Gerenciar Servidor`."),
            ("h!poll meu",                 "Exibe todas as enquetes que você criou."),
            ("h!poll deletar <id>",        "Apaga uma enquete do registro. Requer `Gerenciar Servidor`."),
        ]
        for cmd, desc in cmds:
            em.add_field(name=f"`{cmd}`", value=desc, inline=False)
        em.add_field(
            name="Como votar",
            value=(
                "Reaja ao emoji correspondente à opção desejada.\n"
                "`🇦` = opção 1  ·  `🇧` = opção 2  ·  `🇨` = opção 3  e assim por diante.\n"
                "Para remover seu voto: remova a reação."
            ),
            inline=False,
        )
        em.set_footer(**self._ft())
        return em

    def _page_voto(self):
        em = discord.Embed(title=f"{Icon.FOGUETE}  Módulo: Votação Rápida", color=Color.RAPIDA, timestamp=_now())
        em.add_field(
            name="`h!voto \"Pergunta?\" [duração]`",
            value=(
                "Cria uma votação rápida sim/não.\n"
                "A duração é opcional — padrão: `10m`.\n\n"
                "Exemplos:\n"
                "`h!voto \"Fazer live amanhã?\" 1h`\n"
                "`h!voto \"Topam game jam no fim de semana?\" 2d`\n"
                "`h!voto \"Novo canal de arte?\" 30m`"
            ),
            inline=False,
        )
        em.add_field(
            name="Como votar",
            value="Reaja com 👍 para **sim** ou 👎 para **não**.",
            inline=False,
        )
        em.add_field(
            name="Resultado",
            value="Postado automaticamente ao encerrar, com barras de progresso e veredicto em destaque.",
            inline=False,
        )
        em.set_footer(**self._ft())
        return em

    def _page_config(self):
        em = discord.Embed(title=f"{Icon.CONFIG}  Módulo: Configuração", color=Color.CONFIG, timestamp=_now())
        em.add_field(name="`h!config set <chave> <valor>`", value="Define uma configuração. Requer Administrador.", inline=False)
        em.add_field(name="`h!config show`", value="Exibe todas as configurações do servidor.", inline=False)
        em.add_field(name="`h!config reset`", value="Reseta todas as configurações.", inline=False)
        em.add_field(
            name="Chaves disponíveis",
            value=(
                "`canal_polls` — canal para enquetes\n"
                "`canal_resultados` — canal exclusivo para resultados\n"
                "`cargo_ping_poll` — cargo mencionado em novas enquetes"
            ),
            inline=False,
        )
        em.set_footer(**self._ft())
        return em


async def setup(bot):
    await bot.add_cog(Help(bot))
