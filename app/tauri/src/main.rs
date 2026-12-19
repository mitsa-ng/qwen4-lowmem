// Qwen4: the window shows basalt's own chat console. This process only starts and stops the stack that
// app/build.sh puts in Contents/Resources (model, llama.cpp, basalt, dsh, billion-context).
use std::{path::PathBuf, process::Command, thread};
use tauri::{
    menu::{Menu, MenuItem, Submenu},
    webview::PageLoadEvent,
    Manager, RunEvent, Url, WebviewWindow,
};

const PAGE: &str = "http://127.0.0.1:8092/";
const LOADING: &str = "tauri://localhost";

// "fast" (default) or "light"; start.sh reads it
fn mode_file() -> PathBuf {
    PathBuf::from(std::env::var("HOME").expect("HOME")).join("Library/Application Support/Qwen4/mode")
}

fn boot(win: WebviewWindow) {
    let light = std::fs::read_to_string(mode_file()).map(|m| m.trim() == "light").unwrap_or(false);
    let _ = win.set_title(if light { "Qwen4（省記憶體）" } else { "Qwen4（最快）" });
    thread::spawn(move || {
        // start.sh stops a running stack first, then returns once both servers answer /health, or prints why it gave up
        match Command::new(res().join("start.sh")).output() {
            Ok(out) if out.status.success() => {
                let _ = win.navigate(Url::parse(PAGE).unwrap());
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
            let agent = MenuItem::with_id(app, "agent", "開啟 Agent 終端機（dsh＋billion-context）", true, None::<&str>)?;
            menu.append(&Submenu::with_items(app, "Agent", true, &[&agent])?)?;
            // numbers are this machine's measurements (REPORT.md)
            let fast = MenuItem::with_id(app, "fast", "最快：全放 GPU（約 15 GiB，約 20 tok/s）", true, None::<&str>)?;
            let light = MenuItem::with_id(app, "light", "省記憶體：2 GiB 專家快取（約 5.6 GiB，約 5 tok/s）", true, None::<&str>)?;
            menu.append(&Submenu::with_items(app, "模式", true, &[&fast, &light])?)?;
            Ok(menu)
        })
        .on_menu_event(|app, event| {
            let id = event.id().as_ref();
            if id == "agent" {
                let _ = Command::new("open").args(["-a", "Terminal"]).arg(res().join("agent.command")).spawn();
            } else if id == "fast" || id == "light" {
                if let Some(win) = app.get_webview_window("main") {
                    let file = mode_file();
                    let _ = std::fs::create_dir_all(file.parent().unwrap());
                    let _ = std::fs::write(file, id);
                    let _ = win.navigate(Url::parse(LOADING).unwrap());
                    boot(win);
                }
            }
        })
        .on_page_load(|webview, payload| {
            // basalt's page opens on its console; this app is for chatting, so open the chat drawer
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
