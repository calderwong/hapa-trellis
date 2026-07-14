// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "TrellisCore",
    platforms: [.macOS(.v13)],
    products: [
        .library(name: "TrellisCore", targets: ["TrellisCore"])
    ],
    targets: [
        .target(name: "TrellisCore")
    ]
)
