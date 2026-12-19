"""Auto-discovers and loads every cog file under cogs/<category>/."""
from __future__ import annotations

import importlib
import pkgutil

import cogs as cogs_package


def discover_extensions() -> list[str]:
    names: list[str] = []
    for category in pkgutil.iter_modules(cogs_package.__path__):
        if not category.ispkg:
            continue
        pkg = importlib.import_module(f"cogs.{category.name}")
        for module in pkgutil.iter_modules(pkg.__path__):
            # Only real cog files; stray copies (giveaway-cog.py etc.)
            # would load the same cog twice and crash startup.
            if not module.ispkg and module.name in ("cog", "emoji"):
                names.append(f"cogs.{category.name}.{module.name}")
    return sorted(names)


async def load_all(bot) -> list[str]:
    loaded = []
    for ext in discover_extensions():
        await bot.load_extension(ext)
        loaded.append(ext)
    return loaded
