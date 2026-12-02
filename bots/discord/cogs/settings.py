from discord.ext import commands
from core.services.user_service import user_service
from core.i18n import i18n

class SettingsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="lang")
    async def lang_cmd(self, ctx: commands.Context, code: str = ""):
        user = await user_service.get_or_create("discord", ctx.author.id)
        if code in ("ru", "en"):
            await user_service.set_language("discord", ctx.author.id, code)
            await ctx.send(i18n.get("common.lang_changed", lang=code))
        else:
            await ctx.send(f"{i18n.get('common.choose_lang', lang=user.lang)} (`!lang ru` / `!lang en`)")

async def setup(bot: commands.Bot):
    await bot.add_cog(SettingsCog(bot))
