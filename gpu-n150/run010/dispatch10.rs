// Memory-only adapter for unmodified slices of the pinned illumos-drm tree.
// No file descriptors or syscall boundary. The ABI test uses explicit tokens.
use std::ffi::c_void;
use std::ptr::NonNull;
use std::cell::RefCell;
pub mod ioc;
type Perm = u32;
include!("lookup.inc");
#[derive(Debug,PartialEq,Eq)]
pub enum Errno { EFAULT, EINVAL, ENOTTY, ENXIO }
type CloneId = u32;
struct Sleepable;
pub struct IoctlArg<'a>(&'a Sleepable);
impl IoctlArg<'_> {
    fn raw(&self) -> isize { 0x1000 }
    fn mode(&self) -> i32 { let _context = self.0; 0 }
}
include!("arg.inc");
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
enum Case { Zero, One, Unknown, CopyIn, Put, CopyOut, NoFile, BadToken }
struct Memory {
    packet: [u8; 255],
    case: Case,
    answer: i32,
    calls: usize,
    input: usize,
    output: usize,
}
thread_local! {
    static MEM: RefCell<Memory> = RefCell::new(Memory{
        packet:[0;255],case:Case::Zero,answer:-1,calls:0,input:0,output:0});
}
mod sys {
    use super::*;
    pub unsafe fn ddi_copyin(src:*const c_void, dst:*mut c_void, n:usize, _:i32)->i32 {
        MEM.with(|state| {
            let mut m=state.borrow_mut();
            if m.case==Case::CopyIn { return -1; }
            let start=(src as usize).checked_sub(0x1000).unwrap();
            let bytes=&m.packet[start..start+n];
            unsafe { std::ptr::copy_nonoverlapping(bytes.as_ptr(),dst.cast(),n); }
            m.input+=n;
            0
        })
    }
    pub unsafe fn ddi_copyout(src:*const c_void, dst:*mut c_void, n:usize, _:i32)->i32 {
        MEM.with(|state| {
            let mut m=state.borrow_mut();
            if m.case==Case::CopyOut { return -1; }
            assert_eq!(dst as usize,0x1000);
            let bytes=unsafe {std::slice::from_raw_parts(src.cast::<u8>(),n)};
            assert_eq!(bytes,&m.packet[..n]);
            m.output+=n;
            0
        })
    }
}
unsafe fn provider(_:(), data:*mut c_void,_:*mut u8)->i32 {
    let packet=unsafe {std::slice::from_raw_parts(data.cast::<u8>(),16)};
    let param=i32::from_ne_bytes(packet[0..4].try_into().unwrap());
    let token=u64::from_ne_bytes(packet[8..16].try_into().unwrap());
    MEM.with(|state|{
        let mut m=state.borrow_mut();
        m.calls+=1;
        if param!=10 { return -22; } // I915_PARAM_HAS_BSD, unsupported selector otherwise
        if token!=0x5a5a_a5a5_1234_5678 || m.case==Case::Put { return -14; }
        m.answer=if m.case==Case::Zero {0} else {1};
        0
    })
}
fn from_neg(r:i32)->Result<(),Errno> {
    match r {0=>Ok(()),-14=>Err(Errno::EFAULT),-22=>Err(Errno::EINVAL),_=>panic!()}
}
struct Desc {func:Option<unsafe fn((),*mut c_void,*mut u8)->i32>}
struct DevCore(u32);
impl DevCore {
    fn desc(&self,cmd:u32)->Option<Desc> {
        (self.0==cmd).then_some(Desc{func:Some(provider)})
    }
    fn file(&self,id:u32)->Option<NonNull<u8>> { (id==1).then_some(NonNull::dangling()) }
    fn ddev(&self) {}
}
mod ctxt {
    use super::*;
    pub fn with_frame<F:FnOnce()->i32>(_:NonNull<DevCore>, cmds:(u32,u32), _: &IoctlArg<'_>,
                                       _: &Sleepable, f:F)->Result<i32,Errno> {
        assert!(same_number(cmds.0,cmds.1));
        Ok(f())
    }
}
struct CDriver {core:NonNull<DevCore>}
impl CDriver {
    fn core(&self)->&DevCore { unsafe { self.core.as_ref() } }
    // CALL_BODY
}

fn main() {
    assert_eq!(std::mem::size_of::<usize>(),8);
    let code=u32::from_str_radix(&std::env::args().nth(1).unwrap(),16).unwrap();
    assert!(matches!(code,0xc0106446|0x80106446));
    let table=[DriverIoctl{cmd:code,perm:32}];
    assert!(lookup_driver(&table,code^1).is_none());
    assert!(lookup_driver(&table,code^0x100).is_none());
    let mut device=DevCore(code);
    let driver=CDriver{core:NonNull::from(&mut device)};
    let context=Sleepable;
    let arg=IoctlArg(&context);
    let mut total=0;
    for client in [ioc::drm_iow::<[u8;16]>(0x46),ioc::drm_iowr::<[u8;16]>(0x46)] {
        for size in [8,16,24,255] {
            let cmd=ioc::with_size(client,size);
            let entry=lookup_driver(&table,cmd).unwrap();
            let out=cmd&code&ioc::IOC_OUT!=0;
            for case in [Case::Zero,Case::One,Case::Unknown,Case::CopyIn,Case::Put,
                         Case::CopyOut,Case::NoFile,Case::BadToken] {
                MEM.with(|state|{
                    let mut m=state.borrow_mut();
                    *m=Memory{packet:[0x73;255],case,answer:-1,calls:0,input:0,output:0};
                    let param:i32=if case==Case::Unknown {-1} else {10};
                    m.packet[0..4].copy_from_slice(&param.to_ne_bytes());
                    let token:u64=if case==Case::BadToken {0} else {0x5a5a_a5a5_1234_5678};
                    m.packet[8..16].copy_from_slice(&token.to_ne_bytes());
                });
                let file=if case==Case::NoFile {0} else {1};
                let rc=driver.call(file,entry,cmd,&arg,&context);
                let before=matches!(case,Case::CopyIn|Case::NoFile);
                let nested=!before && size>=16 && !matches!(case,Case::Unknown|Case::Put|Case::BadToken);
                let expected=match case {
                    Case::NoFile=>Err(Errno::ENXIO),
                    Case::Unknown=>Err(Errno::EINVAL),
                    _ if !nested || (out && case==Case::CopyOut)=>Err(Errno::EFAULT),
                    _=>Ok(())
                };
                assert_eq!(rc,expected);
                MEM.with(|state|{
                    let m=state.borrow();
                    assert_eq!(m.calls,usize::from(!before));
                    assert_eq!(m.answer,if !nested {-1} else if case==Case::Zero {0} else {1});
                    assert_eq!(m.input,if before {0} else {size});
                    assert_eq!(m.output,if out && rc.is_ok(){size}else{0});
                    println!("{code:08x} {cmd:08x} {case:?} {rc:?} {} {} {} {}",
                             m.input,m.output,m.calls,m.answer);
                });
                total+=1;
            }
        }
    }
    assert_eq!(total,64);
    println!("PASS {code:08x} 64 cases and 2 lookup rejections, no device");
}
