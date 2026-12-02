from discord.ext import commands
from core.services.user_service import user_service
from core.services.access_service import access_service
from core.i18n import i18n

def require_permission(feature_key: str):
    async def predicate(ctx: commands.Context) -> bool:
        user = await user_service.get_or_create("discord", ctx.author.id)
        allowed = await access_service.has_permission(user.id, feature_key)
        if not allowed:
            await ctx.send(i18n.get("common.no_permission", lang=user.lang))
        return allowed
    return commands.check(predicate)
