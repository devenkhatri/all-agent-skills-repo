// Usage: swift faces.swift <image>...   Prints "<count>\t<path>" per image. Exit 1 if any face, 2 if unreadable.
import Foundation
import Vision
import ImageIO

// Faces in one region, or nil if it could not be examined.
func count(in image: CGImage, _ region: CGRect) -> Int? {
    let side = 400
    guard var tile = image.cropping(to: region) else { return 0 }
    if tile.width <= side, tile.height <= side, let canvas = CGContext(data: nil, width: tile.width * 3, height: tile.height * 3,
           bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) {
        canvas.interpolationQuality = .high
        canvas.draw(tile, in: CGRect(x: 0, y: 0, width: tile.width * 3, height: tile.height * 3))
        tile = canvas.makeImage() ?? tile
    }
    let request = VNDetectFaceRectanglesRequest()
    do { try VNImageRequestHandler(cgImage: tile).perform([request]) } catch { return nil }
    return request.results?.count ?? 0
}

var status: Int32 = 0
for path in CommandLine.arguments.dropFirst() {
    guard let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        print("unreadable\t\(path)"); status = 2; continue
    }
    // Whole image, then small overlapping tiles enlarged 3x: avatars are too small to detect otherwise.
    var regions = [CGRect(x: 0, y: 0, width: image.width, height: image.height)]
    let side = 400, step = 260
    for x in stride(from: 0, to: max(image.width - step, 1), by: step) {
        for y in stride(from: 0, to: max(image.height - step, 1), by: step) { regions.append(CGRect(x: x, y: y, width: side, height: side)) }
    }
    var found = 0, failed = false
    let lock = NSLock()
    DispatchQueue.concurrentPerform(iterations: regions.count) { i in
        lock.lock(); let done = found > 0 || failed; lock.unlock()
        if done { return }
        autoreleasepool {
            let faces = count(in: image, regions[i])
            lock.lock()
            if let faces { found = max(found, faces) } else { failed = true }
            lock.unlock()
        }
    }
    if failed && found == 0 { print("unreadable\t\(path)"); status = 2; continue }
    print("\(found)\t\(path)")
    if found > 0 && status == 0 { status = 1 }
}
exit(status)
