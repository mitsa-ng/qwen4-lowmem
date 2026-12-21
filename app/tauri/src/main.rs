// Qwen4: one window with two pages, basalt's chat console and DeepSeek Harness' own web UI (dsh web).
// This process only starts and stops the stack that app/build.sh puts in Contents/Resources
// (model, llama.cpp, basalt, dsh, billion-context).
use std::{path::PathBuf, process::Command, thread};
use tauri::{
    menu::{Menu, MenuItem, Submenu},
    webview::PageLoadEvent,
    Manager, RunEvent, Url, WebviewWindow,
};

const PAGE: &str = "http://127.0.0.1:8092/";
const DSH: &str = "http://127.0.0.1:8093/";
const LOADING: &str = "tauri://localhost";

fn state() -> PathBuf {
    PathBuf::from(std::env::var("HOME").expect("HOME")).join("Library/Application Support/Qwen4")
}

// "fast" (default), "half", "light", "code" or "coder4"; start.sh reads it
fn mode_file() -> PathBuf {
    state().join("mode")
}

// dsh web's login URL carries a token that changes on every start; start.sh saves it here
fn dsh_url() -> String {
    std::fs::read_to_string(state().join("logs/dsh-web.url")).map(|s| s.trim().to_string()).unwrap_or_else(|_| DSH.into())
}

fn boot(win: WebviewWindow) {
    let mode = std::fs::read_to_string(mode_file()).unwrap_or_default();
    let _ = win.set_title(match mode.trim() { "light" => "Qwen4（省記憶體）", "half" => "Qwen4（12 GiB）", "code" => "Qwen4（寫代碼 Qwen3.8）", "coder4" => "Qwen4（寫代碼 快）", _ => "Qwen4（最快）" });
    thread::spawn(move || {
        // start.sh stops a running stack first, then returns once llama.cpp, basalt and dsh web answer, or prints why it gave up
        match Command::new(res().join("start.sh")).output() {
            Ok(out) if out.status.success() => {
                let _ = win.navigate(Url::parse(&dsh_url()).unwrap());
            }
            Ok(out) => fail(&win, &String::from_utf8_lossy(&out.stdout)),
            Err(e) => fail(&win, &e.to_string()),
        }
    });
}

fn res() -> PathBuf {
    // Contents/MacOS/qwen4 -> Contents/Resources
    let exe = std::env::current_exe().expect("own path");
    exe.parent().and_then(|p| p.parent()).expect("inside an app bundle").join("Resources")
}

// write the mode start.sh reads and restart the stack in it
fn switch_mode(win: WebviewWindow, id: &str) {
    let file = mode_file();
    let _ = std::fs::create_dir_all(file.parent().unwrap());
    let _ = std::fs::write(file, id);
    let _ = win.navigate(Url::parse(LOADING).unwrap());
    boot(win);
}

// a bar on top of both pages: the mode (a switch restarts the model, so it asks first) and the two pages.
// Its buttons navigate to qwen4://mode/<id> or qwen4://page/<id>, which the q4bar plugin below turns into actions.
const BAR: &str = r#"(() => {
  if (document.getElementById('q4bar')) return;
  const cur = '__MODE__';
  const bar = document.createElement('div');
  bar.id = 'q4bar';
  bar.style.cssText = 'position:fixed;top:8px;left:50%;transform:translateX(-50%);z-index:2147483647;display:flex;gap:6px;align-items:center;font:12px -apple-system,system-ui,sans-serif;background:rgba(32,32,36,.94);color:#e8e8ea;padding:4px 6px;border-radius:9px;box-shadow:0 2px 10px rgba(0,0,0,.35)';
  const btn = (text, href, on) => {
    const b = document.createElement('button');
    b.textContent = text;
    b.style.cssText = 'font:inherit;color:inherit;background:' + (on ? '#4a4a55' : 'transparent') + ';border:0;border-radius:6px;padding:3px 8px;cursor:pointer';
    b.onclick = () => { location.href = href; };
    return b;
  };
  const sel = document.createElement('select');
  sel.title = '模式';
  sel.style.cssText = 'font:inherit;color:inherit;background:#2a2a30;border:1px solid #555;border-radius:6px;padding:2px 4px';
  [['fast', '最快 · 釘住約 16 GiB'], ['half', '12 GiB · 約 22 tok/s'], ['light', '省記憶體 · 約 6 GiB'], ['coder4', '寫代碼（快）· Qwen4 Coder 無審查 · 96k · 約 20 tok/s'], ['code', '寫代碼 · Qwen3.8 Coder 無審查 · 256k · 約 3 tok/s']]
    .forEach(([v, t]) => sel.add(new Option(t, v, false, v === cur)));
  const apply = btn('套用（會重啟模型）', '#', true);
  apply.style.display = 'none';
  apply.onclick = () => { location.href = 'qwen4://mode/' + sel.value; };
  sel.onchange = () => { apply.style.display = sel.value === cur ? 'none' : ''; };
  const onDsh = location.port === '8093';
  bar.append(sel, apply, btn('Agent', 'qwen4://page/agent', onDsh), btn('聊天', 'qwen4://page/chat', !onDsh));
  document.body.append(bar);
})();"#;

