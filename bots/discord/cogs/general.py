from discord.ext import commands
from core.services.user_service import user_service
from core.i18n import i18n
from ..checks import require_permission


class GeneralCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="start")
    @require_permission("cmd.start")
    async def cmd_start(self, ctx: commands.Context):
        user = await user_service.get_or_create("discord", ctx.author.id, str(ctx.author))
        text = i18n.get("common.welcome", lang=user.lang, name=ctx.author.display_name)
        await ctx.send(text)

    @commands.command(name="id")
    async def cmd_id(self, ctx: commands.Context):
        lines = [
            f"ID канала: `{ctx.channel.id}`",
            f"Ваш ID: `{ctx.author.id}`",
        ]
        if ctx.guild:
            lines.insert(0, f"ID сервера: `{ctx.guild.id}`")
        await ctx.send("\n".join(lines))


async def setup(bot: commands.Bot):
    await bot.add_cog(GeneralCog(bot))
