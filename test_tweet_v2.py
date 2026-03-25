import os
import requests
from requests_oauthlib import OAuth1
from dotenv import load_dotenv

load_dotenv()

auth = OAuth1(
    os.environ["TWITTER_API_KEY"],
    os.environ["TWITTER_API_KEY_SECRET"],
    os.environ["TWITTER_ACCESS_TOKEN"],
    os.environ["TWITTER_ACCESS_TOKEN_SECRET"],
)

r = requests.post(
    "https://api.twitter.com/2/tweets",
    auth=auth,
    json={"text": "Test tweet from @_pippina via v2 ✅"},
    timeout=30,
)

print("Status:", r.status_code)
print(r.text)
