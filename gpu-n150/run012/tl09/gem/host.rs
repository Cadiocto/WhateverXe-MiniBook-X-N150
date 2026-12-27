//! Linux only. Memory fixtures for the real GEM callback bodies.
#![allow(dead_code, unused_variables, non_camel_case_types)]
use std::{ptr::{self,NonNull},ffi::{c_void,c_int},sync::{Arc,atomic::*}};
mod sys {
    pub type devmap_cookie_t = *mut std::ffi::c_void;
    pub type offset_t = i64;
    pub type size_t = usize;
    pub type uint_t = u32;
    pub const DEVMAP_ACCESS:u32=1;
    pub const DEVMAP_LOCK:u32=2;
    pub const DEVMAP_UNLOCK:u32=3;
    pub mod errno { pub const ENXIO:i32=6; pub const EIO:i32=5; }
}
struct Fault { dhp:*mut c_void,pvtp:*mut c_void,off:i64,len:usize,type_:u32,rw:u32 }
impl Fault { fn default_access(&self)->i32 { assert_eq!(self.type_,3); 0 } }
struct Sleepable;
impl Sleepable { unsafe fn assume()->Self { Self } }
type KBox<T> = Box<T>; struct Alloc;
impl Alloc {
    fn new<T>(t:T,_:&Sleepable)->Box<T>{Box::new(t)}
    fn into_raw<T>(t:Box<T>)->*mut T{Box::into_raw(t)}
    unsafe fn from_raw<T>(p:*mut T)->Box<T>{unsafe{Box::from_raw(p)}}
}
fn dma_quarantined()->bool{false}
#[derive(Default)]
struct Stats { pending:AtomicU64, mappings:AtomicU64, faults:AtomicU64 }
struct Core { stats:Stats, dev:Dev, #[cfg(work)] map_gate:MapGate }
impl Core {
    #[cfg(A0)] fn publish(&self){}
    #[cfg(A1)] fn publish(&self,_:&Sleepable){}
    fn stop(&self)->bool {
        #[cfg(work)] { self.map_gate.seal(&self.stats.pending,&self.stats.mappings) }
        #[cfg(dev)] { false }
    }
}
struct Dev;
static WARN:AtomicU32=AtomicU32::new(0);
static UNLOAD:AtomicU32=AtomicU32::new(0);
impl Dev { fn warn(&self,_:std::fmt::Arguments){ WARN.fetch_add(1,Ordering::Relaxed); } }
struct Mapping { settled:bool, uoff:u64, len:usize }
impl Mapping {
    fn unload(&self,_:&Sleepable)->Result<(),i32>{
        assert_eq!((self.uoff,self.len),(4096,12288));
        UNLOAD.fetch_add(1,Ordering::Relaxed);
        Err(5)
    }
}
trait GemObject {
    fn mapped(&self,_:&Mapping,_:&Sleepable)->Result<(),i32>{Ok(())}
    fn access(&self,_:&Mapping,_:&Fault)->i32{0}
}
impl GemObject for () {}
struct Maps;
impl Maps {
    fn lock(&self)->Self{Self}
    fn remove<T>(&mut self,_:NonNull<T>){}
    unsafe fn insert<T>(&mut self,_:NonNull<T>){}
}
struct Inner<O>{core:Arc<Core>,maps:Maps,obj:O}
struct GemRef<O>(Arc<Inner<O>>);
impl<O> Clone for GemRef<O>{fn clone(&self)->Self{Self(self.0.clone())}}
impl<O> GemRef<O>{
    fn inner(&self)->&Inner<O>{&self.0}
    fn object(&self)->&O{&self.0.obj}
}
struct MapPriv<O>{next:AtomicPtr<Self>,obj:Option<GemRef<O>>,dhp:*mut c_void,uoff:u64,base:u64,len:usize,settled:AtomicBool}
impl<O> MapPriv<O>{fn mapping(&self,_:&GemRef<O>)->Mapping{Mapping{settled:true,uoff:self.uoff,len:self.len}}}
fn put_opt<T>(_t:Option<T>,_:&Sleepable){}
struct Error;
impl Error{fn get(&self)->i32{6}}
fn record<O:GemObject>(obj:GemRef<O>,dhp:*mut c_void,off:u64,base:u64,len:usize,ctx:&Sleepable)->Result<NonNull<MapPriv<O>>,Error>{
    let p=alloc_piece(obj,dhp,off,base,len,true,ctx);
    #[cfg(A0)] count_piece(unsafe{p.as_ref()},1);
    #[cfg(A1)] count_piece(unsafe{p.as_ref()},1,ctx);
    Ok(p)
}
fn admit_piece<O>(_:&mut Maps,_:&GemRef<O>,_:&Mapping,_:&Sleepable)->Result<(),i32>{Ok(())}
#[cfg(work)]
fn overlap(){
    let g=MapGate(AtomicU32::new(0));
    let second=MapGate(AtomicU32::new(0));
    let p=AtomicU64::new(0);
    let n=AtomicU64::new(0);
    let b=std::sync::Barrier::new(2);
    std::thread::scope(|s|{
        s.spawn(||{
            let _guard=g.enter().unwrap();
            b.wait(); b.wait();
            p.store(1,Ordering::Release);
        });
        b.wait(); assert!(!g.seal(&p,&n)); b.wait();
    });
    assert!(g.enter().is_none() && second.enter().is_some());
    assert!(!g.seal(&p,&n));
    p.store(0,Ordering::Release);
    assert!(g.seal(&p,&n));
    assert!(MapGate(AtomicU32::new(MapGate::CLOSED-1)).enter().is_none());
}
fn main(){
    #[cfg(work)] overlap();
    let c=Arc::new(Core{stats:Stats::default(),dev:Dev,#[cfg(work)] map_gate:MapGate(AtomicU32::new(0))});
    let obj=GemRef(Arc::new(Inner{core:c.clone(),maps:Maps,obj:()}));
    let weak=Arc::downgrade(&obj.0);
    let mut ids=[0u32;3];
    let [a,b,d]=ids.each_mut().map(|x|ptr::from_mut(x).cast::<c_void>());
    let p=record(obj,a,4096,4096,12288,&Sleepable).ok().unwrap().as_ptr().cast();
    let z=ptr::null_mut();
    let mut fork=p;
    unsafe {
        assert_eq!(access_cb::<()>(a,p,4096,4096,1,0),0);
        assert_eq!(dup_cb::<()>(a,p,b,&mut fork),0);
        assert_ne!(fork,p);
        assert!(!c.stop());
        assert_eq!(access_cb::<()>(a,p,4096,4096,3,0),0);
        let rc=access_cb::<()>(a,p,4096,4096,1,0);
        let mut late=p;
        let dup=dup_cb::<()>(a,p,d,&mut late);
        if cfg!(work) { assert_eq!((rc,dup,late),(5,5,z)); }
        else {
            assert_eq!((rc,dup),(0,0));
            unmap_cb::<()>(d,late,4096,12288,z,ptr::null_mut(),z,ptr::null_mut());
        }
        let (mut l,mut r)=(p,p);
        unmap_cb::<()>(a,p,8192,4096,a,&mut l,d,&mut r);
        assert_eq!(c.stats.mappings.load(Ordering::Acquire),3);
        assert_eq!(UNLOAD.load(Ordering::Acquire),cfg!(work) as u32);
        assert_eq!(WARN.load(Ordering::Acquire),cfg!(work) as u32);
        assert_eq!(access_cb::<()>(d,r,12288,4096,2,0),rc);
        unmap_cb::<()>(a,l,4096,4096,z,ptr::null_mut(),z,ptr::null_mut());
        unmap_cb::<()>(d,r,12288,4096,z,ptr::null_mut(),z,ptr::null_mut());
        assert!(!c.stop());
        assert_eq!(weak.strong_count(),1);
        unmap_cb::<()>(b,fork,4096,12288,z,ptr::null_mut(),z,ptr::null_mut());
        assert_eq!(weak.strong_count(),0);
        assert_eq!(c.stats.mappings.load(Ordering::Acquire),0);
        assert_eq!(c.stop(),cfg!(work));
        println!("post STOP fault={rc} dup={dup} split unload errors={} references 3 -> 1 -> 0 PASS",WARN.load(Ordering::Acquire));
    }
}
