import os
import json
import asyncio
import random
import base64
from io import BytesIO
from datetime import datetime

import requests
from openai import AsyncOpenAI, OpenAI
from requests_oauthlib import OAuth1Session
from PIL import Image, ImageFilter, ImageOps

ENABLE_TWITTER_POSTING = True

# ===== TAGGING =====
PIPPIN_TAG = "@pippinlovesyou"
YOHEI_TAG = "@yoheinakajima"

# Always tag Pippin. Add Yohei 35% of the time.
YOHEI_TAG_RATE = 0.35

# Sometimes include Pippin in the image if you have assets/pippin_ref.png
PIPPIN_APPEAR_RATE = 0.30

PIPPINA_REF_PATH = "static/characters/pippina.png"
PIPPIN_REF_PATH = os.getenv("PIPPIN_REF_PATH", "assets/pippin_ref.png").strip()

META_PATH = "assets/_last_image_meta.json"

# ===== TELEGRAM =====
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

# ===== BIGGER VARIATION (MORE LIKE PIPPIN) =====
SCENES = [
    "vast rainbow fantasy valley with glowing waterfalls",
    "giant rainbow bridge floating across pastel clouds",
    "iridescent crystal canyon reflecting pink sunlight",
    "cotton candy cloud kingdom with floating castles",
    "golden sunrise over glittering unicorn meadow",
    "aurora rainbow sky over glowing dream forest",
    "floating islands connected by rainbow light streams",
    "sparkling pastel ocean with prism reflections",
    "soft galaxy sky with shooting stars and nebula mist",
    "enchanted flower field with rainbow pollen sparkles",
    "rainbow waterfall pouring into a glowing lagoon",
    "magical twilight sky with layered rainbow clouds",
    "soft surreal sky with pastel lightning ribbons",
    "dreamy prismatic desert with glowing sand dunes",
    "mystical unicorn forest with rainbow fireflies",
    "floating rainbow staircase into glowing heavens",
    "mirror lake reflecting a pink-purple aurora sky",
    "heavenly sky garden above a rainbow ocean",
    "pastel candy city skyline made of clouds",
    "sparkly stardust dunes under a rainbow moon",
    "misty lavender forest with glowing mushrooms",
    "pink storm clouds with soft rainbow rays",
    "dreamy watercolor sky with floating petals",
    "glowing nebula clouds in rose and teal",
    "sunbeams through rainbow fog over calm sea",
    "crystal rainbow cave with glowing walls",
    "infinite pastel horizon with floating light orbs",
    "celestial unicorn meadow under cosmic sky",
    "cotton-candy mountains under aurora ribbons",
    "floating pastel temple above rainbow ocean",
]

ART_STYLES = [
    "dreamy painterly fantasy illustration",
    "soft watercolor storybook style",
    "high-detail digital painting with cinematic lighting",
    "whimsical children’s book illustration",
    "soft fantasy matte painting",
    "pastel vaporwave dreamscape",
    "fairy tale oil painting",
    "surreal luminous concept art",
    "storybook illustration with textured brush strokes",
    "ethereal celestial fantasy art",
    "hyper-detailed magical realism painting",
]

PALETTES = [
    "soft pastel rainbow gradients with glowing highlights",
    "pink, peach, gold and lavender sunset tones",
    "mint, sky blue, lilac and warm sunlight",
    "neon rainbow glow with soft diffused edges",
    "golden hour oranges with pink clouds and teal shadows",
    "iridescent pearl tones with prism reflections",
    "lavender, rose, aqua and shimmering white",
    "pastel galaxy blend with starlight glow",
    "warm fairy gold mixed with cotton candy pink",
    "dreamy rainbow shimmer with cinematic depth",
    "soft rose and sky gradient with glowing light rays",
    "violet and teal aurora fusion",
    "rainbow prism lighting with ethereal haze",
]

COMPOSITIONS = [
    "wide cinematic landscape with massive sky dominance",
    "center vanishing point with glowing road into horizon",
    "low angle with towering rainbow sky",
    "high angle looking down into glowing valley",
    "soft foreground bokeh flowers framing the scene",
    "ultra wide panoramic fantasy vista",
    "dramatic sky taking 70 percent of the frame",
    "foreground sparkles leading into deep distance",
    "sunbeams breaking through layered clouds",
    "floating elements crossing the foreground",
    "soft vignette lighting focus on center",
]


class TwitterError(Exception):
    pass


def _ts():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _read_meta():
    try:
        with open(META_PATH, "r") as f:
            return json.load(f)
    except Exception:
        return {}


def _write_meta(meta):
    os.makedirs(os.path.dirname(META_PATH), exist_ok=True)
    with open(META_PATH, "w") as f:
        json.dump(meta, f)


