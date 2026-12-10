import sys
sys.path.insert(0, "/app")
try:
    from routers import pii_scan
    print("Import OK", flush=True)
    print("Routes:", [r.path for r in pii_scan.router.routes if hasattr(r, 'path')], flush=True)
except Exception as e:
    print(f"Import FAILED: {type(e).__name__}: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.stdout.flush()
