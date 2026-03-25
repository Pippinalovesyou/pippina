import os, json, random
from openai import AsyncOpenAI

async def run(state, memory):
    client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    with open("config/pippina_persona.txt", "r", encoding="utf-8") as f:
        persona = f.read().strip()
    with open("config/pippina_themes.json", "r", encoding="utf-8") as f:
        themes = json.load(f)

    motif = random.choice(themes["love_motifs"])
    setting = random.choice(themes["settings"])
    emotion = random.choice(themes["emotions"])

    system_prompt = f"""{persona}

Task:
Write a tiny love note from Pippina to Pippin.
- Setting: {setting}
- Motif: {motif}
- Emotion: {emotion}
- 1–3 short lines
- 0–2 emojis only (💕✨🦄🌸☁️🌙🌊)
- Optional: include "@pippinlovesyou" in ONE line, only if it feels natural.
Return ONLY the note text.
"""

    completion = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role":"system","content":system_prompt}],
        max_tokens=120,
        temperature=1.0
    )

    text = completion.choices[0].message.content.strip()
    await memory.store_memory(content=text, activity="leave_love_note", source="activity")
    return text
