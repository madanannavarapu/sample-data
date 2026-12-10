import json, urllib.request, sys

data = json.dumps({"email": "bell-test-1786794962@test.com", "password": "Test@12345678"}).encode()
req = urllib.request.Request("http://localhost:8000/auth/login", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req)
result = json.loads(resp.read())
token = result.get("access_token", "")
if not token:
    print("Login failed:", result)
    sys.exit(1)
print("Token OK:", token[:20] + "...")

shop_domain = "bell-test-1786794962.myshopify.com"
org_id = "bac514e3-59da-4009-8c21-3f2d6e7df97f"
url = f"http://localhost:8000/pii/scan/shopify?org_id={org_id}&shop_domain={shop_domain}"
req2 = urllib.request.Request(url, data=b"", method="POST", headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
try:
    resp2 = urllib.request.urlopen(req2)
    result2 = json.loads(resp2.read())
    print(json.dumps(result2, indent=2))
except Exception as e:
    print(f"Error: {e}")
    if hasattr(e, 'read'):
        print(e.read().decode())
    import traceback; traceback.print_exc()
