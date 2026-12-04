import json
import os
import re
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

from ..services import ask_ai

ROOT = Path(__file__).resolve().parents[2]
WELCOME_FILE = ROOT / "welcome_config.json"

SAFE_PERMISSIONS = {
    "view_channel", "send_messages", "read_message_history", "connect", "speak",
    "attach_files", "embed_links", "add_reactions", "use_application_commands",
    "create_public_threads", "send_messages_in_threads", "manage_messages"
}

SYSTEM = """
Você projeta servidores Discord profissionais. Retorne somente JSON válido.
Ordem: INFORMAÇÕES (boas-vindas, regras, anúncios), COMUNIDADE, áreas do TEMA,
SUPORTE e EQUIPE por último. Canais privados devem ficar em categoria própria
de equipe e usar private:true e allowed_roles com nomes exatos dos cargos.
Não invente permissões perigosas. Use somente estas permissões de cargos:
view_channel, send_messages, read_message_history, connect, speak, attach_files,
embed_links, add_reactions, use_application_commands, create_public_threads,
send_messages_in_threads, manage_messages. Nunca use Administrator,
manage_guild, manage_roles, manage_channels, ban_members ou kick_members.
Até 12 cargos, 12 categorias, 40 canais e 10 canais por categoria.
Formato:
{
 "server_name":"",
 "summary":"",
 "welcome_message":"Olá {mention}! Bem-vindo(a) ao {server}! Leia #regras.",
 "roles":[{"name":"Moderador","color":"#3498DB","permissions":["manage_messages"]}],
 "categories":[
  {"name":"INFORMAÇÕES","purpose":"Orientações","channels":[
   {"name":"boas-vindas","type":"text","topic":"Comece aqui","private":false,"allowed_roles":[]},
   {"name":"regras","type":"text","topic":"Regras","private":false,"allowed_roles":[]}
  ]}
 ]
}
""".strip()


def clean_name(value):
    value = re.sub(r"[^\w\- ]", "", str(value), flags=re.UNICODE)
    return value.strip().lower().replace(" ", "-")[:90] or "novo-canal"


def fallback_plan(description):
    gaming = any(w in description.lower() for w in ("jogo", "game", "minecraft", "roblox", "gamer", "fortnite"))
    categories = [
        {"name": "INFORMAÇÕES", "purpose": "Orientações essenciais.", "channels": [
            {"name": "boas-vindas", "type": "text", "topic": "Comece por aqui."},
            {"name": "regras", "type": "text", "topic": "Regras da comunidade."},
            {"name": "anúncios", "type": "text", "topic": "Comunicados importantes."}]},
        {"name": "COMUNIDADE", "purpose": "Convivência.", "channels": [
            {"name": "chat-geral", "type": "text", "topic": "Conversa geral."},
            {"name": "mídia", "type": "text", "topic": "Compartilhe conteúdos."},
            {"name": "bate-papo", "type": "voice", "topic": ""}]},
        {"name": "SUPORTE", "purpose": "Ajuda e sugestões.", "channels": [
            {"name": "ajuda", "type": "text", "topic": "Peça ajuda."},
            {"name": "sugestões", "type": "text", "topic": "Envie ideias."}]},
        {"name": "EQUIPE", "purpose": "Área privada.", "channels": [
            {"name": "chat-staff", "type": "text", "topic": "Equipe.",
             "private": True, "allowed_roles": ["Administrador", "Moderador"]},
            {"name": "voz-staff", "type": "voice", "topic": "",
             "private": True, "allowed_roles": ["Administrador", "Moderador"]}]}
    ]
    if gaming:
        categories.insert(2, {"name": "JOGOS", "purpose": "Jogar em grupo.", "channels": [
            {"name": "procurar-grupo", "type": "text", "topic": "Encontre pessoas."},
            {"name": "sala-de-jogo", "type": "voice", "topic": ""}]})
    return {
        "server_name": "", "summary": "Estrutura inicial personalizada.",
        "welcome_message": "Olá {mention}! Seja bem-vindo(a) ao {server}! Leia #regras e aproveite.",
        "roles": [
            {"name": "Administrador", "color": "#E74C3C", "permissions": []},
            {"name": "Moderador", "color": "#3498DB", "permissions": ["manage_messages"]},
            {"name": "Membro", "color": "#2ECC71", "permissions": ["view_channel", "send_messages", "read_message_history", "connect", "speak"]}
        ],
        "categories": categories
    }


def extract_json(raw):
    value = re.sub(r"^\s*```(?:json)?\s*", "", raw.strip(), flags=re.I)
    value = re.sub(r"\s*```\s*$", "", value)
    start, end = value.find("{"), value.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("A resposta da IA não contém JSON.")
    return json.loads(value[start:end + 1])


