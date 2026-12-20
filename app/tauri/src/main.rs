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

// "fast" (default), "half" or "light"; start.sh reads it
fn mode_file() -> PathBuf {
    state().join("mode")
}

// dsh web's login URL carries a token that changes on every start; start.sh saves it here
fn dsh_url() -> String {
    std::fs::read_to_string(state().join("logs/dsh-web.url")).map(|s| s.trim().to_string()).unwrap_or_else(|_| DSH.into())
}

fn boot(win: WebviewWindow) {
    let mode = std::fs::read_to_string(mode_file()).unwrap_or_default();
    let _ = win.set_title(match mode.trim() { "light" => "Qwen4（省記憶體）", "half" => "Qwen4（12 GiB）", _ => "Qwen4（最快）" });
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
            menu.append(&Submenu::with_items(app, "模式", true, &[&fast, &half, &light])?)?;
            Ok(menu)
        })
        .on_menu_event(|app, event| {
            let id = event.id().as_ref();
            let Some(win) = app.get_webview_window("main") else { return };
            if id == "chat" {
                let _ = win.navigate(Url::parse(PAGE).unwrap());
            } else if id == "agent" {
                let _ = win.navigate(Url::parse(&dsh_url()).unwrap());
            } else if id == "fast" || id == "half" || id == "light" {
                let file = mode_file();
                let _ = std::fs::create_dir_all(file.parent().unwrap());
                let _ = std::fs::write(file, id);
                let _ = win.navigate(Url::parse(LOADING).unwrap());
                boot(win);
            }
        })
        .on_page_load(|webview, payload| {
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
