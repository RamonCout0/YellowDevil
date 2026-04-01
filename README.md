# 🗳️ Yellow Devil — Bot de Votações Indie

> Bot de Discord para votações, enquetes e decisões da comunidade  
> Feito para gamedevs indie brasileiros

---

## ✨ Funcionalidades

| Módulo | Comandos | Descrição |
|--------|----------|-----------|
| 🗳️ Enquetes | `h!poll criar/listar/info/resultado/encerrar/meu/deletar` | Wizard completo com duração, múltipla escolha, modo anônimo |
| 🚀 Voto Rápido | `h!voto "Pergunta?" [duração]` | Sim/não via reação 👍👎 |
| ⚙️ Config | `h!config set/show/reset` | Configuração por servidor |
| ❓ Help | `h!help [módulo]` | Ajuda detalhada |

---

## 🚀 Deploy no ShardCloud

1. Upload da pasta `YellowDevil/`
2. Definir variável de ambiente `DISCORD_TOKEN`
3. Arquivo de entrada: `start.py`
4. Python: **3.11+**
5. Deploy ✅

**Dependência única:**
```
discord.py>=2.4.0
```

---

## 🔑 Intents necessários (Dev Portal)

**discord.com/developers/applications → Bot → Privileged Gateway Intents**

| Intent | Necessário? |
|--------|------------|
| Presence Intent | ❌ Não |
| Server Members Intent | ❌ Não |
| **Message Content Intent** | ✅ **Sim** |

---

## ⚙️ Configuração inicial

```
h!config set canal_polls       <ID do canal>
h!config set canal_resultados  <ID do canal>   ← opcional
h!config set cargo_ping_poll   <ID do cargo>   ← opcional
```

---

## 🗳️ Criando uma enquete

```
h!poll criar
```
O wizard pergunta:
1. Pergunta da enquete
2. Opções (separadas por `;`)
3. Duração (`30m` / `2h` / `1d`)
4. Múltipla escolha? (sim/não)
5. Anônima? (sim/não)

**Votação:** reaja com 🇦 🇧 🇨 🇩... — o bot remove reações extras em modo single-choice.

---

## 🚀 Votação rápida

```
h!voto "Topam game jam esse fim de semana?" 1h
```

Reaja com 👍 sim / 👎 não. Resultado automático ao encerrar.

---

## 📁 Estrutura

```
YellowDevil/
├── YellowDevil.py          # Entry point + bot
├── start.py           # Compatível ShardCloud
├── requirements.txt
├── .env.example
├── cogs/
│   ├── poll.py        # Enquetes completas
│   ├── quickpoll.py   # Votação rápida sim/não
│   ├── config.py      # Configuração por servidor
│   └── help.py        # Help visual
└── utils/
    ├── embeds.py      # Biblioteca visual (cores, barras, ANSI)
    └── storage.py     # Persistência JSON (economia de RAM)
```

---

## 💾 Economia de RAM

- `max_messages=512` — cache mínimo para reações
- `chunk_guilds_at_startup=False`
- `MemberCacheFlags.none()`
- Intents mínimos
- Storage JSON com lazy-load e flush assíncrono

---

*YellowDevil  ·  Votações da Comunidade Indie BR*