def normalize_plan(plan):
    if not isinstance(plan, dict):
        raise ValueError("Projeto inválido.")
    raw_roles = plan.get("roles", [])
    raw_categories = plan.get("categories", [])
    if not isinstance(raw_roles, list) or not isinstance(raw_categories, list):
        raise ValueError("A IA retornou cargos ou categorias em formato inválido.")
    roles = []
    for item in raw_roles[:12]:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()[:100]
        color = str(item.get("color", "#5865F2"))
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            color = "#5865F2"
        perms = item.get("permissions", [])
        if not isinstance(perms, list):
            perms = []
        perms = sorted({str(p) for p in perms if str(p) in SAFE_PERMISSIONS})
        if name:
            roles.append({"name": name, "color": color, "permissions": perms})

    categories = []
    total = 0
    for raw_cat in raw_categories[:12]:
        if not isinstance(raw_cat, dict):
            continue
        channels = []
        for raw in raw_cat.get("channels", [])[:10]:
            if total >= 40 or not isinstance(raw, dict):
                break
            kind = raw.get("type", "text")
            if kind not in ("text", "voice"):
                kind = "text"
            allowed = raw.get("allowed_roles", [])
            if not isinstance(allowed, list):
                allowed = []
            channels.append({
                "name": clean_name(raw.get("name", "canal")),
                "type": kind,
                "topic": str(raw.get("topic", ""))[:1024] if kind == "text" else "",
                "private": bool(raw.get("private", False)),
                "allowed_roles": [str(x).strip()[:100] for x in allowed if str(x).strip()][:12]
            })
            total += 1
        if channels:
            categories.append({"name": str(raw_cat.get("name", "GERAL"))[:100],
                               "purpose": str(raw_cat.get("purpose", ""))[:200],
                               "channels": channels})

    info = next((c for c in categories if any(w in c["name"].casefold()
                 for w in ("inform", "início", "inicio", "start"))), None)
    if info is None:
        info = {"name": "INFORMAÇÕES", "purpose": "Orientações essenciais.", "channels": []}
        categories.insert(0, info)
    else:
        categories.remove(info)
        categories.insert(0, info)

    def place_channel(words, name, topic, index):
        found = next((ch for ch in info["channels"] if any(w in ch["name"].casefold() for w in words)), None)
        if found:
            info["channels"].remove(found)
        else:
            found = {"name": name, "type": "text", "topic": topic, "private": False, "allowed_roles": []}
        info["channels"].insert(index, found)

    place_channel(("boas-vindas", "bem-vindo", "welcome"), "boas-vindas",
                  "Dê as boas-vindas e explique como começar.", 0)
    place_channel(("regras", "rules"), "regras", "Leia as regras antes de participar.", 1)

    def category_rank(cat):
        name = cat["name"].casefold()
        if any(w in name for w in ("comunidade", "geral", "chat")):
            return 0
        if any(w in name for w in ("suporte", "ajuda", "help")):
            return 2
        if any(w in name for w in ("equipe", "staff", "modera", "admin")):
            return 3
        return 1
    categories[1:] = sorted(categories[1:], key=category_rank)

    # Canais privados são agrupados em categorias próprias para não tornar públicos
    # os demais canais da mesma categoria.
    public_categories = []
    private_categories = []
    for cat in categories:
        public_channels = [ch for ch in cat["channels"] if not ch["private"]]
        private_channels = [ch for ch in cat["channels"] if ch["private"]]
        if public_channels:
            public_categories.append({**cat, "channels": public_channels})
        if private_channels:
            private_categories.append({**cat, "name": cat["name"] + " — PRIVADO", "channels": private_channels})
    categories = public_categories + private_categories
    # Reforça equipe no final.
    categories.sort(key=lambda c: (0 if c["name"] == info["name"] else 1,
                                   3 if any(w in c["name"].casefold() for w in ("equipe", "staff", "privado")) else category_rank(c)))
    if not any(ch["name"] == "boas-vindas" for ch in info["channels"]):
        raise ValueError("Não foi possível criar o canal de boas-vindas.")
    if not any(ch["name"] == "regras" for ch in info["channels"]):
        raise ValueError("Não foi possível criar o canal de regras.")
    return {
        "server_name": str(plan.get("server_name", ""))[:100],
        "summary": str(plan.get("summary", ""))[:500],
        "welcome_message": str(plan.get("welcome_message") or "Olá {mention}! Bem-vindo(a) ao {server}!").replace("@everyone", "").replace("@here", "")[:1500],
        "roles": roles, "categories": categories
    }


