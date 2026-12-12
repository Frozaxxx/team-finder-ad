import hashlib
from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

from .constants import (
    AVATAR_BACKGROUND_COLORS, AVATAR_FONT, AVATAR_FONT_SIZE, AVATAR_SIZE, AVATAR_TEXT_COLOR,
)


def initials_avatar(name, email):
    color_index = hashlib.sha256(email.encode()).digest()[0] % len(AVATAR_BACKGROUND_COLORS)
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), AVATAR_BACKGROUND_COLORS[color_index])
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(settings.BASE_DIR / AVATAR_FONT), AVATAR_FONT_SIZE)
    letter = (name.strip()[:1] or email[:1] or "?").upper()
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    origin = ((AVATAR_SIZE - right - left) / 2, (AVATAR_SIZE - bottom - top) / 2)
    draw.text(origin, letter, font=font, fill=AVATAR_TEXT_COLOR)
    output = BytesIO()
    image.save(output, format="PNG")
    return ContentFile(output.getvalue(), name=f"{uuid4().hex}.png")
