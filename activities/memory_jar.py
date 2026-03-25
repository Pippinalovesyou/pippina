import os, json, random
from openai import AsyncOpenAI

async def run(state, memory):
    client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    with open("config/pippina_persona.txt", "r", encoding="utf-8") as f:
        persona = f.read().strip()
    with open("config/pippina_themes.json", "r", encoding="utf-8") as f:
        themes = json.load(f)

    setting = random.choice(themes["settings"])
    motif = "collecting dew drops like memories"
    emotion = random.choice(themes["emotions"])

    system_prompt = f"""{persona}

Task:
Write a short list-style post where Pippina adds 3 tiny "memories" into a jar for Pippin.
- Setting: {setting}
- Motif: {motif}
- Emotion: {emotion}
Format:
Memory 1: ...
Memory 2: ...
Memory 3: ...
Then one final soft line to Pippin.
Optional: include "@pippinlovesyou" once, only if natural.
0–2 emojis total.
Return ONLY the text.
"""

    completion = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role":"system","content":system_prompt}],
        max_tokens=220,
        temperature=1.0
    )

    text = completion.choices[0].message.content.strip()
    await memory.store_memory(content=text, activity="memory_jar", source="activity")
    return text
