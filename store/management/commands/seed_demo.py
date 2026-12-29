import random
from decimal import Decimal
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont

from store.models import Game, Platform

PLATFORMS = ["PC", "PlayStation 5", "Xbox Series X", "Nintendo Switch"]

# (title, platform, price, original_price, condition, quantity, description)
GAMES = [
    ("Star Voyager", "PC", "39.99", "49.99", "new", 12, "Explore a procedurally generated galaxy and trade your way to a fleet."),
    ("Dungeon Quest", "Xbox Series X", "29.99", None, "used", 3, "A classic party-based crawler with hundreds of handcrafted floors."),
    ("Neon Racer", "PlayStation 5", "59.99", "69.99", "new", 20, "Arcade racing through rain-soaked cities at 300 km/h."),
    ("Pixel Farm", "Nintendo Switch", "24.99", None, "new", 15, "Grow crops, raise animals and befriend the village."),
    ("Mystic Isles", "Nintendo Switch", "44.99", "54.99", "new", 8, "A relaxed island adventure full of puzzles and secrets."),
    ("Iron Frontier", "PC", "34.99", None, "used", 2, "Real-time strategy set on a harsh mining colony."),
    ("Shadow Courier", "PlayStation 5", "49.99", "59.99", "used", 4, "Stealth delivery missions across a sprawling night city."),
    ("Cosmic Chess", "PC", "9.99", None, "new", 50, "Chess with gravity wells, portals and a cosmic soundtrack."),
    ("Blade of Dawn", "Xbox Series X", "54.99", None, "new", 10, "Action RPG with fast, duel-focused combat."),
    ("Ocean Drifter", "Nintendo Switch", "19.99", "29.99", "used", 5, "Sail, fish and chart an endless ocean at your own pace."),
]


def _wrap(draw, text, font, max_width):
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and draw.textlength(candidate, font=font) > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    lines.append(line)
    return lines


def _draw_title(img, title):
    """Write the title on a dark band at the bottom so it stays readable on any gradient."""
    w, h = img.size
    font = ImageFont.load_default(size=64)
    draw = ImageDraw.Draw(img, "RGBA")
    lines = _wrap(draw, title, font, w - 80)
    line_h = 76
    band_h = len(lines) * line_h + 50
    draw.rectangle([0, h - band_h, w, h], fill=(0, 0, 0, 170))
    y = h - band_h + 25
    for line in lines:
        draw.text((40, y), line, font=font, fill=(255, 255, 255))
        y += line_h


def make_cover(title, seed):
    """Draw an abstract gradient cover with some shapes; no copyrighted material."""
    rng = random.Random(seed)
    w, h = 600, 800
    c1 = tuple(rng.randint(20, 120) for _ in range(3))
    c2 = tuple(rng.randint(120, 255) for _ in range(3))
    img = Image.new("RGB", (w, h))
    px = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        px.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(c1, c2)))
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for _ in range(8):
        x, y, r = rng.randint(0, w), rng.randint(0, h), rng.randint(40, 200)
        color = tuple(rng.randint(0, 255) for _ in range(3)) + (rng.randint(40, 110),)
        od.ellipse([x - r, y - r, x + r, y + r], fill=color)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    _draw_title(img, title)
    buf = BytesIO()
    img.save(buf, "JPEG", quality=85)
    return ContentFile(buf.getvalue())


class Command(BaseCommand):
    help = "Load demo platforms and games with invented titles and generated covers."

    def add_arguments(self, parser):
        parser.add_argument(
            "--refresh-covers",
            action="store_true",
            help="Redraw the cover files of existing demo games in place (database untouched).",
        )

    def handle(self, *args, **options):
        platforms = {n: Platform.objects.get_or_create(name=n)[0] for n in PLATFORMS}
        created = 0
        for i, (title, plat, price, orig, cond, qty, desc) in enumerate(GAMES):
            game, was_created = Game.objects.get_or_create(
                title=title,
                platform=platforms[plat],
                defaults={
                    "price": Decimal(price),
                    "original_price": Decimal(orig) if orig else None,
                    "condition": cond,
                    "quantity": qty,
                    "description": desc,
                },
            )
            if was_created:
                created += 1
            if not game.image:
                game.image.save(f"demo-{i + 1}.jpg", make_cover(title, i), save=True)
            elif options["refresh_covers"]:
                storage, name = game.image.storage, game.image.name
                storage.delete(name)
                storage.save(name, make_cover(title, i))
        self.stdout.write(self.style.SUCCESS(f"Demo data ready ({created} new games)."))