fn fail(win: &WebviewWindow, why: &str) {
    let _ = win.eval(&format!("fail({})", serde_json::to_string(why).unwrap()));
}

fn main() {
    tauri::Builder::default()
        .menu(|app| {
            let menu = Menu::default(app)?;
            let agent = MenuItem::with_id(app, "agent", "DeepSeek Harness（dsh web）", true, Some("CmdOrCtrl+1"))?;
            let chat = MenuItem::with_id(app, "chat", "Basalt 聊天與監控", true, Some("CmdOrCtrl+2"))?;
            menu.append(&Submenu::with_items(app, "頁面", true, &[&agent, &chat])?)?;
            // numbers are this machine's measurements (REPORT.md)
            let fast = MenuItem::with_id(app, "fast", "最快：全放 GPU（約 15 GiB，約 20 tok/s）", true, None::<&str>)?;
            let half = MenuItem::with_id(app, "half", "12 GiB：2-bit 全放 GPU（釘住約 11.7 GiB，約 21 tok/s）", true, None::<&str>)?;
            let light = MenuItem::with_id(app, "light", "省記憶體：2 GiB 專家快取（約 5.6 GiB，約 5 tok/s）", true, None::<&str>)?;
            let code = MenuItem::with_id(app, "code", "寫代碼：Qwen3.8 Coder 無審查（釘住約 11.8 GiB，256k，約 3 tok/s）", true, None::<&str>)?;
            let coder4 = MenuItem::with_id(app, "coder4", "寫代碼（快）：Qwen4 Coder 無審查（釘住約 11.7 GiB，96k，約 20 tok/s）", true, None::<&str>)?;
            menu.append(&Submenu::with_items(app, "模式", true, &[&fast, &half, &light, &coder4, &code])?)?;
            Ok(menu)
        })
        .on_menu_event(|app, event| {
            let id = event.id().as_ref();
            let Some(win) = app.get_webview_window("main") else { return };
            if id == "chat" {
                let _ = win.navigate(Url::parse(PAGE).unwrap());
            } else if id == "agent" {
                let _ = win.navigate(Url::parse(&dsh_url()).unwrap());
            } else if matches!(id, "fast" | "half" | "light" | "code" | "coder4") {
                switch_mode(win, id);
            }
        })
        .plugin(
            tauri::plugin::Builder::<tauri::Wry>::new("q4bar")
                .on_navigation(|webview, url| {
                    if url.scheme() != "qwen4" {
                        return true;
                    }
                    let (Some(win), Some(kind)) = (webview.app_handle().get_webview_window("main"), url.host_str().map(str::to_string)) else { return false };
                    let id = url.path().trim_start_matches('/').to_string();
                    // act after this navigation is cancelled, not inside its decision
                    thread::spawn(move || match (kind.as_str(), id.as_str()) {
                        ("mode", "fast" | "half" | "light" | "code" | "coder4") => switch_mode(win, &id),
                        ("page", "chat") => { let _ = win.navigate(Url::parse(PAGE).unwrap()); }
                        ("page", "agent") => { let _ = win.navigate(Url::parse(&dsh_url()).unwrap()); }
                        _ => {}
                    });
                    false
                })
                .build(),
        )
        .on_page_load(|webview, payload| {
            if payload.event() == PageLoadEvent::Finished && (payload.url().as_str().starts_with(DSH) || payload.url().as_str().starts_with(PAGE)) {
                let mode = std::fs::read_to_string(mode_file()).unwrap_or_default();
                let mode = match mode.trim() { m @ ("half" | "light" | "code" | "coder4") => m, _ => "fast" };
                let _ = webview.eval(&BAR.replace("__MODE__", mode));
            }
            // the token URL sets dsh's SameSite=Strict cookie, but the redirect that follows started from this app's own
            // page, so WebKit leaves the cookie off and dsh shows its login form; one reload from dsh's own origin sends it
            if payload.event() == PageLoadEvent::Finished && payload.url().as_str().starts_with(DSH) {
                // the flag is cleared once logged in, so a mode switch (dsh restarts with a new token) gets its reload too
                let _ = webview.eval("if (!document.getElementById('token-form')) delete sessionStorage.q4; else if (!sessionStorage.q4) { sessionStorage.q4 = 1; location.replace('/'); }");
            }
            // basalt's page opens on its console; open its chat drawer
            if payload.event() == PageLoadEvent::Finished && payload.url().as_str().starts_with(PAGE) {
                let _ = webview.eval("typeof BTChat !== 'undefined' && BTChat && !BTChat.isOpen() && BTChat.toggle()");
            }
        })
        .setup(|app| {
            boot(app.get_webview_window("main").expect("main window"));
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("tauri app")
        .run(|_app, event| {
            if let RunEvent::Exit = event {
                let _ = Command::new(res().join("stop.sh")).status();
            }
        });
}
