# Comics Maker — iOS

SwiftUI shell (WKWebView) around the shared offline editor `ComicsApp\WebEditor\dist`, bundled here as `Web/`.
Same editor as the Android app (com.comicmaker.app). Bundle ID `com.aries-rst.comicmaker.app`, iPhone only.

* Editor update: copy `WebEditor\dist\*` → `Web/` and push — CI builds and uploads to TestFlight.
* Bridge (`window.webkit.messageHandlers.native`): saveFile (Photos / Files), shareFile, openSite, openPrivacy, setOrientation, buyPremium, restorePremium. State goes back through `window.NATIVE_INFO` + `ComicApp.onPremium(event)`.
* Premium: StoreKit 2, non-consumable `com.ariesrst.comicmaker.app.premium` (`Store.swift`): no ads, no app caption on 9:16 pictures.
* Ads: AdMob banner + interstitial (on; interstitial only after saving, at most every 180 s).
* Repo secrets: BUILD_CERTIFICATE_BASE64, P12_PASSWORD, APP_STORE_CONNECT_PRIVATE_KEY (the provisioning profile is created/fetched via the API automatically; optional fallback secret BUILD_PROVISION_PROFILE_BASE64).