def build_embed(plan, description):
    embed = discord.Embed(title="Prévia inteligente do NEXUS",
                          description=plan["summary"] or description[:700],
                          color=discord.Color.blurple())
    if plan["server_name"]:
        embed.add_field(name="Nome sugerido", value=plan["server_name"], inline=False)
    role_lines = [f"• **{r['name']}** — {r['color']} | " +
                  (", ".join(r["permissions"]) if r["permissions"] else "permissões padrão")
                  for r in plan["roles"]]
    embed.add_field(name=f"Cargos ({len(role_lines)})",
                    value="\n".join(role_lines)[:1024] or "Nenhum", inline=False)
    for cat in plan["categories"]:
        lines = [f"_{cat['purpose']}_"] if cat["purpose"] else []
        for ch in cat["channels"]:
            lines.append(("🔊" if ch["type"] == "voice" else "#") + " " + ch["name"] +
                         (" 🔒" if ch["private"] else ""))
            if ch["private"]:
                lines.append("  └ Acesso: " + (", ".join(ch["allowed_roles"]) or "nenhum cargo autorizado"))
        embed.add_field(name=f"{cat['name']} ({len(cat['channels'])} canais)",
                        value="\n".join(lines)[:1024] or "Sem canais", inline=False)
    embed.add_field(name="Boas-vindas automáticas", value=plan["welcome_message"][:1024], inline=False)
    count = sum(len(c["channels"]) for c in plan["categories"])
    embed.set_footer(text=f"{count} canais • {len(plan['categories'])} categorias • nada criado até confirmar")
    return embed


class EditModal(discord.ui.Modal, title="Editar prévia do servidor"):
    changes = discord.ui.TextInput(label="Descreva as alterações",
        placeholder="Ex.: crie uma categoria de eventos e adicione canal de novidades...",
        style=discord.TextStyle.paragraph, max_length=1500)

    def __init__(self, view):
        super().__init__()
        self.build_view = view

    async def on_submit(self, interaction):
        if interaction.user.id != self.build_view.author_id:
            return await interaction.response.send_message("Somente quem iniciou pode editar.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            prompt = ("Projeto atual:\n" + json.dumps(self.build_view.plan, ensure_ascii=False) +
                      "\nAlterações pedidas:\n" + self.changes.value +
                      "\nAtualize o JSON inteiro e mantenha todas as regras de segurança e ordenação.")
            raw = await ask_ai(prompt, SYSTEM, temperature=0.35, max_completion_tokens=6000)
            if not raw:
                raise RuntimeError("A IA não está disponível para editar.")
            self.build_view.plan = normalize_plan(extract_json(raw))
            if self.build_view.message is not None:
                await self.build_view.message.edit(embed=build_embed(self.build_view.plan, self.build_view.description),
                                                  view=self.build_view)
            await interaction.followup.send("Prévia atualizada. Confira a mensagem e confirme quando estiver pronta.", ephemeral=True)
        except Exception as exc:
            await interaction.followup.send(f"Falha ao editar: {str(exc)[:400]}", ephemeral=True)


