import asyncio
import signal
import sys
import time
from datetime import datetime

from framework.memory import Memory
from activities.post_a_tweet import run as post_a_tweet_run

INTERVAL_SECONDS = 60 * 60  # 60 minutes


running = True


def ts() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def stop_loop(signum, frame):
    global running
    print(f"\n[{ts()}] 🛑 Stop signal received. Shutting down gracefully...")
    running = False


signal.signal(signal.SIGINT, stop_loop)
signal.signal(signal.SIGTERM, stop_loop)


async def sleep_with_interrupt(total_seconds: int):
    # sleep in 1s chunks so Ctrl+C stops fast
    for _ in range(total_seconds):
        if not running:
            break
        await asyncio.sleep(1)


async def main():
    print(f"[{ts()}] 🌸 Pippina automation started (every {INTERVAL_SECONDS//60} mins)")
    memory = Memory()

    cycle = 0
    while running:
        cycle += 1
        print(f"[{ts()}] ✨ Cycle #{cycle}: generating + posting...")

        try:
            # This calls YOUR activities/post_a_tweet.py run()
            tweet_text = await post_a_tweet_run(state=None, memory=memory)
            print(f"[{ts()}] ✅ Done. Tweet content saved to memory.")
            if tweet_text:
                print(f"[{ts()}] 📝 Preview:\n{tweet_text}\n")
        except Exception as e:
            print(f"[{ts()}] ❌ Cycle error: {e}")

        if not running:
            break

        print(f"[{ts()}] ⏳ Sleeping {INTERVAL_SECONDS//60} minutes...")
        await sleep_with_interrupt(INTERVAL_SECONDS)

    print(f"[{ts()}] 👋 Automation stopped.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n[{ts()}] 🛑 KeyboardInterrupt — exiting.")
        sys.exit(0)
