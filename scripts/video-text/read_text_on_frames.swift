// Read the words that are drawn into pictures, each with its place, with the text recognition macOS holds.
// Run: swift scripts/video-text/read_text_on_frames.swift <language, such as en-US> <picture> [<picture> ...]
// It prints one JSON line for each picture: {"file": ..., "lines": [{"text", "confidence", "x", "y", "width", "height"}]},
// in pixels from the picture's top left corner.
import AppKit
import Foundation
import Vision

let arguments = Array(CommandLine.arguments.dropFirst())
guard arguments.count >= 2 else {
    FileHandle.standardError.write("usage: read_text_on_frames.swift <language> <picture> [<picture> ...]\n".data(using: .utf8)!)
    exit(2)
}
let language = arguments[0]

for path in arguments.dropFirst() {
    guard let picture = NSImage(contentsOfFile: path),
          let image = picture.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        FileHandle.standardError.write("cannot open the picture \(path)\n".data(using: .utf8)!)
        exit(1)
    }
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = [language]
    request.usesLanguageCorrection = true
    try VNImageRequestHandler(cgImage: image, options: [:]).perform([request])

    let width = Double(image.width)
    let height = Double(image.height)
    var lineList: [[String: Any]] = []
    for observation in request.results ?? [] {
        guard let candidate = observation.topCandidates(1).first else { continue }
        let box = observation.boundingBox  // shares of the picture, measured from its bottom left corner
        lineList.append(["text": candidate.string,
                         "confidence": Double(candidate.confidence),
                         "x": Int(box.minX * width),
                         "y": Int((1 - box.maxY) * height),
                         "width": Int(box.width * width),
                         "height": Int(box.height * height)])
    }
    let record: [String: Any] = ["file": (path as NSString).lastPathComponent, "lines": lineList]
    let json = try JSONSerialization.data(withJSONObject: record, options: [.sortedKeys])
    print(String(data: json, encoding: .utf8)!)
}
