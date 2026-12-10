# Meta Business Integration — Status & Progress

## Project: Rent Wisely CRM — Meta Business Integration

**Last updated:** 2026-11-26
**App ID:** 1732120671814725
**Business Portfolio ID:** 1578508396879911
**Facebook Page:** Rent Wisely (asset_id: 389472480922545)
**Instagram:** Rent Wisely (rent_wisely, ID: 17841469001867389)
**WhatsApp Business:** Not yet configured

---

## Phase 1 — Inspect ✅ COMPLETE

### Environment inspected
- **Project:** CRM system (FastAPI + PostgreSQL + Next.js) at `crm_system/`
- **Existing integrations:** Resend (email), OpenRouter (AI), Telegram (ingest), Beegru (ingest)
- **No Meta integration existed** — no MCP server, no API client, no Meta-related code
- **Database:** PostgreSQL 18.6 in Docker (`crm-pg`), database `crm_db`
- **Auth:** JWT-based, admin user `admin`/`admin123`

### Missing Meta configuration (requires your intervention)
- [ ] WhatsApp Business product not yet added to the app
- [ ] Instagram Graph API product not yet connected
- [ ] Facebook Page product not yet connected
- [ ] System User not yet created
- [ ] Access token not yet generated
- [ ] Business verification not started
- [ ] App Review not submitted

---

## Phase 2 — Meta Configuration (YOUR ACTION REQUIRED)

### Step 1: Remove extra use cases
Keep only these 3:
- ✅ Connect with customers through WhatsApp
- ✅ Manage messaging & content on Instagram
- ✅ Manage everything on your Page

Remove all others (ads, threads, audience network, etc.)

### Step 2: Add products to the app
1. Go to developers.facebook.com → your app (1732120671814725)
2. Add **WhatsApp** product → Set Up
3. Add **Instagram Graph API** product → Set Up
4. Add **Facebook Login** product (needed for Page token)

### Step 3: Configure WhatsApp
1. WhatsApp → API Setup
2. Add a phone number (or use test number)
3. Note the **Phone Number ID**
4. Generate a **test token** (temporary, expires in 24h)

### Step 4: Connect Instagram + Page
1. Instagram Graph API → connect rent_wisely IG account
2. Note the **Instagram Account ID** (auto-discovered: 17841469001867389)
3. Page → connect Rent Wisely Page (ID: 389472480922545)

### Step 5: Create System User
1. Business Suite → Users → System Users → Add
2. Name: "CRM Bot", Role: Admin
3. Assign assets: Rent Wisely Page, rent_wisely IG, WhatsApp number, Ad Account
4. Generate token with permissions:
   - `pages_manage_posts`, `pages_read_engagement`, `pages_messaging`
   - `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`
   - `whatsapp_business_management`, `whatsapp_business_messaging`
   - `business_management`

### Step 6: Store credentials
Add to `crm_system/backend/.env`:
```
META_APP_ID=1732120671814725
META_APP_SECRET=<your app secret>
META_ACCESS_TOKEN=<system user token>
META_PAGE_ID=389472480922545
META_IG_ID=17841469001867389
META_AD_ACCOUNT_ID=act_XXXXXXXXX
META_WA_PHONE_NUMBER_ID=<if cloud api>
META_WA_VERIFY_TOKEN=rentwisely_verify_2026
```

### Step 7: Start business verification
1. Business Suite → Business Settings → Verification
2. Upload: GST certificate or PAN + utility bill
3. Wait 1-2 weeks for approval

---

## Phase 3 — Code Built (TECHNICAL WORK COMPLETE)

### Files created
| File | Purpose |
|---|---|
| `crm_system/backend/services/meta_client.py` | Meta Graph API + WhatsApp Cloud API client (read-only by default, retry on rate limits, audit logging, Page access token auto-fetch) |
| `crm_system/backend/api/meta.py` | Meta API endpoints (status, page, instagram, whatsapp, webhook, post) |
| `crm_system/backend/models.py` | Added `MetaAuditLog` model for tracking API calls |
| `crm_system/backend/.env` | Added Meta credential placeholders (App Secret, Access Token, Page ID, IG ID filled) |

