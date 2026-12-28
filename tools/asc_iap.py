"""Fills the card of the Premium in-app purchase: price, countries, EN/RU texts, review screenshot and note.
Never submits anything for review."""
import os, time, json, hashlib, jwt, requests
KID = os.environ["ASC_KEY_ID"]; ISS = os.environ["ASC_ISSUER_ID"]; KEY = os.environ["ASC_KEY"]
B = "https://api.appstoreconnect.apple.com"; APP = "6836319215"; PID = "com.ariesrst.comicmaker.app.premium"; PRICE = 2.99
fails = []
def call(m, p, body=None, ok=(200, 201, 204), quiet=False):
    t = jwt.encode({"iss": ISS, "iat": int(time.time()), "exp": int(time.time()) + 900, "aud": "appstoreconnect-v1"}, KEY, algorithm="ES256", headers={"kid": KID})
    r = requests.request(m, p if p.startswith("http") else B + p, headers={"Authorization": "Bearer " + t, "Content-Type": "application/json"}, data=json.dumps(body) if body else None)
    if r.status_code not in ok:
        print("ERR" if not quiet else "none", m, p[:90], r.status_code, r.text[:600])
        if not quiet: fails.append(p)
        return {}
    return r.json() if r.text else {}
def pages(p):
    out = []
    while p:
        d = call("GET", p); out += d.get("data", []); p = d.get("links", {}).get("next")
    return out
iap = [x for x in pages(f"/v1/apps/{APP}/inAppPurchasesV2?limit=50") if x["attributes"]["productId"] == PID][0]
ID = iap["id"]; REL = {"data": {"type": "inAppPurchases", "id": ID}}; print("iap", ID, iap["attributes"])
have = {l["attributes"]["locale"] for l in pages(f"/v2/inAppPurchases/{ID}/inAppPurchaseLocalizations")}
for loc, name, desc in (("en-US", "Premium", "No ads, no caption on 9:16 pictures"), ("ru", "Премиум", "Без рекламы и подписи на картинках 9:16")):
    if loc not in have:
        call("POST", "/v1/inAppPurchaseLocalizations", {"data": {"type": "inAppPurchaseLocalizations", "attributes": {"locale": loc, "name": name, "description": desc}, "relationships": {"inAppPurchaseV2": REL}}})
terr = [t["id"] for t in pages("/v1/territories?limit=200") if t["id"] != "CHN"]     # same countries as the app
call("POST", "/v1/inAppPurchaseAvailabilities", {"data": {"type": "inAppPurchaseAvailabilities", "attributes": {"availableInNewTerritories": True}, "relationships": {
    "inAppPurchase": REL, "availableTerritories": {"data": [{"type": "territories", "id": t} for t in terr]}}}})
pt = [p for p in pages(f"/v2/inAppPurchases/{ID}/pricePoints?filter[territory]=USA&limit=200") if abs(float(p["attributes"]["customerPrice"]) - PRICE) < .001][0]
print("price point", pt["attributes"])
call("POST", "/v1/inAppPurchasePriceSchedules", {"data": {"type": "inAppPurchasePriceSchedules", "relationships": {
    "inAppPurchase": REL, "baseTerritory": {"data": {"type": "territories", "id": "USA"}}, "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${p1}"}]}}},
    "included": [{"type": "inAppPurchasePrices", "id": "${p1}", "attributes": {"startDate": None}, "relationships": {
        "inAppPurchaseV2": REL, "inAppPurchasePricePoint": {"data": {"type": "inAppPurchasePricePoints", "id": pt["id"]}}}}]})
call("PATCH", f"/v2/inAppPurchases/{ID}", {"data": {"type": "inAppPurchases", "id": ID, "attributes": {"reviewNote":
    "One-time non-consumable purchase. Where to find it: home screen → \"Premium\" (also Settings → Premium). It removes all ads and the \"Made with Comics Maker\" caption on 9:16 story pictures. All characters, poses and stories stay free. \"Restore purchase\" is on the same screen."}}})
if not call("GET", f"/v2/inAppPurchases/{ID}/appStoreReviewScreenshot", quiet=True).get("data"):
    raw = open("store/iap_review.png", "rb").read()
    d = call("POST", "/v1/inAppPurchaseAppStoreReviewScreenshots", {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots", "attributes": {"fileName": "iap_review.png", "fileSize": len(raw)}, "relationships": {"inAppPurchaseV2": REL}}}).get("data")
    if d:
        for op in d["attributes"]["uploadOperations"]:
            requests.request(op["method"], op["url"], headers={h["name"]: h["value"] for h in op["requestHeaders"]}, data=raw[op["offset"]:op["offset"] + op["length"]]).raise_for_status()
        call("PATCH", f"/v1/inAppPurchaseAppStoreReviewScreenshots/{d['id']}", {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots", "id": d["id"], "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(raw).hexdigest()}}})
time.sleep(10)
print("state", call("GET", f"/v2/inAppPurchases/{ID}")["data"]["attributes"], "territories", len(terr))
raise SystemExit(1 if fails else 0)
