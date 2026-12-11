// swift-tools-version: 6.0
// App-Schicht von mn-design-system (0.27.0): die Werte aus tokens/app.json fuer native Apps.
// Erzeugt von build.js — Sources/MKNDesignTokens/MKNTokens.swift nie von Hand aendern.
import PackageDescription

let package = Package(
    name: "MKNDesignTokens",
    platforms: [.macOS(.v14), .iOS(.v17)],
    products: [.library(name: "MKNDesignTokens", targets: ["MKNDesignTokens"])],
    targets: [
        .target(name: "MKNDesignTokens", path: "Sources/MKNDesignTokens"),
        .testTarget(name: "MKNDesignTokensTests", dependencies: ["MKNDesignTokens"],
                    path: "tests/MKNDesignTokensTests"),
    ]
)
