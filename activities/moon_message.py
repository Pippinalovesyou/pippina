import os, json, random
from openai import AsyncOpenAI

async def run(state, memory):
    client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    with open("config/pippina_persona.txt", "r", encoding="utf-8") as f:
        persona = f.read().strip()
    with open("config/pippina_themes.json", "r", encoding="utf-8") as f:
        themes = json.load(f)

    setting = "moonlit mushroom forest"
    character = random.choice(themes["supporting_characters"])
    emotion = random.choice(themes["emotions"])

    system_prompt = f"""{persona}

Task:
Write a micro-story (4–6 sentences) where Pippina asks the moon about Pippin.
- Setting: {setting}
- Supporting character: {character}
- Emotion: {emotion}
- Wholesome, magical, romantic
- No hashtags, no AI talk
- End with a hopeful final line (optionally including "@pippinlovesyou" once).
Return ONLY the story.
"""

    completion = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role":"system","content":system_prompt}],
        max_tokens=220,
        temperature=1.0
    )

    text = completion.choices[0].message.content.strip()
    await memory.store_memory(content=text, activity="moon_message", source="activity")
    return text
