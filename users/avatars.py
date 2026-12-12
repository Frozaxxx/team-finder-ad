import hashlib
from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

COLORS = ("#e6ddf1", "#d9e8e4", "#e7ebd8", "#f3e5da", "#dfe8f3")
FONT_PATH = settings.BASE_DIR / "static/fonts/Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"


def initials_avatar(name, email):
    color_index = hashlib.sha256(email.encode()).digest()[0] % len(COLORS)
    image = Image.new("RGB", (192, 192), COLORS[color_index])
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(FONT_PATH), 106)
    letter = (name.strip()[:1] or email[:1] or "?").upper()
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    origin = ((192 - right - left) / 2, (192 - bottom - top) / 2)
    draw.text(origin, letter, font=font, fill="#293340")
    output = BytesIO()
    image.save(output, format="PNG")
    return ContentFile(output.getvalue(), name=f"{uuid4().hex}.png")
