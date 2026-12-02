from discord.ext import commands
from core.services.user_service import user_service
from core.i18n import i18n

class GeneralCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="start")
    async def start_cmd(self, ctx: commands.Context):
        user = await user_service.get_or_create(
            platform="discord",
            external_id=ctx.author.id,
            username=str(ctx.author)
        )
        text = i18n.get("common.welcome", lang=user.lang, name=ctx.author.display_name)
        await ctx.send(text)

async def setup(bot: commands.Bot):
    await bot.add_cog(GeneralCog(bot))
