from datetime import datetime, timezone
from typing import TYPE_CHECKING
from io import BytesIO
import textwrap

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageSequence

if TYPE_CHECKING:
    from carfigures.core.models import CarInstance, Event

CARD_CORNERS = ((42, 250), (1428, 992))
artwork_size = [b - a for a, b in zip(*CARD_CORNERS)]

CARD_WIDTH = 1500
CARD_HEIGHT = 2020

def draw_text_with_boundaries(
    draw, text, font, position, boundary_width, boundary_height,
    resize_text=True, wrap_text=False, centered_boundary=False,
    fill=(255, 255, 255, 255), stroke_width=1,
    stroke_fill=(0, 0, 0, 255), text_align="center",
    vertical_align="center",
    show_boundaries=False
):
    x, y = position

    # Adjust x if boundary needs centering
    if centered_boundary:
        x = (CARD_WIDTH - boundary_width) // 2

    # Wrap text if required
    lines = textwrap.wrap(text, width=int(boundary_width / (font.size / 2.5))) if wrap_text else [text]

    if show_boundaries:
        draw.rectangle([(x, y), (x + boundary_width, y + boundary_height)], outline="black", width=3)  # 🔥 Fix: Black boundary box

    # Resize text dynamically to fit boundaries
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        while resize_text and (w > boundary_width or h * len(lines) > boundary_height):
            font = ImageFont.truetype(font.path, font.size - 1)
            bbox = draw.textbbox((0, 0), line, font=font)
            w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]

    # Center text vertically if within boundaries
    if vertical_align == "center":
        y += (boundary_height - h * len(lines)) / 2
    elif vertical_align == "bottom":
        y += (boundary_height - h * len(lines))

    # Draw each line of text
    for i, line in enumerate(lines):
        line_bbox = draw.textbbox((0, 0), line, font=font)
        line_width = line_bbox[2] - line_bbox[0]

        # Adjust x-position based on alignment
        if text_align == "center":
            line_x = x + (boundary_width - line_width) / 2
        elif text_align == "right":
            line_x = x + (boundary_width - line_width)
        else:  # left alignment
            line_x = x

        draw.text(
            (line_x, y + i * h), line, font=font, fill=fill,
            stroke_width=stroke_width, stroke_fill=stroke_fill
        )

def draw_card(instance: "CarInstance") -> tuple[BytesIO, str]:
    car = instance.carfigure
    car_weight_color = (184, 59, 48, 255)

    if instance.exclusive_card:
        image_path = "." + instance.exclusive_card.image
        fonts = instance.exclusive_card.cachedFontsPack
    elif instance.event_card:
        image_path = "." + instance.event_card.card
        fonts = instance.event_card.cachedFontsPack
    else:
        image_path = "." + car.cached_album.image
        fonts = car.cached_album.cachedFontsPack

    frames = []
    with Image.open(image_path) as base_image, \
         Image.open("." + car.collectionPicture).convert("RGBA") as artwork:

        is_animated = getattr(base_image, "is_animated", False)
        duration = base_image.info.get("duration", 100)
        artwork_frame = ImageOps.fit(artwork, artwork_size)

        icon = None
        if car.cached_country:
            with Image.open("." + car.cached_country.image).convert("RGBA") as icon_img:
                icon = icon_img.copy()

        titlefont = ImageFont.truetype("." + fonts.title, 160)
        capacitynfont = ImageFont.truetype("." + fonts.capacityn, 90)
        capacitydfont = ImageFont.truetype("." + fonts.capacityd, 75)
        statsfont = ImageFont.truetype("." + fonts.stats, 81)
        creditsfont = ImageFont.truetype("." + fonts.credits, 55)

        for bg_frame in ImageSequence.Iterator(base_image):
            bg_rgba = bg_frame.convert("RGBA")
            frame = Image.new("RGBA", bg_rgba.size)

            frame.paste(artwork_frame, CARD_CORNERS[0], artwork_frame)
            frame.paste(bg_rgba, (0, 0), bg_rgba)

            draw = ImageDraw.Draw(frame)

            draw_text_with_boundaries(
                draw=draw,
                text=car.shortName or car.fullName,
                font=titlefont,
                position=(160, 910),
                boundary_width=1150,
                boundary_height=140,
                resize_text=True,
                wrap_text=False,
                text_align="center",
                vertical_align="center",
                fill=(255, 255, 255, 255),
                stroke_width=3,
                stroke_fill=(228, 227, 237, 255),
            )

            draw_text_with_boundaries(
                draw=draw,
                text=car.capacityName,
                font=capacitynfont,
                position=(185, 1100),
                boundary_width=1100,
                boundary_height=140,
                resize_text=True,
                wrap_text=True,
                text_align="center",
                vertical_align="center",
                fill=(230, 230, 230, 255),
                stroke_width=3,
                stroke_fill=(206, 201, 201, 255),
            )

            draw_text_with_boundaries(
                draw=draw,
                text=car.capacityDescription,
                font=capacitydfont,
                position=(185, 1240),
                boundary_width=1100,
                boundary_height=300,
                resize_text=True,
                wrap_text=True,
                text_align="center",
                vertical_align="top",
                fill=(200, 200, 200, 255),
                stroke_width=3,
                stroke_fill=(178, 173, 173, 255),
            )

            draw_text_with_boundaries(
                draw=draw,
                text=str(instance.weight),
                font=statsfont,
                position=(183, 1660),
                boundary_width=400,
                boundary_height=80,
                resize_text=True,
                wrap_text=False,
                fill=car_weight_color,
                text_align="center",
                vertical_align="center",
                stroke_width=3,
                stroke_fill=(162, 35, 47, 255),
            )

            draw_text_with_boundaries(
                draw=draw,
                text=str(instance.horsepower),
                font=statsfont,
                position=(885, 1660),
                boundary_width=400,
                boundary_height=80,
                resize_text=True,
                wrap_text=False,
                text_align="center",
                vertical_align="center",
                fill=(225, 164, 66, 255),
                stroke_width=3,
                stroke_fill=(210, 129, 55, 255),
            )

            draw_text_with_boundaries(
                draw=draw,
                text=f"Image Credits: {car.carCredits}",
                font=creditsfont,
                position=(160, 1815),
                boundary_width=1150,
                boundary_height=50,
                text_align="center",
                vertical_align="center",
                resize_text=True,
                wrap_text=False,
                fill=(11, 11, 11, 255),
                stroke_width=0,
                stroke_fill=(0, 0, 0, 255),
            )

            draw_text_with_boundaries(
                draw=draw,
                text="Bot Creator: El Laggron",
                font=creditsfont,
                position=(160, 1860),
                boundary_width=1150,
                boundary_height=40,
                text_align="center",
                vertical_align="center",
                resize_text=True,
                wrap_text=False,
                fill=(22, 22, 22, 255),
                stroke_width=0,
                stroke_fill=(0, 0, 0, 255),
            )

            if icon:
                icon_resized = ImageOps.fit(icon, (70, 70))
                frame.paste(icon_resized, (700, 1650), mask=icon_resized)

            frames.append(frame)

    buffer = BytesIO()
    if is_animated and len(frames) > 1:
        flattened_frames = []
        for f in frames:
            rgb_frame = Image.new("RGB", f.size, (0, 0, 0))
            rgb_frame.paste(f, mask=f.getchannel("A"))
            flattened_frames.append(rgb_frame.convert("P", dither=Image.FLOYDSTEINBERG, palette=Image.ADAPTIVE))

        flattened_frames[0].save(
            buffer,
            format="WEBP",
            save_all=True,
            append_images=flattened_frames[1:],
            loop=0,
            duration=duration,
            disposal=2,
        )
        filename = "card.webp"
    else:
        frames[0].save(buffer, format="PNG")
        filename = "card.png"

    buffer.seek(0)
    return buffer, filename