def _oauth():
    api_key = os.getenv("TWITTER_API_KEY")
    api_secret = os.getenv("TWITTER_API_KEY_SECRET")
    access_token = os.getenv("TWITTER_ACCESS_TOKEN")
    access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")

    if not all([api_key, api_secret, access_token, access_token_secret]):
        raise TwitterError("Missing required Twitter credentials (check .env)")

    return OAuth1Session(
        client_key=api_key,
        client_secret=api_secret,
        resource_owner_key=access_token,
        resource_owner_secret=access_token_secret,
    )


def upload_media(img_bytes: bytes) -> str:
    oauth = _oauth()
    files = {"media": ("pippina.png", img_bytes, "image/png")}
    r = oauth.post("https://upload.twitter.com/1.1/media/upload.json", files=files)
    if r.status_code != 200:
        raise TwitterError(f"Media upload failed: {r.status_code} {r.text}")
    return r.json()["media_id_string"]


def post_tweet(text: str, media_id: str | None = None):
    oauth = _oauth()
    payload = {"text": text}
    if media_id:
        payload["media"] = {"media_ids": [media_id]}
    r = oauth.post("https://api.twitter.com/2/tweets", json=payload)
    if r.status_code != 201:
        raise TwitterError(f"Tweet failed: {r.status_code} {r.text}")
    return r.json()


def tg_notify_and_pin(message: str):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[tg] Missing TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID, skipping.")
        return

    try:
        send_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        r = requests.post(
            send_url,
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": message,
                "disable_web_page_preview": False,
            },
            timeout=20,
        )
        data = r.json() if r.text else {}
        print(f"[tg] send status={r.status_code} resp={data}")

        if r.status_code != 200 or not data.get("ok"):
            print("[tg] send failed — check bot admin/permissions/group id")
            return

        msg_id = data["result"]["message_id"]
        pin_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/pinChatMessage"
        pin_r = requests.post(
            pin_url,
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "message_id": msg_id,
                "disable_notification": False,
            },
            timeout=20,
        )
        pin_data = pin_r.json() if pin_r.text else {}
        print(f"[tg] pin status={pin_r.status_code} resp={pin_data}")

    except Exception as e:
        print("[tg] exception:", e)


# ============================
# IMAGE HELPERS
# ============================

def _color_close(a, b, tol=18):
    return all(abs(int(a[i]) - int(b[i])) <= tol for i in range(3))


def remove_box_background(img: Image.Image) -> Image.Image:
    img = img.convert("RGBA")
    px = img.load()
    w, h = img.size

    alpha = img.split()[-1]
    if alpha.getextrema()[0] < 255:
        return img

    corners = [
        px[2, 2][:3],
        px[w - 3, 2][:3],
        px[2, h - 3][:3],
        px[w - 3, h - 3][:3],
    ]
    bg = corners[0]
    if not all(_color_close(c, bg) for c in corners[1:]):
        return img

    new = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    npix = new.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if _color_close((r, g, b), bg, tol=22):
                npix[x, y] = (0, 0, 0, 0)
            else:
                npix[x, y] = (r, g, b, 255)
    return new


def silhouette_shadow(sprite_rgba: Image.Image, blur=10, opacity=120) -> Image.Image:
    sprite = sprite_rgba.convert("RGBA")
    a = sprite.split()[-1]
    shadow = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    shadow.putalpha(a)

    _, _, _, sa = shadow.split()
    alpha = ImageOps.autocontrast(sa).point(lambda p: int(p * (opacity / 255)))
    shadow = Image.merge(
        "RGBA",
        (Image.new("L", shadow.size, 0),
         Image.new("L", shadow.size, 0),
         Image.new("L", shadow.size, 0),
         alpha),
    )
    return shadow.filter(ImageFilter.GaussianBlur(blur))


def open_ref(path: str) -> Image.Image:
    img = Image.open(path)
    if getattr(img, "is_animated", False):
        img.seek(0)
    img = img.convert("RGBA")
    return remove_box_background(img)


def rects_intersect(a, b, pad=25):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ax1 -= pad; ay1 -= pad; ax2 += pad; ay2 += pad
    bx1 -= pad; by1 -= pad; bx2 += pad; by2 += pad
    return not (ax2 < bx1 or bx2 < ax1 or ay2 < by1 or by2 < ay1)


def place_sprite(bg: Image.Image, sprite: Image.Image, min_y=140, max_tries=60, avoid_rect=None):
    W, H = bg.size

    for _ in range(max_tries):
        scale = random.uniform(0.22, 0.42)
        w = int(W * scale)
        h = int(sprite.height * (w / max(1, sprite.width)))
        spr = sprite.resize((w, h), Image.LANCZOS)
        spr = spr.rotate(random.uniform(-8, 8), expand=True)

        x = random.randint(40, max(41, W - spr.width - 40))
        y = random.randint(min_y, max(min_y + 1, H - spr.height - 40))

        rect = (x, y, x + spr.width, y + spr.height)
        if avoid_rect and rects_intersect(rect, avoid_rect, pad=35):
            continue

        sh = silhouette_shadow(spr, blur=10, opacity=110)
        bg.alpha_composite(sh, (x + 10, y + 14))
        bg.alpha_composite(spr, (x, y))
        return rect

    x = (W - sprite.width) // 2
    y = (H - sprite.height) // 2
    bg.alpha_composite(sprite, (x, y))
    return (x, y, x + sprite.width, y + sprite.height)


