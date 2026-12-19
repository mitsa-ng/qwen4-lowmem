// Qwen4: the window shows basalt's own chat console. This process only starts and stops the stack that
// app/build.sh puts in Contents/Resources (model, llama.cpp, basalt, dsh, billion-context).
use std::{
    io::{BufRead, BufReader, Read, Write},
    path::PathBuf,
    process::{Command, Stdio},
    sync::Mutex,
    thread,
};
use tauri::{
    menu::{Menu, MenuItem, Submenu},
    webview::PageLoadEvent,
    Manager, RunEvent, Url, WebviewWindow,
};

const PAGE: &str = "http://127.0.0.1:8092/";
const LOADING: &str = "tauri://localhost";
const AGENT: &str = "tauri://localhost/agent.html";

// pid of the running dsh, so 停止 and quitting can end it; one task at a time
static DSH: Mutex<Option<u32>> = Mutex::new(None);

fn home() -> PathBuf {
    PathBuf::from(std::env::var("HOME").expect("HOME"))
}

#[tauri::command]
fn agent_run(window: WebviewWindow, task: String, session: Option<String>) -> Result<(), String> {
    let mut running = DSH.lock().unwrap();
    if running.is_some() {
        return Err("上一個任務還在跑".into());
    }
    let ws = home().join("Qwen4-workspace");
    std::fs::create_dir_all(&ws).map_err(|e| e.to_string())?;
    let mut cmd = Command::new(res().join("dsh.sh"));
    cmd.args(["headless", "--json", "--permission-mode", "workspace-write", "--approval-policy", "never"]);
    if let Some(s) = &session {
        cmd.args(["--session-id", s]);
    }
    // the task goes in on stdin ("-") so text starting with "-" is never read as a flag
    let mut child = cmd
        .arg("-")
        .current_dir(ws)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| e.to_string())?;
    child.stdin.take().unwrap().write_all(task.as_bytes()).map_err(|e| e.to_string())?;
    *running = Some(child.id());
    let (out, mut err) = (child.stdout.take().unwrap(), child.stderr.take().unwrap());
    let errs = thread::spawn(move || {
        let mut s = String::new();
        let _ = err.read_to_string(&mut s);
        s
    });
    thread::spawn(move || {
        for line in BufReader::new(out).lines().map_while(Result::ok) {
            let _ = window.eval(&format!("onEvent({})", serde_json::to_string(&line).unwrap()));
        }
        let code = child.wait().ok().and_then(|s| s.code()).unwrap_or(-1);
        *DSH.lock().unwrap() = None;
        let err = errs.join().unwrap_or_default();
        let tail: String = err.lines().rev().take(15).collect::<Vec<_>>().into_iter().rev().collect::<Vec<_>>().join("\n");
        let _ = window.eval(&format!("onDone({code}, {})", serde_json::to_string(&tail).unwrap()));
    });
    Ok(())
}

#[tauri::command]
fn agent_stop() {
    if let Some(pid) = *DSH.lock().unwrap() {
        let _ = Command::new("kill").arg(pid.to_string()).status();
    }
}

// "fast" (default) or "light"; start.sh reads it
fn mode_file() -> PathBuf {
    home().join("Library/Application Support/Qwen4/mode")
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
            let chat = MenuItem::with_id(app, "chat", "聊天", true, Some("CmdOrCtrl+1"))?;
            let agent = MenuItem::with_id(app, "agent", "Agent（dsh＋billion-context）", true, Some("CmdOrCtrl+2"))?;
            menu.append(&Submenu::with_items(app, "頁面", true, &[&chat, &agent])?)?;
            // numbers are this machine's measurements (REPORT.md)
            let fast = MenuItem::with_id(app, "fast", "最快：全放 GPU（約 15 GiB，約 20 tok/s）", true, None::<&str>)?;
            let light = MenuItem::with_id(app, "light", "省記憶體：2 GiB 專家快取（約 5.6 GiB，約 5 tok/s）", true, None::<&str>)?;
            menu.append(&Submenu::with_items(app, "模式", true, &[&fast, &light])?)?;
            Ok(menu)
        })
        .on_menu_event(|app, event| {
            let id = event.id().as_ref();
            if id == "chat" || id == "agent" {
                if let Some(win) = app.get_webview_window("main") {
                    let _ = win.navigate(Url::parse(if id == "chat" { PAGE } else { AGENT }).unwrap());
                }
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
        .invoke_handler(tauri::generate_handler![agent_run, agent_stop])
        .setup(|app| {
            boot(app.get_webview_window("main").expect("main window"));
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("tauri app")
        .run(|_app, event| {
            if let RunEvent::Exit = event {
                agent_stop();
                let _ = Command::new(res().join("stop.sh")).status();
            }
        });
}
