from aiogram import Router
from . import start, faq, settings

def get_main_router() -> Router:
    main_router = Router(name="main")
    main_router.include_routers(
        start.router,
        faq.router,
        settings.router,
    )
    return main_router
