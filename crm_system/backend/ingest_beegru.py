"""Ingest rental listings from Beegru's public API into the CRM."""
import json, time, urllib.request, sys, re, urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import places
import brokerage
import availability
from sqlalchemy import select
from database import SessionLocal
from models import RentalListing, utcnow
from ingest_telegram import dedupe_key, classify

CITIES = {
    "Bangalore": "Bangalore,77.5946,12.9716",
}

PAGES = 3
for a in sys.argv[1:]:
    if a.startswith("--pages="):
        PAGES = int(a.split("=", 1)[1])


def fetch_card(pid):
    req = urllib.request.Request(
        "https://beegru.com/api/properties/cards/" + pid,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r).get("property_data", {})


def parse_card(pd, city):
    cb = pd.get("created_by", {}) or {}
    up = cb.get("user_id", {}) or {}
    bp = cb.get("business_profile_id", {}) or {}
    bp_phone = (bp.get("phone") or {}).get("phone_number")
    phone = up.get("phone") or bp_phone
    show = pd.get("show_contact_details", False)
    if not show:
        phone = None

    is_biz = cb.get("is_business_profile", False)
    posted_by = "broker" if is_biz else "owner"

    title = pd.get("title") or ""
    desc = pd.get("description") or ""
    text = f"{title} {desc}"

    kind, gender, furnishing = classify(text)

    bhk_min = (pd.get("bhk") or {}).get("min")
    bhk = f"{bhk_min}BHK" if bhk_min else None

    price = pd.get("price") or {}
    rent = price.get("min")
    if not rent:
        rent = None

    dep = (pd.get("security_deposit") or {}).get("min")
    deposit = dep if dep else None

    area = (pd.get("area") or {}).get("super_built_up_area", {}).get("min", {}).get("ft")
    area_sqft = int(area) if area else None

    locality = (pd.get("location") or {}).get("title")

    if is_biz:
        owner_name = bp.get("title") or ((up.get("first_name") or "") + " " + (up.get("last_name") or "")).strip()
    else:
        owner_name = ((up.get("first_name") or "") + " " + (up.get("last_name") or "")).strip() or None

    images = pd.get("images") or []
    image_url = images[0] if images else None

    slug = pd.get("slug")
    listing_url = f"https://beegru.com/en-IN/properties/{slug}" if slug else None

    prop_type = (pd.get("property_type") or [None])[0]

    _ca = pd.get("created_at")
    _posted = None
    if _ca:
        try:
            _posted = __import__("datetime").datetime.fromisoformat(_ca.replace("Z", "+00:00")).replace(tzinfo=None)
        except (ValueError, AttributeError):
            _posted = None

    return {
        "city": city.lower(),
        "locality": locality,
        "project": places.find_project(text, city.lower()),
        "brokerage": brokerage.find_brokerage(text),
        "available_from": availability.find_availability(text),
        "posted_at": _posted,  # from created_at
        "bhk": bhk,
        "rent": rent,
        "deposit": deposit,
        "area_sqft": area_sqft,
        "property_type": prop_type,
        "owner_name": owner_name,
        "owner_phone": phone,
        "posted_by": posted_by,
        "listing_type": kind,
        "gender_pref": gender,
        "furnishing": furnishing,
        "url": listing_url,
        "source_ref": pd.get("_id"),
        "raw_text": (desc or title)[:4000],
        "image_url": image_url,
    }


def main():
    from playwright.sync_api import sync_playwright

    stats = {"seen": 0, "new": 0, "updated": 0, "with_phone": 0, "skipped_no_rent": 0}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36")
        page = ctx.new_page()

        with SessionLocal() as db:
            for city, loc in CITIES.items():
                loc_enc = urllib.parse.quote(loc, safe="")
                print(f"\n=== {city} ===")
                city_new = 0

                captured = []

                def on_response(resp):
                    if "search-api" in resp.url:
                        try:
                            captured.append(resp.json())
                        except Exception:
                            pass

                page.on("response", on_response)
                url = f"https://beegru.com/en-IN/search/?search_type=properties&location={loc_enc}&transaction_type=rent&property_category=residential&property_type=Apartment&locale=en-IN"
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=30000)
                except Exception as e:
                    print(f"  goto err: {type(e).__name__}")
                page.wait_for_timeout(5000)
                for _ in range(PAGES):
                    page.mouse.wheel(0, 3000)
                    page.wait_for_timeout(2500)
                page.remove_listener("response", on_response)

                ids = []
                for resp in captured:
                    ids += resp.get("payload", {}).get("non_boosted", [])
                    ids += resp.get("payload", {}).get("boosted", [])
                ids = list(dict.fromkeys(ids))
                ids = ids[:PAGES * 12]
                print(f"  collected {len(ids)} unique ids from {len(captured)} pages")

                for pid in ids:
                    stats["seen"] += 1
                    try:
                        pd = fetch_card(pid)
                    except Exception as e:
                        print(f"    card err {pid}: {type(e).__name__}")
                        continue
                    f = parse_card(pd, city)
                    if f["rent"] is None and f["bhk"] is None:
                        stats["skipped_no_rent"] += 1
                        continue
                    if f["owner_phone"]:
                        stats["with_phone"] += 1

                    key = "b:" + str(f["source_ref"])
                    row = db.scalar(select(RentalListing).where(RentalListing.dedupe_key == key))
                    if row:
                        row.last_seen = utcnow()
                        row.rent = f["rent"] or row.rent
                        row.area_sqft = f["area_sqft"] or row.area_sqft
                        stats["updated"] += 1
                    else:
                        db.add(RentalListing(
                            source="beegru",
                            source_ref=f["source_ref"],
                            url=f["url"],
                            dedupe_key=key,
                            city=f["city"],
                            locality=f["locality"],
                            project=f["project"],
                            brokerage=f["brokerage"],
                            available_from=f["available_from"],
                            posted_at=f["posted_at"],
                            last_posted_at=f["posted_at"],
                            repost_count=1,
                            bhk=f["bhk"],
                            rent=f["rent"],
                            deposit=f["deposit"],
                            area_sqft=f["area_sqft"],
                            property_type=f["property_type"],
                            owner_name=f["owner_name"],
                            owner_phone=f["owner_phone"],
                            posted_by=f["posted_by"],
                            listing_type=f["listing_type"],
                            gender_pref=f["gender_pref"],
                            furnishing=f["furnishing"],
                            media_kind="photo" if f["image_url"] else None,
                            media_path=f["image_url"],
                            raw_text=f["raw_text"],
                            contact_ready=False,
                        ))
                        stats["new"] += 1
                        city_new += 1
                    time.sleep(0.12)
                db.commit()
                time.sleep(0.5)
                print(f"  {city}: {city_new} new")

        browser.close()

    print("\n=== DONE ===")
    print(stats)


if __name__ == "__main__":
    main()