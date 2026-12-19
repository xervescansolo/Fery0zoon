"""Help menu embed + category select + link buttons."""
from __future__ import annotations

import discord
from discord.ext import commands

from config import settings
from core import utils


def help_embed(bot, user_id: int) -> discord.Embed:
    reg = utils.registry(bot)
    total = sum(len(v) for v in reg.values())
    dot = utils.emoji_for("dot", "•")
    lines = [
        "A Discord app focused on productivity.",
        "Select a category to view commands.",
        "",
        f"{dot} Version: `{settings.version}`",
        f"{dot} Total Commands: `{total}`",
        "",
        f"{utils.emoji_for('category', '📂')} **__Modules__**",
    ]
    for category in utils.CATEGORIES:
        lines.append(f"> {utils.category_emoji(category)} **{category}**")
    embed = utils.make_embed(bot, user_id, f"{settings.bot_name} Help Menu", "\n".join(lines))
    return embed


def category_embed(bot, user_id: int, category: str) -> discord.Embed:
    reg = utils.registry(bot)
    cmds = reg.get(category, [])
    lines = []
    for cmd in cmds:
        desc = (cmd.description or "").strip()
        lines.append(f"`/{cmd.qualified_name}` — {desc}" if desc else f"`/{cmd.qualified_name}`")
    text = "\n".join(lines) or "No commands in this category yet."
    if len(text) > 4000:
        text = text[:3990] + "\n…"
    title = f"{utils.category_emoji(category)} {category}"
    return utils.make_embed(bot, user_id, title, text)


class HelpView(discord.ui.View):
    def __init__(self, bot, author_id: int):
        super().__init__(timeout=300)
        self.bot = bot
        self.author_id = author_id
        options = [
            discord.SelectOption(label=c, value=c,
                                 emoji=None, description=f"{len(utils.registry(bot).get(c, []))} commands")
            for c in utils.CATEGORIES
        ]
        select = discord.ui.Select(placeholder="Select a category...", options=options[:25])
        select.callback = self._on_select
        self.add_item(select)
        if settings.support_server_url:
            self.add_item(discord.ui.Button(label="Support Server", style=discord.ButtonStyle.link,
                                            url=settings.support_server_url))
        if settings.install_url:
            self.add_item(discord.ui.Button(label="Install App", style=discord.ButtonStyle.link,
                                            url=settings.install_url))

    async def _on_select(self, interaction: discord.Interaction):
        category = interaction.data["values"][0]
        await interaction.response.edit_message(
            view=utils.embed_to_layout([category_embed(self.bot, interaction.user.id, category)], view=self))


async def send_help(ctx: commands.Context):
    await utils.reply(ctx, embed=help_embed(ctx.bot, ctx.author.id),
                      view=HelpView(ctx.bot, ctx.author.id))


async def send_category(ctx: commands.Context, category: str):
    await utils.reply(ctx, embed=category_embed(ctx.bot, ctx.author.id, category),
                      view=HelpView(ctx.bot, ctx.author.id))
