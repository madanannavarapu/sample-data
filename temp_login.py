import json, urllib.request, sys

# Login and get token
data = json.dumps({"email": "bell-test-1786794962@test.com", "password": "Test@12345678"}).encode()
req = urllib.request.Request("https://niadat.com/api/auth/login", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req)
result = json.loads(resp.read())
token = result.get("access_token", "")

if not token:
    print("Login failed:", result, file=sys.stderr)
    sys.exit(1)

with open("/tmp/token.txt", "w") as f:
    f.write(token)

print("Token saved:", token[:20] + "...")
