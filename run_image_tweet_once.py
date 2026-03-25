import asyncio
from framework.memory import Memory
from activities.post_a_tweet import run

async def main():
    memory = Memory()
    out = await run(state=None, memory=memory)
    print(out)

asyncio.run(main())
