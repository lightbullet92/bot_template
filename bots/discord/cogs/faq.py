from discord.ext import commands
from core.services.user_service import user_service
from core.i18n import i18n
from bots.discord.checks import require_permission


class FaqCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="faq")
    @require_permission("cmd.faq")
    async def faq_cmd(self, ctx: commands.Context):
        user = await user_service.get_or_create(
            platform="discord",
            external_id=ctx.author.id,
            username=str(ctx.author)
        )

        title = i18n.get("faq.title", lang=user.lang)
        q1 = i18n.get("faq.items.how_it_works", lang=user.lang)
        q2 = i18n.get("faq.items.support", lang=user.lang)

        await ctx.send(f"**{title}**\n• {q1}\n• {q2}")


async def setup(bot: commands.Bot):
    await bot.add_cog(FaqCog(bot))