### API endpoints available (all live)
| Endpoint | Method | Purpose | Status |
|---|---|---|---|
| `/api/meta/status` | GET | Token validity, permissions, app info | ✅ Live — token valid, 35 permissions |
| `/api/meta/page` | GET | Facebook Page info + 5 recent posts | ✅ Live — "Rent Wisely", 2 followers, 5 posts |
| `/api/meta/instagram` | GET | Instagram account info + 5 recent media | ✅ Live — @rent_wisely, 30 followers, 23 media |
| `/api/meta/whatsapp` | GET | WhatsApp Business account info | ⬜ Needs WhatsApp product setup |
| `/api/meta/webhook` | GET | Webhook verification (Meta challenge) | ✅ Live |
| `/api/meta/webhook` | POST | Receive WhatsApp messages + events | ✅ Live |
| `/api/meta/page/post` | POST | Create FB Page post (requires approved=True) | Ready |
| `/api/meta/instagram/post` | POST | Create IG post (requires approved=True) | Ready |
| `/api/meta/whatsapp/send` | POST | Send WhatsApp message (requires approved=True) | Ready (needs WA product) |

### Features implemented
- Token validation with permission diagnostics
- Facebook Page discovery (name, followers, posts) — uses Page access token
- Instagram account discovery (username, followers, media)
- WhatsApp Business account discovery (phone number, status)
- Webhook receiver for inbound WhatsApp messages
- Audit logging (every API call logged to DB)
- Error handling with retry for rate limits
- Read-only by default (no publishing without explicit approval)

---

## Phase 4 — Testing Plan

### Read-only tests (safe, no side effects) — ✅ COMPLETE (5/6)
1. ✅ Token validity — System User "Rent Wisely CRM", 35 permissions granted
2. ✅ Facebook Page discovery — "Rent Wisely", 2 followers, 5 posts, Bengaluru
3. ✅ Instagram account discovery — @rent_wisely, 30 followers, 23 media posts
4. ⬜ WhatsApp Business account discovery — blocked (WA product not set up)
5. ✅ Available permissions audit — all required permissions present
6. ✅ Webhook configuration verification — challenge response works

### Write tests (require your explicit approval)
- Publish a test post to FB Page
- Publish a test post to Instagram
- Send a test WhatsApp message to your own number
- Create a test ad campaign (paused, no spend)

---

## Progress tracker

| Step | Status | Owner |
|---|---|---|
| Project inspection | ✅ Done | Code |
| Meta app exists (ID: 1732120671814725) | ✅ Done | You |
| Business Portfolio (ID: 1578508396879911) | ✅ Done | You |
| FB Page "Rent Wisely" created | ✅ Done | You |
| IG account "rent_wisely" created | ✅ Done | You |
| IG Account ID discovered | ✅ Done | Code (auto) |
| App Secret stored | ✅ Done | You |
| Access token generated + stored | ✅ Done | You |
| Remove extra use cases | ⬜ Pending | You |
| Add WhatsApp product | ⬜ Pending | You |
| Add Instagram Graph API product | ⬜ Pending | You |
| Add Facebook Login product | ⬜ Pending | You |
| Create System User | ✅ Done | You |
| Start business verification | ⬜ Pending | You |
| Code integration (API client, endpoints, webhook) | ✅ Done | Code |
| Read-only testing | ✅ Done (5/6 tests pass) | Code |
| Write operations (publish, send) | ⬜ Blocked (needs approval) | You + Code |

---

## One human action at a time

**Right now, do this one thing:**

Go to developers.facebook.com → your app (1732120671814725) → **WhatsApp** product → **Set Up** → add a phone number → note the **Phone Number ID** → paste it into `.env` as `META_WA_PHONE_NUMBER_ID`.

I'll then test WhatsApp discovery and you'll be able to send test messages to your own number.