import time
import asyncio

from framework.memory import Memory
from activities.post_a_tweet import run as post_a_tweet_run

# 1 hour
INTERVAL_SECONDS = 60 * 60


async def run_once():
    memory = Memory()
    await post_a_tweet_run(state=None, memory=memory)


def main():
    while True:
        try:
            asyncio.run(run_once())
        except Exception as e:
            print("[auto] error:", e)

        print("[auto] sleeping 1 hour...")
        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
