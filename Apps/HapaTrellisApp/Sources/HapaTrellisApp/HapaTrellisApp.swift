import SwiftUI
import TrellisCore

@main
struct HapaTrellisApp: App {
    var body: some Scene {
        WindowGroup {
            TrellisRootView()
                .frame(minWidth: 980, minHeight: 640)
        }
    }
}

struct TrellisRootView: View {
    @State private var mode: TrellisUiMode = .forge
    @State private var imagePath: String = ""
    @State private var statusText: String = "Ready"

    var body: some View {
        NavigationSplitView {
            VStack(alignment: .leading, spacing: 12) {
                Text(".hapaTrellis")
                    .font(.largeTitle.bold())
                ForEach(TrellisUiMode.allCases) { item in
                    Button(item.rawValue.capitalized) {
                        mode = item
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(item == mode ? .purple : .gray)
                }
                Spacer()
                Text(statusText)
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            .padding()
        } detail: {
            VStack(alignment: .leading, spacing: 20) {
                Text(mode.rawValue.capitalized)
                    .font(.system(size: 40, weight: .bold))
                switch mode {
                case .browse:
                    Text("Browse generated model Cards and local artifacts.")
                case .forge:
                    forgePanel
                case .navigate:
                    Text("Navigate 3D assets with native inspection surfaces.")
                case .compose:
                    Text("Compose and monitor queued generation tasks with Director Track state.")
                }
                Spacer()
            }
            .padding(28)
        }
    }

    var forgePanel: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Image to 3D")
                .font(.title2.bold())
            TextField("/path/to/source-image.png", text: $imagePath)
                .textFieldStyle(.roundedBorder)
            Button("Build Command Envelope") {
                let envelope = TrellisCommandEnvelope(
                    actor: "swiftui:hapa-trellis",
                    kind: .generate3dAsset,
                    mode: .forge,
                    payload: ["image_path": imagePath, "output_format": "glb", "quality": "standard"]
                )
                statusText = envelope.commandId
            }
            .buttonStyle(.borderedProminent)
        }
    }
}
