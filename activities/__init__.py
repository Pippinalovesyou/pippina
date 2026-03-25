# activities/__init__.py
# Central registry of activity functions (Pippina edition)

from activities.nap import run as nap

from activities.leave_love_note import run as leave_love_note
from activities.moon_message import run as moon_message
from activities.memory_jar import run as memory_jar

from activities.post_a_tweet import run as post_a_tweet
# If you prefer the image version, comment the line above and uncomment below:
# from activities.post_a_tweet_with_image import run as post_a_tweet

activity_functions = {
    "nap": nap,
    "leave_love_note": leave_love_note,
    "moon_message": moon_message,
    "memory_jar": memory_jar,
    "post_a_tweet": post_a_tweet,
}
