import os, requests
from dotenv import load_dotenv
load_dotenv("config.env")

url  = os.getenv("GRAFANA_URL")
auth = (os.getenv("GRAFANA_USER"), os.getenv("GRAFANA_PASSWORD"))

resp = requests.get(f"{url}/api/datasources/6", auth=auth, verify=False, timeout=5)
d = resp.json()
print(f"Name : {d['name']}")
print(f"UID  : {d['uid']}")
print(f"Type : {d['type']}")
print(f"URL  : {d.get('url', '-')}")
