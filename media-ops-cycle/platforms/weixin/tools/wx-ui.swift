// wx-ui.swift — 微信桌面端 UI 辅助（本机截屏 OCR / CGEvent 点击滚动 / 剪贴板粘贴 / 置前）。
// 只操作本机屏幕与剪贴板，不登录、不联网、不读写微信数据。
// 编译：swiftc -O -o wx-ui tools/wx-ui.swift
// 用法：
//   wx-ui ocr <png>                         输出 "x,y,w,h\t文字"（像素坐标；Retina 2x 需 ÷2 再转屏幕点）
//   wx-ui shot <x> <y> <w> <h> <out.png>    截取屏幕区域（屏幕点坐标，screencapture -x -R）
//   wx-ui click <x> <y>                     在屏幕点 (x,y) 单击
//   wx-ui scroll <x> <y> <lines> [reps]     在 (x,y) 处滚轮滚动，负值向下；默认重复 3 次
//   wx-ui paste <text> [--enter]            写入剪贴板并 Cmd+V 粘贴；--enter 再回车
//   wx-ui front <进程名>                    用 System Events 把进程置前（如 WeChat）

import Foundation
import AppKit
import CoreGraphics
import Vision

func fail(_ message: String) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(2)
}

func usage() -> Never {
    fail("用法: wx-ui <ocr|shot|click|scroll|paste|front> ...")
}

func number(_ index: Int) -> Double {
    guard index < CommandLine.arguments.count, let value = Double(CommandLine.arguments[index]) else {
        fail("参数 \(index) 不是数字")
    }
    return value
}

func eventSource() -> CGEventSource {
    CGEventSource(stateID: .hidSystemState) ?? CGEventSource(stateID: .combinedSessionState)!
}

func moveCursor(_ point: CGPoint) {
    CGEvent(mouseEventSource: eventSource(), mouseType: .mouseMoved,
            mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap)
}

func runTool(_ path: String, _ arguments: [String]) -> Int32 {
    let process = Process()
    process.executableURL = URL(fileURLWithPath: path)
    process.arguments = arguments
    process.standardInput = FileHandle.nullDevice
    do {
        try process.run()
    } catch {
        fail("无法启动 \(path): \(error)")
    }
    process.waitUntilExit()
    return process.terminationStatus
}

func ocr(_ path: String) {
    guard let image = NSImage(contentsOfFile: path),
          let cgImage = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        fail("无法读取图片: \(path)")
    }
    let request = VNRecognizeTextRequest()
    request.recognitionLanguages = ["zh-Hans", "en-US"]
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])
    do {
        try handler.perform([request])
    } catch {
        fail("OCR 失败: \(error)")
    }
    let width = CGFloat(cgImage.width)
    let height = CGFloat(cgImage.height)
    for observation in request.results ?? [] {
        guard let candidate = observation.topCandidates(1).first else { continue }
        let box = observation.boundingBox
        let x = box.minX * width
        let y = (1 - box.maxY) * height
        let w = box.width * width
        let h = box.height * height
        print("\(Int(x)),\(Int(y)),\(Int(w)),\(Int(h))\t\(candidate.string)")
    }
}

func shot(_ x: Double, _ y: Double, _ w: Double, _ h: Double, _ out: String) {
    let rect = "\(Int(x)),\(Int(y)),\(Int(w)),\(Int(h))"
    let status = runTool("/usr/bin/env", ["screencapture", "-x", "-R", rect, out])
    if status != 0 { fail("screencapture 失败，退出码 \(status)") }
    print(out)
}

func click(_ x: Double, _ y: Double) {
    let point = CGPoint(x: x, y: y)
    moveCursor(point)
    usleep(120_000)
    let source = eventSource()
    CGEvent(mouseEventSource: source, mouseType: .leftMouseDown,
            mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap)
    usleep(90_000)
    CGEvent(mouseEventSource: source, mouseType: .leftMouseUp,
            mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap)
}

func scroll(_ x: Double, _ y: Double, _ lines: Int32, _ reps: Int) {
    let point = CGPoint(x: x, y: y)
    moveCursor(point)
    usleep(100_000)
    let source = eventSource()
    for _ in 0..<max(1, reps) {
        CGEvent(scrollWheelEvent2Source: source, units: .line, wheelCount: 1,
                wheel1: lines, wheel2: 0, wheel3: 0)?.post(tap: .cghidEventTap)
        usleep(60_000)
    }
}

func key(_ code: CGKeyCode, flags: CGEventFlags) {
    let source = eventSource()
    let down = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: true)
    down?.flags = flags
    down?.post(tap: .cghidEventTap)
    usleep(60_000)
    let up = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: false)
    up?.flags = flags
    up?.post(tap: .cghidEventTap)
}

func paste(_ text: String, enter: Bool) {
    let pasteboard = NSPasteboard.general
    pasteboard.clearContents()
    pasteboard.setString(text, forType: .string)
    usleep(120_000)
    key(9, flags: .maskCommand)
    if enter {
        usleep(150_000)
        key(36, flags: [])
    }
}

func front(_ name: String) {
    let escaped = name.replacingOccurrences(of: "\\", with: "\\\\")
        .replacingOccurrences(of: "\"", with: "\\\"")
    let script = "tell application \"System Events\" to set frontmost of process \"\(escaped)\" to true"
    let status = runTool("/usr/bin/env", ["osascript", "-e", script])
    if status != 0 { fail("置前失败（进程名或辅助功能权限）: \(name)") }
}

let arguments = CommandLine.arguments
guard arguments.count >= 2 else { usage() }

switch arguments[1] {
case "ocr":
    guard arguments.count >= 3 else { usage() }
    ocr(arguments[2])
case "shot":
    guard arguments.count >= 7 else { usage() }
    shot(number(2), number(3), number(4), number(5), arguments[6])
case "click":
    guard arguments.count >= 4 else { usage() }
    click(number(2), number(3))
case "scroll":
    guard arguments.count >= 5 else { usage() }
    let reps = arguments.count >= 6 ? Int(arguments[5]) ?? 3 : 3
    scroll(number(2), number(3), Int32(number(4)), reps)
case "paste":
    guard arguments.count >= 3 else { usage() }
    paste(arguments[2], enter: arguments.contains("--enter"))
case "front":
    guard arguments.count >= 3 else { usage() }
    front(arguments[2])
default:
    usage()
}
