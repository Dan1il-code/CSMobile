use sha2::{Digest, Sha256};
use std::{ffi::{CStr, CString}, fs::File, io::Read, os::raw::{c_char,c_int}, panic::{catch_unwind,AssertUnwindSafe}, sync::Mutex};
static ERROR: Mutex<String> = Mutex::new(String::new());
static READY: Mutex<bool> = Mutex::new(false);
fn err(s: impl Into<String>) { if let Ok(mut e)=ERROR.lock(){*e=s.into();} }
unsafe fn cstr<'a>(p:*const c_char)->Result<&'a CStr,&'static str>{if p.is_null(){Err("null pointer")}else{Ok(CStr::from_ptr(p))}}
#[no_mangle] pub extern "C" fn dtac_abi_version()->u32{1}
#[no_mangle] pub extern "C" fn dtac_initialize()->c_int{
 match catch_unwind(||{let mut r=READY.lock().map_err(|_|"state lock poisoned")?;*r=true;Ok::<(),&str>(())}){
  Ok(Ok(()))=>{err("");0},Ok(Err(e))=>{err(e);1},Err(_)=>{err("panic caught");2}
 }
}
#[no_mangle] pub extern "C" fn dtac_verify_file_sha256(path:*const c_char, expected:*const c_char)->c_int{
 let result=catch_unwind(AssertUnwindSafe(||->Result<bool,String>{
  let p=unsafe{cstr(path)}.map_err(str::to_string)?.to_str().map_err(|_|"path is not UTF-8")?.to_owned();
  let x=unsafe{cstr(expected)}.map_err(str::to_string)?.to_str().map_err(|_|"hash is not UTF-8")?.to_ascii_lowercase();
  if x.len()!=64||!x.bytes().all(|b|b.is_ascii_hexdigit()){return Err("SHA-256 must contain 64 hex characters".into());}
  let mut f=File::open(p).map_err(|e|format!("open failed: {e}"))?;let mut h=Sha256::new();let mut b=[0u8;16384];
  loop{let n=f.read(&mut b).map_err(|e|format!("read failed: {e}"))?;if n==0{break;}h.update(&b[..n]);}
  Ok(format!("{:x}",h.finalize())==x)
 }));
 match result{Ok(Ok(true))=>{err("");1},Ok(Ok(false))=>{err("SHA-256 mismatch");0},Ok(Err(e))=>{err(e);-1},Err(_)=>{err("panic caught during hash check");-2}}
}
#[no_mangle] pub extern "C" fn dtac_record_event(level:u32,msg:*const c_char)->c_int{
 match catch_unwind(AssertUnwindSafe(||->Result<(),String>{
  let s=unsafe{cstr(msg)}.map_err(str::to_string)?.to_str().map_err(|_|"message is not UTF-8")?;
  if s.len()>2048{return Err("message too long".into());}
  let tag=match level{0=>"INFO",1=>"NOTICE",2=>"WARN",_=>"SECURITY"};println!("[DTAC][{tag}] {s}");Ok(())
 })){Ok(Ok(()))=>0,Ok(Err(e))=>{err(e);1},Err(_)=>{err("panic caught while logging");2}}
}
#[no_mangle] pub extern "C" fn dtac_last_error()->*const c_char{
 thread_local!{static BUF:std::cell::RefCell<CString>=std::cell::RefCell::new(CString::new("").unwrap());}
 let s=ERROR.lock().map(|e|e.clone()).unwrap_or_else(|_|"error lock poisoned".into());
 BUF.with(|b|{*b.borrow_mut()=CString::new(s.replace('\0'," ")).unwrap_or_else(|_|CString::new("unknown error").unwrap());b.borrow().as_ptr()})
}
#[no_mangle] pub extern "C" fn dtac_shutdown(){if let Ok(mut r)=READY.lock(){*r=false;}}