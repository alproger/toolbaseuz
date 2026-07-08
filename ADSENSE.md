# AdSense — deploy va sozlash

## Nima qo'shildi

- `<script async src="pagead2...">` loader — barcha 204 HTML sahifada `<head>` ichida
- 2 ta in-article ad slot — 92 tool/hujjat sahifasida (`tool-workspace` ↔ `tool-info` oralig'ida va `</main>` oldida)
- `.ad-slot` uslublari — `assets/css/styles.css` oxirida
- `ads.txt` — sayt ildizida (`google.com, pub-1624638390589829, DIRECT, f08c47fec0942fa0`)
- Service Worker versiyasi bumped (`v2.3-adsense`) — foydalanuvchilarda eski cache tozalanadi
- SW endi uchinchi tomon skriptlarini cache qilmaydi (AdSense fetch'lari to'g'ridan-to'g'ri Google'ga boradi)
- Skript: `scripts/add_adsense.py` — kelajakda qayta qo'llash/olib tashlash uchun

## Hozircha `data-ad-slot` placeholder

Barcha `<ins>` bloklarida hozir `AAAAAAAAAA` (yuqori slot) va `BBBBBBBBBB` (pastki slot) turibdi. Sahifa buzilmaydi — reklama chiqmasa slot butunlay yashiriladi (CSS: `.ad-slot:has(ins[data-ad-status="unfilled"])`).

Bu **AdSense verification uchun yetarli** — Google faqat loader script va `ads.txt` ni tekshiradi.

## Deploy tartibi

### 1. Hozir push qilish

```bash
git add -A
git commit -m "AdSense: loader, ad slots, ads.txt"
git push
```

Cloudflare Pages avtomatik deploy qiladi. Tekshir:
- `https://toolbase.uz/ads.txt` — 200 OK va matn qaytishi kerak
- Har qanday tool sahifasida DevTools → Network → `adsbygoogle.js` yuklanayotganini ko'r

### 2. AdSense verification

AdSense dashboard'da:
- Sites → toolbase.uz → "Ready" status
- Agar "Getting ready" bo'lsa, 1-14 kun kutasan (Google ko'rib chiqadi)

### 3. Approved bo'lgach — real slot ID'lar

AdSense dashboard'da:
1. **Ads → By ad unit → Create new ad unit**
2. Tur: **In-article** (aynan shu, "Display ads" emas)
3. Ikkita yarat:
   - "Tool page — top"    → slot ID'ni nusxala (~10 ta raqam)
   - "Tool page — bottom" → slot ID'ni nusxala

Keyin loyihada:

```bash
# scripts/add_adsense.py ni och, quyidagi qatorlarni almashtir:
SLOT_TOP = "AAAAAAAAAA"       # → real ID (masalan, "1234567890")
SLOT_BOTTOM = "BBBBBBBBBB"    # → real ID (masalan, "9876543210")

# Keyin barcha placeholder'larni yangi ID'lar bilan almashtir:
python3 scripts/add_adsense.py --remove
python3 scripts/add_adsense.py

# Deploy:
git add -A && git commit -m "AdSense: real slot IDs" && git push
```

### 4. AdSense sozlamalar (dashboard)

- **Auto Ads → OFF** — fold buzilmasin, faqat qo'lda joylashtirilgan slotlar ishlasin
- **Consent messaging → ON** — EEA/UK foydalanuvchilar uchun Google avtomatik banner ko'rsatadi
- **Ad review → tick barcha filterlarni** (sensitiv kategoriyalarni bloklash — sog'liq, siyosat va h.k.)

## Kelajakda yangi tool qo'shsang

Yangi tool sahifasini qo'shgan zahoti (`QOSHISH-YORIQNOMA.md` ga muvofiq), shuni ishlat:

```bash
python3 scripts/add_adsense.py
```

Bu:
- Yangi sahifada AdSense yo'q bo'lsa, qo'shadi
- Eski sahifalarga tegmaydi (idempotent, marker'lar orqali)
- 5 soniya ichida tugaydi

## Xavfsizlik va policy

- **Slotlar fold ustida yo'q** — asosiy tool CTA tugmasi yonida reklama yo'q → tasodifiy klik risk yo'q → AdSense policy warning yo'q
- **Fayllar brauzer ichida ishlanadi** — AdSense'ni "sensitive category" (moliya, sog'liq) sifatida belgilamaydi
- **ads.txt DIRECT relationship** — reseller yo'q, faqat Google

## Muammolarni bartaraf etish

**Reklama chiqmayapti (approved bo'lgach):**
- DevTools Console'da `adsbygoogle` xatolarini ko'r
- `data-ad-slot` haqiqiy ID ekaniga ishonch hosil qil (placeholder qolmasin)
- Ad blocker o'chirilganini tekshir
- 1-2 soat kut — yangi slotlar birinchi marta yuklanishi vaqt oladi

**Ad slot bo'sh joyda ko'rinib qolyapti:**
- CSS to'g'ri yuklanganini tekshir (`.ad-slot:has(ins[data-ad-status="unfilled"])` `display: none`)
- Eski browser'lar `:has()` selectorni qo'llab-quvvatlamasligi mumkin — bunda `.ad-slot ins[data-ad-status="unfilled"]` alohida `display: none` bilan yashiriladi (allaqachon qo'shilgan)

**Sahifada 2 ta bir xil slot:**
- `python3 scripts/add_adsense.py --remove && python3 scripts/add_adsense.py` — hammasini toza qayta joylashtiradi
