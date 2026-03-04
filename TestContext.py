PLUGIN_METADATA = {
    "name": "Test Context",
    "description": {
        "zh_cn": "仅供测试 RTextMCDRTranslation"
    },
    "version": "1.0",
    "id": "test_context"
}


import asyncio
from mcdreforged.api.all import *


TRANSLATION = {
    'zh_cn': {
        "test_context": {
            "test_message": "当前显示为中文(zh_cn)，MCDR 配置语言 {}"
        }
    },
    'en_us': {
        "test_context": {
            "test_message": "Now displayed in English(en_us), MCDR Configuration language {}"
        }
    }
}

psi = None



class AsyncLocker:
    def __init__(self):
        self.event = asyncio.Event()

    async def set_context(self, src: CommandSource, ctx: CommandContext):
        """
        FOR DEBUG ONLY.
        """
        language = ctx['language']
        if self.event.is_set():
            self.event.clear()
        src.reply(f"Lanugage context set to {language}.")
        with RTextMCDRTranslation.language_context(language):
            await self.event.wait()
        src.reply("Lanugage context restored to the original one.")

    async def release_context(self, *args, **kwargs):
        self.event.set()


async def on_unload(server: PluginServerInterface):
    if not locker.event.is_set():
        await locker.release_context()

    

async def say_sth_async(server: PluginServerInterface):
    """
    async-task-safe test
    """
    server.say(server.rtr('test_context.test_message', server.get_mcdr_language()))


def say_sth_sync(server: PluginServerInterface):
    """
    thread-safe test
    """
    server.say(server.rtr('test_context.test_message', server.get_mcdr_language()))


locker = AsyncLocker()


def on_load(server: PluginServerInterface, old_version):
    global psi
    psi = server
    server.logger.info("Test Context plugin loaded.")
    for lang, trans in TRANSLATION.items():
        server.register_translation(lang, trans)
    root_node = Literal("!!test_context")
    root_node.then(
        Literal("reload").runs(lambda: server.reload_plugin(server.get_self_metadata().id))
    )
    root_node.then(
        Literal("set").then(
            QuotableText('language').runs(
                lambda src, ctx: server.schedule_task(locker.set_context(src, ctx))
            )
        )
    )
    root_node.then(Literal("release").runs(lambda src, ctx: server.schedule_task(locker.release_context(src, ctx))))
    root_node.then(Literal("say_async").runs(lambda: server.schedule_task(say_sth_async(server))))
    root_node.then(Literal("say_sync").runs(lambda: say_sth_sync(server)))
    server.register_command(root_node)
