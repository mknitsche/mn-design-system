import Testing
@testable import MKNDesignTokens

/// Schrift auf den App-Flaechen bleibt lesbar (WCAG 2.x Kontrast, AA: 4,5 fuer Text, 3 fuer grosse Zahlen und
/// Bildzeichen). Schutzgut: eine Farbaenderung in tokens/app.json, die eine App unlesbar macht, faellt im Build auf.
@Suite struct LesbarkeitTests {
    static func leuchte(_ f: MKNFarbe) -> Double {
        func k(_ c: Double) -> Double { c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055).pow2_4 }
        return 0.2126 * k(f.rot) + 0.7152 * k(f.gruen) + 0.0722 * k(f.blau)
    }

    static func kontrast(_ a: MKNFarbe, _ b: MKNFarbe) -> Double {
        let (x, y) = (leuchte(a), leuchte(b))
        return (max(x, y) + 0.05) / (min(x, y) + 0.05)
    }

    @Test func textAufAllenFlaechenErreichtAA() {
        for flaeche in [MKNTokens.Flaeche.grund, MKNTokens.Flaeche.leiste, MKNTokens.Flaeche.tafel,
                        MKNTokens.Flaeche.tafelHoch] {
            for text in [MKNTokens.Text.haupt, MKNTokens.Text.normal, MKNTokens.Text.leise] {
                #expect(Self.kontrast(text, flaeche) >= 4.5, "Text \(text) auf \(flaeche)")
            }
        }
    }

    @Test func akzentStatusUndReiheSindAufDerTafelErkennbar() {
        for f in [MKNTokens.akzent, MKNTokens.stern, MKNTokens.Status.gut, MKNTokens.Status.warnung,
                  MKNTokens.Status.fehler] + MKNTokens.reihe {
            #expect(Self.kontrast(f, MKNTokens.Flaeche.tafel) >= 3, "\(f) auf der Tafel")
        }
    }

    @Test func dieReiheHatAchtVerschiedeneFarben() {
        #expect(MKNTokens.reihe.count == 8)
        #expect(Set(MKNTokens.reihe.map { "\($0.rot)/\($0.gruen)/\($0.blau)" }).count == 8)
    }
}

private extension Double {
    var pow2_4: Double { _exp(2.4 * _log(self)) }
}

import Foundation
private func _exp(_ x: Double) -> Double { Foundation.exp(x) }
private func _log(_ x: Double) -> Double { Foundation.log(x) }
