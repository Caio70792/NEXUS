import discord
from discord import app_commands
from discord.ext import commands
from ..services import ask_ai

class AIChat(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="ia", description="Converse com a inteligência artificial NEXUS")
    @app_commands.describe(mensagem="O que você quer perguntar?")
    async def ia(self, interaction: discord.Interaction, mensagem: str):
        await interaction.response.defer(thinking=True)
        try:
            answer = await ask_ai(mensagem)
            if not answer:
                answer = "A IA ainda não foi configurada. Adicione AI_API_KEY no arquivo .env e reinicie o bot."
            await interaction.followup.send(answer[:1900])
        except Exception as exc:
            await interaction.followup.send(f"Não consegui consultar a IA: {str(exc)[:500]}")

async def setup(bot): await bot.add_cog(AIChat(bot))
