// Apple Vision text recognition for pipeline/missionwatch.py (25 Nov). No Python deps, runs on the Neural Engine.
//   swiftc -O tools/ocr/ocr.swift -o output/.bin/ocr      (missionwatch.py compiles it on first use)
//   output/.bin/ocr a.png b.png   -> one JSON line per image: {"file": "...", "lines": [{"text","conf","box":[x,y,w,h]}]}
// box is normalised 0-1 with the origin TOP-left.
import Foundation
import Vision
import AppKit

for path in CommandLine.arguments.dropFirst() {
    var lines: [[String: Any]] = []
    if let img = NSImage(contentsOfFile: path),
       let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) {
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.usesLanguageCorrection = false
        req.recognitionLanguages = ["en-US"]
        try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
        for o in req.results ?? [] {
            guard let c = o.topCandidates(1).first else { continue }
            let b = o.boundingBox
            lines.append(["text": c.string, "conf": Double(c.confidence),
                          "box": [Double(b.minX), Double(1 - b.maxY), Double(b.width), Double(b.height)]])
        }
    }
    let rec: [String: Any] = ["file": path, "lines": lines]
    if let d = try? JSONSerialization.data(withJSONObject: rec), let s = String(data: d, encoding: .utf8) {
        print(s)
    }
}
