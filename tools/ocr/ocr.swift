// Apple Vision text recognition for pipeline/missionwatch.py (25 Nov). No Python deps, runs on the Neural Engine.
//   swiftc -O tools/ocr/ocr.swift -o output/.bin/ocr      (missionwatch.py compiles it on first use)
//   output/.bin/ocr a.png b.png   -> one JSON line per image:
//     {"file": "...", "lines": [{"text", "conf", "box": [x,y,w,h], "rgb": [r,g,b]}]}
// box is normalised 0-1 with the origin TOP-left. rgb = mean colour of the brightest sixth of the box's pixels
// (the letters), so a pink mission card can be told from white menu / subtitle text.
import Foundation
import Vision
import AppKit

func pixels(_ cg: CGImage) -> (UnsafeMutablePointer<UInt8>, Int, Int) {
    let w = cg.width, h = cg.height
    let buf = UnsafeMutablePointer<UInt8>.allocate(capacity: w * h * 4)
    let ctx = CGContext(data: buf, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                        space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))
    return (buf, w, h)
}

func letterColour(_ px: UnsafeMutablePointer<UInt8>, _ w: Int, _ h: Int, _ b: CGRect) -> [Int] {
    // b is Vision's box (origin bottom-left); the bitmap rows start at the top
    let x0 = max(0, Int(b.minX * Double(w))), x1 = min(w, Int(b.maxX * Double(w)))
    let y0 = max(0, Int((1 - b.maxY) * Double(h))), y1 = min(h, Int((1 - b.minY) * Double(h)))
    var all: [(Int, Int, Int)] = []
    if x1 <= x0 || y1 <= y0 { return [0, 0, 0] }
    for y in y0..<y1 {
        for x in x0..<x1 {
            let i = (y * w + x) * 4
            all.append((Int(px[i]), Int(px[i + 1]), Int(px[i + 2])))
        }
    }
    all.sort { $0.0 + $0.1 + $0.2 > $1.0 + $1.1 + $1.2 }
    let n = max(1, all.count / 6)
    var r = 0, g = 0, bl = 0
    for p in all.prefix(n) { r += p.0; g += p.1; bl += p.2 }
    return [r / n, g / n, bl / n]
}

for path in CommandLine.arguments.dropFirst() {
    var lines: [[String: Any]] = []
    if let img = NSImage(contentsOfFile: path),
       let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) {
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.usesLanguageCorrection = false
        req.recognitionLanguages = ["en-US"]
        try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
        let (px, w, h) = pixels(cg)
        for o in req.results ?? [] {
            guard let c = o.topCandidates(1).first else { continue }
            let b = o.boundingBox
            lines.append(["text": c.string, "conf": Double(c.confidence),
                          "box": [Double(b.minX), Double(1 - b.maxY), Double(b.width), Double(b.height)],
                          "rgb": letterColour(px, w, h, b)])
        }
        px.deallocate()
    }
    let rec: [String: Any] = ["file": path, "lines": lines]
    if let d = try? JSONSerialization.data(withJSONObject: rec), let s = String(data: d, encoding: .utf8) {
        print(s)
    }
}
