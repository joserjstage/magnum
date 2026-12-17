// Magnum: janela nativa do Mac para o app. Liga o servidor ao abrir e desliga ao fechar.
// A pasta do projeto vem de Resources/raiz.txt, escrito por monta.sh.
import Cocoa
import WebKit

let PORTA = 8800
let RAIZ = ((try? String(contentsOfFile: Bundle.main.path(forResource: "raiz", ofType: "txt") ?? "", encoding: .utf8)) ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
let NOME = "Magnum"
let ENDERECO = URL(string: "http://localhost:\(PORTA)/")!

func noAr() -> Bool {
    var ok = false
    let s = DispatchSemaphore(value: 0)
    var r = URLRequest(url: ENDERECO); r.timeoutInterval = 1; r.cachePolicy = .reloadIgnoringLocalCacheData
    URLSession.shared.dataTask(with: r) { _, resp, _ in ok = (resp as? HTTPURLResponse)?.statusCode == 200; s.signal() }.resume()
    _ = s.wait(timeout: .now() + 1.5)
    return ok
}

final class App: NSObject, NSApplicationDelegate, WKUIDelegate, WKNavigationDelegate, NSWindowDelegate {
    var janela: NSWindow!
    var web: WKWebView!
    var servidor: Process?

    func applicationDidFinishLaunching(_ n: Notification) {
        menu()
        let cfg = WKWebViewConfiguration()
        cfg.preferences.setValue(true, forKey: "developerExtrasEnabled")
        web = WKWebView(frame: .zero, configuration: cfg)
        web.uiDelegate = self; web.navigationDelegate = self
        web.allowsMagnification = true
        let tela = NSScreen.main?.visibleFrame ?? NSRect(x: 0, y: 0, width: 1440, height: 900)
        janela = NSWindow(contentRect: tela.insetBy(dx: 40, dy: 30), styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
        janela.title = NOME
        janela.titlebarAppearsTransparent = true; janela.titleVisibility = .hidden
        janela.backgroundColor = NSColor(calibratedRed: 0.95, green: 0.94, blue: 0.91, alpha: 1)
        janela.minSize = NSSize(width: 900, height: 600)
        janela.collectionBehavior = [.fullScreenPrimary]
        janela.contentView = web; janela.delegate = self
        janela.setFrameAutosaveName("arquivo")
        janela.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        DispatchQueue.global().async { self.liga() }
    }

    func liga() {
        if !noAr() {
            let p = Process()
            p.executableURL = URL(fileURLWithPath: RAIZ + "/.venv/bin/python")
            p.arguments = [RAIZ + "/app/serve.py", String(PORTA)]
            p.currentDirectoryURL = URL(fileURLWithPath: RAIZ)
            let log = NSHomeDirectory() + "/Library/Logs/magnum.log"
            if !FileManager.default.fileExists(atPath: log) { FileManager.default.createFile(atPath: log, contents: nil) }
            if let h = FileHandle(forWritingAtPath: log) { h.seekToEndOfFile(); p.standardOutput = h; p.standardError = h }
            do { try p.run(); servidor = p } catch { DispatchQueue.main.async { self.falha("O servidor não ligou.\n\(error.localizedDescription)") }; return }
            var i = 0
            while !noAr() && i < 40 { usleep(250_000); i += 1 }
            if !noAr() { DispatchQueue.main.async { self.falha("O servidor não respondeu.\nVeja ~/Library/Logs/magnum.log") }; return }
        }
        DispatchQueue.main.async { self.web.load(URLRequest(url: ENDERECO)) }
    }

    func falha(_ t: String) { let a = NSAlert(); a.messageText = NOME; a.informativeText = t; a.runModal() }

    func applicationShouldTerminateAfterLastWindowClosed(_ a: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ n: Notification) { if let p = servidor, p.isRunning { p.terminate() } }

    // confirm, prompt e alert da página
    func webView(_ w: WKWebView, runJavaScriptAlertPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler c: @escaping () -> Void) {
        let a = NSAlert(); a.messageText = m; a.runModal(); c()
    }
    func webView(_ w: WKWebView, runJavaScriptConfirmPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler c: @escaping (Bool) -> Void) {
        let a = NSAlert(); a.messageText = m; a.addButton(withTitle: "OK"); a.addButton(withTitle: "Cancelar"); c(a.runModal() == .alertFirstButtonReturn)
    }
    func webView(_ w: WKWebView, runJavaScriptTextInputPanelWithPrompt m: String, defaultText d: String?, initiatedByFrame f: WKFrameInfo, completionHandler c: @escaping (String?) -> Void) {
        let a = NSAlert(); a.messageText = m; a.addButton(withTitle: "OK"); a.addButton(withTitle: "Cancelar")
        let t = NSTextField(frame: NSRect(x: 0, y: 0, width: 320, height: 24)); t.stringValue = d ?? ""; a.accessoryView = t; a.window.initialFirstResponder = t
        c(a.runModal() == .alertFirstButtonReturn ? t.stringValue : nil)
    }
    func webView(_ w: WKWebView, runOpenPanelWith p: WKOpenPanelParameters, initiatedByFrame f: WKFrameInfo, completionHandler c: @escaping ([URL]?) -> Void) {
        let o = NSOpenPanel(); o.allowsMultipleSelection = p.allowsMultipleSelection; o.canChooseDirectories = p.allowsDirectories
        c(o.runModal() == .OK ? o.urls : nil)
    }
    // link que abre em outra janela (PDF da estante) e link de fora: vão para o programa padrão do Mac
    func webView(_ w: WKWebView, createWebViewWith cfg: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let u = a.request.url { NSWorkspace.shared.open(u) }
        return nil
    }
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler d: @escaping (WKNavigationActionPolicy) -> Void) {
        if let u = a.request.url, a.targetFrame?.isMainFrame == true, let h = u.host, h != "localhost", h != "127.0.0.1" { NSWorkspace.shared.open(u); d(.cancel); return }
        d(.allow)
    }

    @objc func recarrega() { web.reloadFromOrigin() }
    @objc func inicio() { web.load(URLRequest(url: ENDERECO)) }

    func menu() {
        let m = NSMenu()
        func sub(_ t: String, _ itens: [NSMenuItem]) { let i = NSMenuItem(); let s = NSMenu(title: t); itens.forEach { s.addItem($0) }; i.submenu = s; m.addItem(i) }
        func it(_ t: String, _ a: Selector?, _ k: String, _ alvo: AnyObject? = nil, _ mod: NSEvent.ModifierFlags = .command) -> NSMenuItem { let i = NSMenuItem(title: t, action: a, keyEquivalent: k); i.keyEquivalentModifierMask = mod; i.target = alvo; return i }
        sub(NOME, [it("Ocultar", #selector(NSApplication.hide(_:)), "h"), .separator(), it("Encerrar", #selector(NSApplication.terminate(_:)), "q")])
        sub("Editar", [it("Desfazer", Selector(("undo:")), "z"), it("Refazer", Selector(("redo:")), "z", nil, [.command, .shift]), .separator(),
                       it("Recortar", #selector(NSText.cut(_:)), "x"), it("Copiar", #selector(NSText.copy(_:)), "c"), it("Colar", #selector(NSText.paste(_:)), "v"), it("Selecionar tudo", #selector(NSText.selectAll(_:)), "a")])
        sub("Visualizar", [it("Início", #selector(inicio), "0", self), it("Recarregar", #selector(recarrega), "r", self), .separator(),
                           it("Tela cheia", #selector(NSWindow.toggleFullScreen(_:)), "f", nil, [.command, .control])])
        sub("Janela", [it("Minimizar", #selector(NSWindow.performMiniaturize(_:)), "m"), it("Fechar", #selector(NSWindow.performClose(_:)), "w")])
        NSApp.mainMenu = m
    }
}

let app = NSApplication.shared
let d = App()
app.delegate = d
app.setActivationPolicy(.regular)
app.run()
