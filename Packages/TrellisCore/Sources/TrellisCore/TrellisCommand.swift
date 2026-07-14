import Foundation

public enum TrellisUiMode: String, Codable, CaseIterable, Identifiable {
    case browse
    case forge
    case navigate
    case compose

    public var id: String { rawValue }
}

public enum TrellisCommandKind: String, Codable {
    case generate3dAsset = "generate.3d_asset"
    case capabilitiesGet = "capabilities.get"
    case tasksGet = "tasks.get"
    case tasksList = "tasks.list"
    case assetsGet = "assets.get"
    case assetsList = "assets.list"
}

public struct AnyCodableValue: Codable, Equatable {
    public let value: String

    public init(_ value: String) {
        self.value = value
    }
}

public struct TrellisCommandEnvelope: Codable, Equatable {
    public let apiVersion: String
    public let commandId: String
    public let actor: String
    public let kind: TrellisCommandKind
    public let mode: TrellisUiMode
    public let payload: [String: String]
    public let provenance: [String: String]
    public let options: [String: String]

    enum CodingKeys: String, CodingKey {
        case apiVersion = "api_version"
        case commandId = "command_id"
        case actor
        case kind
        case mode
        case payload
        case provenance
        case options
    }

    public init(
        apiVersion: String = "v1",
        commandId: String = UUID().uuidString,
        actor: String,
        kind: TrellisCommandKind,
        mode: TrellisUiMode,
        payload: [String: String],
        provenance: [String: String] = ["surface": "swiftui"],
        options: [String: String] = [:]
    ) {
        self.apiVersion = apiVersion
        self.commandId = commandId
        self.actor = actor
        self.kind = kind
        self.mode = mode
        self.payload = payload
        self.provenance = provenance
        self.options = options
    }
}