def pick_bg_combo() -> dict:
    meta = _read_meta()
    last_key = meta.get("last_bg_key")

    for _ in range(30):
        scene = random.choice(SCENES)
        style = random.choice(ART_STYLES)
        palette = random.choice(PALETTES)
        comp = random.choice(COMPOSITIONS)
        key = f"{scene}|{style}|{palette}|{comp}"
        if key != last_key:
            meta["last_bg_key"] = key
            _write_meta(meta)
            return {"scene": scene, "style": style, "palette": palette, "comp": comp}

    return {
        "scene": random.choice(SCENES),
        "style": random.choice(ART_STYLES),
        "palette": random.choice(PALETTES),
        "comp": random.choice(COMPOSITIONS),
    }


def generate_background(tweet_text: str) -> bytes:
    client = OpenAI()
    combo = pick_bg_combo()

    prompt = f"""
Create a UNIQUE image in a whimsical “wobbly unicorn world”.

BACKGROUND ONLY (no characters, no text, no logos, no frames, no borders).
Scene: {combo['scene']}
Art style: {combo['style']}
Color palette: {combo['palette']}
Composition: {combo['comp']}

Mood inspired by: {tweet_text}

Important:
- Do NOT include any character silhouettes
- No square overlays, no borders, no frames
- High detail, lots of depth, cinematic lighting
""".strip()

    res = client.images.generate(
        model="gpt-image-1",
        prompt=prompt,
        size="1024x1024",
    )
    return base64.b64decode(res.data[0].b64_json)


def compose_image(bg_bytes: bytes) -> bytes:
    bg = Image.open(BytesIO(bg_bytes)).convert("RGBA")

    pippina = open_ref(PIPPINA_REF_PATH)
    pippina_rect = place_sprite(bg, pippina, min_y=200)

    if random.random() < PIPPIN_APPEAR_RATE and os.path.exists(PIPPIN_REF_PATH):
        pippin = open_ref(PIPPIN_REF_PATH)
        _ = place_sprite(bg, pippin, min_y=200, avoid_rect=pippina_rect)

    out = BytesIO()
    bg.convert("RGB").save(out, format="PNG")
    return out.getvalue()


# ============================
# TWEET TEXT (NO BRANDING)
# ============================

def build_tags_block() -> str:
    if random.random() < YOHEI_TAG_RATE:
        return f"{PIPPIN_TAG}\n{YOHEI_TAG}"
    return PIPPIN_TAG


def apply_tags_only(poetic: str) -> str:
    tags = build_tags_block()
    tweet = f"{poetic}\n\n{tags}".strip()
    return tweet[:280]


# ============================
# MAIN ACTIVITY
# ============================

async def run(state, memory):
    client = AsyncOpenAI()

    system_prompt = """
You are Pippina (she/her), Pippin’s girlfriend, in the same wobbly unicorn universe.

Write ONE tweet:
- Romantic, playful, and gently wise (smart like Pippin, but softer)
- About missing Pippin / loving him / little observations that remind you of him
- 1–2 sentences (or 2–3 short lines), ideally under 180 chars before tags
- 0–2 emojis from: 💕✨🌸☁️🌙🌊
- No hashtags
- Never mention AI/bots/APIs/automation
Return ONLY the tweet text (no quotes).
""".strip()

    completion = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "system", "content": system_prompt}],
        temperature=1.0,
        max_tokens=140,
    )

    poetic = completion.choices[0].message.content.strip()
    tweet_text = apply_tags_only(poetic)

    if ENABLE_TWITTER_POSTING:
        try:
            bg = generate_background(tweet_text)
            final_img = compose_image(bg)
            media_id = upload_media(final_img)
            resp = post_tweet(tweet_text, media_id)

            tweet_id = resp["data"]["id"]
            tweet_url = f"https://x.com/_pippina/status/{tweet_id}"

            print(f"[{_ts()}] Tweet posted: {tweet_id}")

            # Telegram notification on SUCCESS
            tg_notify_and_pin(f"New AGI Tweet Generated ✅\n{tweet_url}")

        except Exception as e:
            print(f"post_a_tweet error: {e}")
    else:
        print(tweet_text)

    await memory.store_memory(content=tweet_text, activity="post_tweet", source="activity")
    return tweet_text
