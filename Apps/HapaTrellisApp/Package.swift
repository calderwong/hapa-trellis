// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "HapaTrellisApp",
    platforms: [.macOS(.v13)],
    dependencies: [
        .package(path: "../../Packages/TrellisCore")
    ],
    targets: [
        .executableTarget(
            name: "HapaTrellisApp",
            dependencies: ["TrellisCore"]
        )
    ]
)
