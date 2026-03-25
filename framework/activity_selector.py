import random
from datetime import datetime
from framework.activity_constraints import constraints

# ----------------------------------------------------
# PIPPINA LOVE MODE + IMAGE TWEETS
# We keep ONLY: love activities + image tweet + nap
# ----------------------------------------------------

IGNORED_ACTIVITIES = [
    "template_activity",
    "memory_summary",
    "draw",
    "read_twitter_mentions",
    "create_new_activity",
    "analyze_x_trends",
    "fetch_recent_stories",
    "take_a_walk",
    "play",
    "post_a_tweet",  # disable plain tweet (we use post_a_tweet_with_image)
]

async def get_ignored_activities(additional_ignored=None):
    ignored = set(IGNORED_ACTIVITIES)
    if additional_ignored:
        ignored.update(additional_ignored)
    return ignored

async def filter_activities(activity_functions, ignored_activities):
    return [act for act in activity_functions.keys() if act not in ignored_activities]

async def filter_by_constraints(activities, memory):
    filtered = []
    for activity in activities:
        if await is_activity_allowed(activity, memory):
            filtered.append(activity)
    return filtered

async def is_activity_allowed(activity, memory):
    constraint = constraints.get(activity, {})
    frequency_constraints = constraint.get("frequency", {})
    after_constraints = constraint.get("after", {})
    current_time = datetime.now()

    max_per_day = frequency_constraints.get("max_per_day")
    if max_per_day is not None:
        count = await memory.count_activity_occurrences(
            activity,
            since=current_time.replace(hour=0, minute=0, second=0, microsecond=0),
        )
        if count >= max_per_day:
            return False

    for related_activity, min_interval in after_constraints.items():
        last_time = await memory.get_last_activity_time(related_activity)
        if last_time is None:
            continue
        elapsed_time = (current_time - last_time).total_seconds()
        if elapsed_time < min_interval:
            return False

    return True

def calculate_probabilities(activities, state):
    base = 1.0 / len(activities)
    probabilities = [base] * len(activities)

    for i, activity in enumerate(activities):
        if activity == "leave_love_note":
            probabilities[i] += 0.15
        elif activity == "moon_message":
            probabilities[i] += 0.15
        elif activity == "memory_jar":
            probabilities[i] += 0.15
        elif activity == "post_a_tweet_with_image":
            probabilities[i] += 0.30  # prefer image tweets
        elif activity == "nap":
            probabilities[i] += 0.05

    total = sum(probabilities)
    return [p / total for p in probabilities]

def select_random_activity(activities, probabilities):
    return random.choices(activities, probabilities)[0]

async def select_activity(state, activity_functions, memory, additional_ignored_activities=None):
    ignored = await get_ignored_activities(additional_ignored_activities)
    available = await filter_activities(activity_functions, ignored)
    if not available:
        raise ValueError("No activities available after applying ignore list")

    filtered = await filter_by_constraints(available, memory)
    if not filtered:
        raise ValueError("No activities available after applying constraints")

    probs = calculate_probabilities(filtered, state)
    return select_random_activity(filtered, probs)