def draw_banner(event: "Event"):
    image = Image.open("." + event.banner)
    image = image.convert("RGBA")
    draw = ImageDraw.Draw(image)

    imageWidth, imageHeight = image.size
    fonts = event.cachedFontsPack

    # Dynamically Resize the text based on the banner size
    title_font = ImageFont.truetype(str("." + fonts.title), int(imageWidth * 0.03))
    description_font = ImageFont.truetype(str("." + fonts.capacityd), int(imageWidth * 0.025))
    status_font = ImageFont.truetype(str("." + fonts.capacityn), int(imageWidth * 0.02))
    credits_font = ImageFont.truetype(str("." + fonts.stats), int(imageWidth * 0.015))

    # Dynamically position the text
    title_position = (int(imageWidth * 0.015), int(imageHeight * 0.01))
    description_position = int(imageHeight * 0.15)
    status_position = (int(imageWidth * 0.01), int(imageHeight * 0.95))
    credits_position = (int(imageWidth * 0.99), int(imageHeight * 0.95))
    draw.text(
        title_position,
        event.name,
        font=title_font,
        fill=(255, 255, 255, 255),
        stroke_fill=(0, 0, 0, 255),
        stroke_width=2,
    )

    for i, line in enumerate(textwrap.wrap(event.description, width=100)):
        draw.text(
            (title_position[0], description_position + i * int(imageWidth * 0.025) * 2),
            line,
            font=description_font,
            fill=(255, 255, 255, 255),
            stroke_fill=(0, 0, 0, 255),
            stroke_width=2,
        )

    draw.text(
        status_position,
        "Event Status:",
        font=status_font,
        fill=(255, 255, 255, 255),
        stroke_fill=(0, 0, 0, 255),
        stroke_width=1,
    )
    eventstatus = "Live!" if event.endDate > datetime.now(timezone.utc) else "Ended!"
    draw.text(
        (status_position[0] + int(imageWidth * 0.12), status_position[1]),
        eventstatus,
        font=status_font,
        fill=(0, 255, 0, 255) if eventstatus == "Live!" else (255, 0, 0, 255),
        stroke_fill=(0, 0, 0, 255),
        stroke_width=1,
    )

    draw.text(
        credits_position,
        "Created by Array_YE",
        font=credits_font,
        fill=(255, 255, 255, 255),
        stroke_fill=(0, 0, 0, 255),
        stroke_width=2,
        anchor="ra",
    )

    return image
