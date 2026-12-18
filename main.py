"""Fery0zoon™ — user-install + guild-install Discord app.

Run:  python main.py   (set DISCORD_TOKEN etc. in .env first)
"""
from __future__ import annotations

import asyncio
import itertools
import logging
import time

import discord
from discord.ext import commands, tasks

from config import settings
from core import utils
from core.db import Database
from handler import load_all

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("fery0zoon")


def prefix_for(bot, message: discord.Message):
    prefix = settings.prefix
    if message.guild:
        prefix = bot.db.guild_prefix(message.guild.id, settings.prefix)
    return commands.when_mentioned_or(prefix)(bot, message)


class FeryBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix=prefix_for, intents=intents, help_command=None,
                         activity=discord.Game(name=f"{settings.bot_name} | /help"))
        self.db = Database(settings.data_dir)
        self.started_at = time.time()
        self.status_cycle = itertools.cycle(settings.status_texts or [f"{settings.bot_name} | /help"])

    async def setup_hook(self):
        loaded = await load_all(self)
        log.info("Loaded %d cog files, %d commands", len(loaded), utils.total_commands(self))
        if settings.sync_on_start:
            synced = await self.tree.sync()
            log.info("Synced %d top-level slash commands (all subcommands are inside their groups)", len(synced))
        self.rotate_status.start()

    @tasks.loop(minutes=5)
    async def rotate_status(self):
        try:
            await self.change_presence(activity=discord.Game(name=next(self.status_cycle)))
        except Exception:
            pass

    @rotate_status.before_loop
    async def _before_status(self):
        await self.wait_until_ready()

    async def on_ready(self):
        log.info("Logged in as %s (%s)", self.user, self.user.id if self.user else "?")

    async def on_command_error(self, ctx: commands.Context, error: Exception):
        if isinstance(error, commands.CommandNotFound):
            return
        if isinstance(error, commands.CommandOnCooldown):
            await utils.error(ctx, f"Slow down, try again in {error.retry_after:.1f}s.")
        elif isinstance(error, (commands.MissingRequiredArgument, commands.BadArgument)):
            await utils.error(ctx, f"Usage: `{settings.prefix}{ctx.command.qualified_name}` "
                                   f"— check `/help` for this category.")
        elif isinstance(error, commands.CheckFailure):
            await utils.error(ctx, "You can't use this command here.")
        elif isinstance(error, commands.HybridCommandError):
            await self.on_command_error(ctx, error.original)
        else:
            log.exception("Command error in %s", ctx.command, exc_info=error)
            await utils.error(ctx, "Something went wrong running that command.")

    async def on_app_command_error(self, interaction: discord.Interaction, error: Exception):
        original = getattr(error, "original", error)
        if isinstance(original, commands.CommandOnCooldown):
            message = f"Slow down, try again in {original.retry_after:.1f}s."
        elif isinstance(original, (commands.MissingRequiredArgument, commands.BadArgument)):
            message = "Check the command options and try again — see /help."
        elif isinstance(original, commands.CheckFailure):
            message = "You can't use this command here."
        else:
            log.exception("Slash command error", exc_info=error)
            message = "Something went wrong running that command."
        try:
            if interaction.response.is_done():
                await interaction.followup.send(message, ephemeral=True)
            else:
                await interaction.response.send_message(message, ephemeral=True)
        except Exception:
            pass


def build_bot() -> FeryBot:
    bot = FeryBot()

    @bot.check
    async def blacklist_check(ctx: commands.Context) -> bool:
        if utils.is_owner(bot, ctx.author.id):
            return True
        if bot.db.is_blacklisted(ctx.author.id):
            await utils.error(ctx, "You are blacklisted from using this bot.")
            return False
        return True

    async def interaction_check(interaction: discord.Interaction) -> bool:
        if utils.is_owner(bot, interaction.user.id):
            return True
        if bot.db.is_blacklisted(interaction.user.id):
            try:
                await interaction.response.send_message(
                    "You are blacklisted from using this bot.", ephemeral=True)
            except Exception:
                pass
            return False
        return True

    bot.tree.interaction_check = interaction_check
    return bot


async def amain():
    if not settings.token:
        raise SystemExit("DISCORD_TOKEN is missing. Copy .env.example to .env and fill it in.")
    bot = build_bot()
    async with bot:
        await bot.start(settings.token)


if __name__ == "__main__":
    asyncio.run(amain())
