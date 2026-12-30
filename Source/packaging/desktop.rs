#![cfg_attr(target_os = "windows", windows_subsystem = "windows")]
use std::{
    io::{BufRead, BufReader}, path::{Path, PathBuf}, process::{Child, Command, Stdio},
    time::Duration, sync::mpsc,
};
use tauri::menu::MenuBuilder;

const NAME: &str = "PRODUCT_NAME";
const PAYROLL: bool = PRODUCT_PAYROLL;

#[cfg(windows)]
fn alert(msg: &str) {
    #[link(name="user32")]
    extern "system" {fn MessageBoxW(owner:isize, text:*const u16, title:*const u16, kind:u32) -> i32;}
    let text:Vec<u16>=msg.encode_utf16().chain([0]).collect();
    let title:Vec<u16>=NAME.encode_utf16().chain([0]).collect();
    // Both buffers are NUL-terminated and remain live until the synchronous dialog closes.
    unsafe {MessageBoxW(0,text.as_ptr(),title.as_ptr(),0x40);}
}
#[cfg(not(windows))]
fn alert(msg:&str) {eprintln!("{msg}");}

fn system_tool(tool:&str) -> Command {
    Command::new(PathBuf::from(std::env::var_os("SystemRoot").unwrap_or_else(||"C:\\Windows".into())).join(tool))
}
fn open(url: &str) {
    if system_tool("explorer.exe").arg(url).spawn().is_err() {alert(&format!("Open {url} in your browser."));}
}
fn accounts() {
    if let Some(profile)=std::env::var_os("USERPROFILE") {
        let file = PathBuf::from(profile).join(".payrunmirror").join("accounts.json");
        if file.is_file() && system_tool("System32\\notepad.exe").arg(&file).spawn().is_ok(){return}
    }
    alert("Open the accounts.json file in your user profile's .payrunmirror folder.");
}

fn launch(dir:&Path, data:&Path)->Result<(Child,u16),Box<dyn std::error::Error>> {
    std::fs::create_dir_all(data)?;
    let log=std::fs::File::create(data.join("startup.log"))?;
    let mut cmd=Command::new(dir.join("runtime/python.exe"));
    #[cfg(windows)] {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x08000000);
    }
    let mut child=cmd.current_dir(dir)
        .arg("-B").arg(dir.join("app/service.py"))
        .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::from(log)).spawn()?;
    let stdout=child.stdout.take().ok_or("No startup channel")?;
    let (send,recv)=mpsc::channel();
    std::thread::spawn(move||{
        for line in BufReader::new(stdout).lines().map_while(Result::ok) {
            if let Some(port)=line.strip_prefix("READY ").and_then(|s|s.parse::<u16>().ok()){
                let _=send.send(port);
            }
        }
    });
    match recv.recv_timeout(Duration::from_secs(120)){
        Ok(port) if port>0 =>Ok((child,port)),
        _=>{let _=child.kill();let _=child.wait();Err("Local service did not start.".into())}
    }
}

fn desktop(url:String)->tauri::Result<()> {
    tauri::Builder::default().setup(move |app|{
        let mut builder=MenuBuilder::new(app).text("browser","Open in browser");
        if PAYROLL { builder=builder.text("accounts","Account keys"); }
        let menu=builder.build()?;
        let allowed=url.clone();
        let browser=url.clone();
        tauri::WebviewWindowBuilder::new(app,"main",tauri::WebviewUrl::External(url.parse()?))
            .title(NAME).inner_size(1280.,850.).min_inner_size(480.,540.)
            .menu(menu)
            .on_menu_event(move |_,event|match event.id().as_ref(){
                "browser"=>open(&browser),
                "accounts" if PAYROLL=>accounts(),
                _=>()
            })
            .on_navigation(move |u| u.origin().ascii_serialization()==allowed || u.as_str().starts_with(&format!("blob:{allowed}/")))
            .build()?;
        Ok(())
    }).run(tauri::generate_context!())
}
fn main() {
    let dir=std::env::current_exe().expect("program path").parent().unwrap().to_owned();
    if !dir.join("app/service.py").is_file() {
        // Developer mode supports the separately started source server.
        let port=if PAYROLL{8787}else{8765};
        if std::net::TcpStream::connect(("127.0.0.1",port)).is_err(){
            alert("The installed files are missing. Reinstall the application, or start the source server for development.");
            return
        }
        let _=desktop(format!("http://127.0.0.1:{port}"));
        return
    }
    let local=PathBuf::from(std::env::var_os("LOCALAPPDATA").unwrap_or_default()).join(NAME);
    match launch(&dir,&local){
        Ok((mut child,port))=>{
            let url=format!("http://127.0.0.1:{port}");
            if std::env::args().any(|arg|arg=="--browser") || desktop(url.clone()).is_err(){
                open(&url);
                alert(&format!("{NAME} is running in your browser at {url}.\n\nKeep this dialog open while working. Choose OK to stop the app."));
            }
            drop(child.stdin.take());
            let _=child.wait();
        }
        Err(e)=>alert(&format!("Startup failed. {e}\nSee {}",local.join("startup.log").display()))
    }
}
