// Erzeugt von mn-design-system/build.js aus tokens/app.json — nicht von Hand aendern.
// © Matthias Nitsche. Lizenz: LICENSE im Wurzelordner von mn-design-system.

import SwiftUI

/// Eine Farbe der App-Schicht (sRGB, Anteile 0…1).
public struct MKNFarbe: Sendable, Equatable {
    public let rot: Double, gruen: Double, blau: Double, deckkraft: Double
    public init(_ rot: Double, _ gruen: Double, _ blau: Double, _ deckkraft: Double = 1) {
        self.rot = rot; self.gruen = gruen; self.blau = blau; self.deckkraft = deckkraft
    }
    public var farbe: Color { Color(.sRGB, red: rot, green: gruen, blue: blau, opacity: deckkraft) }
}

/// Die Werte der App-Schicht von mn-design-system (tokens/app.json).
public enum MKNTokens {
    /// Aktion, gewaehlter Raum, aktiver Filter im Standardstil (AA gegen Dunkel). In PickPix hat der aktive Filterrahmen die Fehlerfarbe.
    public static let akzent: MKNFarbe = MKNFarbe(0.5059, 0.5490, 0.9725)
    /// Grund eines gewaehlten Elements
    public static let akzentWeich: MKNFarbe = MKNFarbe(0.3882, 0.4000, 0.9451, 0.16)
    /// Bewertungssterne (PickPix seit 0.1)
    public static let stern: MKNFarbe = MKNFarbe(0.9804, 0.8000, 0.3020)
    public enum Flaeche {
        /// Arbeitsflaeche hinter Bildern (neutral, wie PickPix bis 0.23)
        public static let grund: MKNFarbe = MKNFarbe(0.0706, 0.0706, 0.0706)
        /// Leisten, Kopfzeilen
        public static let leiste: MKNFarbe = MKNFarbe(0.1020, 0.1020, 0.1020)
        /// Tafeln und Kacheln auf dem Grund
        public static let tafel: MKNFarbe = MKNFarbe(0.1098, 0.1098, 0.1176)
        /// gewaehlte Kachel, Hover, Klappfenster
        public static let tafelHoch: MKNFarbe = MKNFarbe(0.1412, 0.1412, 0.1529)
        /// Trennlinie, Rand einer Tafel
        public static let linie: MKNFarbe = MKNFarbe(0.1725, 0.1725, 0.1882)
    }
    public enum Text {
        /// Kennzahlen, Titel
        public static let haupt: MKNFarbe = MKNFarbe(0.9255, 0.9255, 0.9333)
        /// Fliesstext (PickPix Ton.text)
        public static let normal: MKNFarbe = MKNFarbe(0.7804, 0.7804, 0.7804)
        /// Beschriftung, Achsen, Hinweise (PickPix Ton.leise heller gezogen: AA gegen tafel)
        public static let leise: MKNFarbe = MKNFarbe(0.5412, 0.5412, 0.5647)
    }
    public enum Status {
        public static let gut: MKNFarbe = MKNFarbe(0.3608, 0.7137, 0.5529)
        public static let warnung: MKNFarbe = MKNFarbe(0.8824, 0.6157, 0.3059)
        public static let fehler: MKNFarbe = MKNFarbe(0.9451, 0.3725, 0.5922)
    }
    public static let reihe: [MKNFarbe] = [
        MKNFarbe(0.5059, 0.5490, 0.9725),
        MKNFarbe(0.1059, 0.5843, 0.6863),
        MKNFarbe(0.1059, 0.6039, 0.5647),
        MKNFarbe(0.7255, 0.4549, 0.0902),
        MKNFarbe(0.9373, 0.1176, 0.4314),
        MKNFarbe(0.6863, 0.2784, 0.9765),
        MKNFarbe(0.4275, 0.5882, 0.0902),
        MKNFarbe(0.8902, 0.2941, 0.0863),
    ]
    public enum Schrift {
        public static let titel: Double = 18
        public static let text: Double = 15
        public static let klein: Double = 13
        public static let winzig: Double = 10
        /// grosse Zahl auf einer Kennzahl-Kachel
        public static let kennzahl: Double = 28
    }
    public enum Radius {
        public static let klein: Double = 4
        public static let tafel: Double = 8
    }
    public enum Abstand {
        public static let eng: Double = 4
        public static let normal: Double = 8
        /// Innenabstand einer Tafel
        public static let tafel: Double = 14
        /// Abstand zwischen Tafeln
        public static let raster: Double = 16
    }
}
