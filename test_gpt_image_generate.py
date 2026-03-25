import base64
from openai import OpenAI

client = OpenAI()

res = client.images.generate(
    model="gpt-image-1",
    prompt="A cute pastel cartoon unicorn girl named Pippina under pink clouds, no text",
    size="1024x1024",
)
img = base64.b64decode(res.data[0].b64_json)
open("out.png", "wb").write(img)
print("Saved out.png")