class BuildView(discord.ui.View):
    def __init__(self, author_id, plan, description):
        super().__init__(timeout=300)
        self.author_id, self.plan, self.description = author_id, plan, description
        self.message = None

    async def interaction_check(self, interaction):
        if interaction.user.id != self.author_id:
            await interaction.response.send_message("Somente quem iniciou pode usar esta prévia.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Editar prévia", style=discord.ButtonStyle.primary, emoji="✏️")
    async def edit_button(self, interaction, button):
        await interaction.response.send_modal(EditModal(self))

    @discord.ui.button(label="Criar estrutura", style=discord.ButtonStyle.success, emoji="🏗️")
    async def create_button(self, interaction, button):
        guild = interaction.guild
        if not guild or not interaction.user.guild_permissions.manage_guild:
            return await interaction.response.send_message("Você precisa de Gerenciar Servidor.", ephemeral=True)
        bot_member = guild.me
        if not bot_member or not bot_member.guild_permissions.manage_channels or not bot_member.guild_permissions.manage_roles:
            return await interaction.response.send_message("O bot precisa de Gerenciar Canais e Gerenciar Cargos.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        made = []
        try:
            role_map = {}
            for spec in self.plan["roles"]:
                role = discord.utils.get(guild.roles, name=spec["name"])
                if role is None:
                    perms = discord.Permissions.none()
                    for perm in spec["permissions"]:
                        if perm in SAFE_PERMISSIONS:
                            setattr(perms, perm, True)
                    role = await guild.create_role(name=spec["name"],
                        color=discord.Color.from_str(spec["color"]), permissions=perms,
                        reason="Estrutura solicitada pelo NEXUS")
                    made.append("cargo " + role.name)
                role_map[spec["name"]] = role

            welcome_channel = None
            for cat_spec in self.plan["categories"]:
                private = any(ch["private"] for ch in cat_spec["channels"])
                overwrites = None
                if private:
                    overwrites = {guild.default_role: discord.PermissionOverwrite(view_channel=False),
                                  bot_member: discord.PermissionOverwrite(view_channel=True)}

                category = await guild.create_category(cat_spec["name"], overwrites=overwrites,
                    reason="Estrutura solicitada pelo NEXUS")
                made.append("categoria " + category.name)
                for ch in cat_spec["channels"]:
                    channel_overwrites = None
                    if ch["private"]:
                        channel_overwrites = {bot_member: discord.PermissionOverwrite(view_channel=True)}
                        for role_name in ch["allowed_roles"]:
                            role = role_map.get(role_name) or discord.utils.get(guild.roles, name=role_name)
                            if role:
                                channel_overwrites[role] = discord.PermissionOverwrite(
                                    view_channel=True, read_message_history=True,
                                    send_messages=(ch["type"] == "text"),
                                    connect=(ch["type"] == "voice"))
                    if ch["type"] == "text":
                        channel = await guild.create_text_channel(ch["name"], category=category,
                            topic=ch["topic"] or None, overwrites=channel_overwrites,
                            reason="Estrutura solicitada pelo NEXUS")
                    else:
                        channel = await guild.create_voice_channel(ch["name"], category=category,
                            overwrites=channel_overwrites, reason="Estrutura solicitada pelo NEXUS")
                    if ch["private"] and welcome_channel is None:
                        pass
                    if ch["name"] == "boas-vindas" and isinstance(channel, discord.TextChannel):
                        welcome_channel = channel
                    made.append("#" + channel.name)

            if welcome_channel:
                try:
                    data = {}
                    if WELCOME_FILE.exists():
                        data = json.loads(WELCOME_FILE.read_text(encoding="utf-8"))
                    data[str(guild.id)] = {"channel_id": welcome_channel.id,
                                           "message": self.plan["welcome_message"]}
                    WELCOME_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                except OSError as exc:
                    raise RuntimeError("Não foi possível salvar a configuração de boas-vindas: " + str(exc))

            for child in self.children:
                child.disabled = True
            await interaction.edit_original_response(content=
                f"✅ Estrutura criada! {len(made)} itens. Nenhum item existente foi apagado.\n" +
                ", ".join(made[:35]) + "\nBoas-vindas automáticas configuradas.",
                embed=None, view=self)
        except discord.Forbidden:
            await interaction.followup.send("Permissões insuficientes. Confira Gerenciar Canais/Cargos e a hierarquia do bot.", ephemeral=True)
        except Exception as exc:
            await interaction.followup.send(f"Erro: {str(exc)[:450]}. Itens já criados foram mantidos.", ephemeral=True)

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancel_button(self, interaction, button):
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="Criação cancelada. Nada foi alterado.", embed=None, view=self)


class ServerBuilder(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        try:
            if not WELCOME_FILE.exists():
                return
            data = json.loads(WELCOME_FILE.read_text(encoding="utf-8"))
            config = data.get(str(member.guild.id))
            if not config:
                return
            channel = member.guild.get_channel(int(config["channel_id"]))
            if not isinstance(channel, discord.TextChannel):
                return
            message = str(config["message"])[:1500].replace("{mention}", member.mention).replace("{server}", member.guild.name)
            await channel.send(message, allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False))
        except (OSError, ValueError, KeyError, TypeError, discord.Forbidden):
            return

    @app_commands.command(name="criarservidor", description="Planeja uma estrutura personalizada para este servidor")
    @app_commands.describe(descricao="Descreva o tema, público e recursos desejados")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def criarservidor(self, interaction: discord.Interaction, descricao: str):
        if not interaction.guild:
            return await interaction.response.send_message("Use este comando dentro do servidor.", ephemeral=True)
        if not interaction.app_permissions.manage_channels or not interaction.app_permissions.manage_roles:
            return await interaction.response.send_message("Preciso das permissões Gerenciar Canais e Gerenciar Cargos.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            prompt = (f"Servidor: {interaction.guild.name}\nDescrição: {descricao}\n"
                      "Planeje categorias, canais, cargos, permissões mínimas, canais privados e mensagem de boas-vindas.")
            raw = await ask_ai(prompt, SYSTEM, temperature=0.4, max_completion_tokens=6000)
            plan = normalize_plan(extract_json(raw)) if raw else normalize_plan(fallback_plan(descricao))
            view = BuildView(interaction.user.id, plan, descricao)
            view.message = await interaction.followup.send(embed=build_embed(plan, descricao), view=view, ephemeral=True)
        except Exception as exc:
            await interaction.followup.send(f"Não consegui montar o plano: {str(exc)[:450]}", ephemeral=True)


async def setup(bot):
    await bot.add_cog(ServerBuilder(bot))
