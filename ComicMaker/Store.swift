import Foundation
import StoreKit

/// One-time purchase "Premium": no ads and no app caption on 9:16 story pictures.
/// The buttons and texts are in the HTML editor (Settings); results go back through ComicApp.onPremium().
@MainActor
final class Store {
    static let shared = Store()
    static let productID = "com.ariesrst.comicmaker.app.premium"
    private static let key = "premium"

    /// Remembered, so it also works offline.
    private(set) var active = UserDefaults.standard.bool(forKey: Store.key)
    /// "" = only the state changed; thanks / pending / restored / none / na = message for the user.
    var onChange: @MainActor (String) -> Void = { _ in }

    private var product: Product?
    private var updates: Task<Void, Never>?
    private var busy = false

    private init() {}

    /// window.NATIVE_INFO = {"active":false,"price":"$2.99","version":"1.1"}
    var infoScript: String {
        let info: [String: Any] = [
            "active": active,
            "price": product?.displayPrice ?? "",
            "version": Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? ""
        ]
        let data = (try? JSONSerialization.data(withJSONObject: info)) ?? Data("{}".utf8)
        return "window.NATIVE_INFO=" + (String(data: data, encoding: .utf8) ?? "{}")
    }

    func start() {
        guard updates == nil else { return }
        updates = Task {
            for await result in Transaction.updates {      // approved by a parent, bought on another device, refunded
                if case .verified(let t) = result {
                    await t.finish()
                    await self.refresh()
                }
            }
        }
        Task {
            await refresh()
            await loadProduct()
        }
    }

    private func loadProduct() async {
        if product != nil { return }
        product = try? await Product.products(for: [Store.productID]).first
        if product != nil { onChange("") }
    }

    private func refresh() async {
        var owned = false
        for await result in Transaction.currentEntitlements {
            if case .verified(let t) = result, t.productID == Store.productID, t.revocationDate == nil { owned = true }
        }
        set(owned)
    }

    private func set(_ owned: Bool) {
        if owned == active { return }
        active = owned
        UserDefaults.standard.set(owned, forKey: Store.key)
        AdManager.premiumChanged(owned)
        onChange("")
    }

    func buy() async {
        if busy { return }
        busy = true
        defer { busy = false }
        await loadProduct()
        guard let product = product else { onChange("na"); return }
        do {
            switch try await product.purchase() {
            case .success(.verified(let t)):
                await t.finish()
                set(true)
                onChange("thanks")
            case .success(.unverified): onChange("na")
            case .pending: onChange("pending")
            case .userCancelled: break
            @unknown default: break
            }
        } catch {
            onChange("na")
        }
    }

    func restore() async {
        if busy { return }
        busy = true
        defer { busy = false }
        do { try await AppStore.sync() } catch StoreKitError.userCancelled { return } catch { onChange("na"); return }
        await refresh()
        onChange(active ? "restored" : "none")
    }
}
