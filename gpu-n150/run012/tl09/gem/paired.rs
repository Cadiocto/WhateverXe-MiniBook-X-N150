// Memory fixture for linking the actual C AS checks to the GEM callbacks.
#[derive(Debug,PartialEq,Eq)]
struct Errno(i32);
impl Errno {
    const EINVAL: Self = Self(22);
    const EIO: Self = Self(5);
    const EBUSY: Self = Self(16);
    fn get(&self) -> i32 { self.0 }
}
struct Lock<T>(std::sync::Mutex<T>);
impl<T> Lock<T> {
    fn lock(&self) -> std::sync::MutexGuard<'_,T> { self.0.lock().unwrap() }
    fn try_lock(&self) -> Option<std::sync::MutexGuard<'_,T>> { self.0.try_lock().ok() }
}
unsafe extern "C" {
    fn fixture_handle(i:i32, owner:*mut c_void, offset:i64, len:usize) -> *mut c_void;
    fn fixture_error(mode:i32);
    fn fixture_result(which:i32) -> i32;
    fn fixture_run() -> i32;
}
fn main() {
    let c=Arc::new(Core{stats:Stats::default(),dev:Dev,map_gate:MapGate(AtomicU32::new(0)),
        #[cfg(feature="npe-revoke")] live:Lock(std::sync::Mutex::new(LiveMaps{head:None})),
        marker:std::marker::PhantomData});
    let obj=GemRef(Arc::new(Inner{core:c.clone(),maps:Maps,obj:()}));
    let weak=Arc::downgrade(&obj.0);
    let z=ptr::null_mut();
    unsafe {
        assert_eq!(fixture_run(),0);
        let a=fixture_handle(0,z,4096,12288);
        let b=fixture_handle(1,z,4096,12288);
        let d=fixture_handle(2,z,12288,4096);
        let p=record(obj,a,4096,4096,12288,&Sleepable).unwrap().as_ptr().cast();
        assert_eq!(fixture_handle(0,p,4096,12288),a);
        assert_eq!(access_cb::<()>(a,p,4096,4096,1,0),0);
        let mut child=z;
        assert_eq!(dup_cb::<()>(a,p,b,&mut child),0);
        assert_eq!(fixture_handle(1,child,4096,12288),b);
        assert_eq!(weak.strong_count(),2);
        // Keep a creator pending across closure. No AS operation is safe yet.
        let permit=c.map_gate.enter().unwrap();
        assert!(!c.stop());
        assert_eq!(fixture_result(1),0);
        drop(permit);
        #[cfg(feature="npe-revoke")] {
            let _locked=c.live.lock();
            assert_eq!(c.revoke_mappings(),Err(Errno::EBUSY));
            assert_eq!(fixture_result(1),0);
        }
        // A veto from the child must not prevent the parent's unload.
        fixture_error(2);
        assert!(!c.stop());
        println!("STOP before munmap, parent and fork attempts={} completed={}",
            fixture_result(1),fixture_result(0));
        #[cfg(feature="npe-revoke")] {
            assert_eq!((fixture_result(1),fixture_result(0)),(2,1));
            assert_eq!(c.revoke_mappings(),Err(Errno::EIO));
        }
        #[cfg(not(feature="npe-revoke"))] assert_eq!(fixture_result(1),0);
        assert_eq!(access_cb::<()>(a,p,4096,4096,1,0),5);
        assert_eq!(access_cb::<()>(b,child,4096,4096,3,0),0);
        fixture_error(0);
        let (mut l,mut r)=(z,z);
        unmap_cb::<()>(a,p,8192,4096,a,&mut l,d,&mut r);
        assert_eq!(weak.strong_count(),3);
        assert_eq!(fixture_handle(0,l,4096,4096),a);
        assert_eq!(fixture_handle(2,r,12288,4096),d);
        let before=fixture_result(0);
        assert!(!c.stop());
        assert_eq!(fixture_result(0)-before, if cfg!(feature="npe-revoke"){3}else{0});
        unmap_cb::<()>(d,r,12288,4096,z,ptr::null_mut(),z,ptr::null_mut());
        unmap_cb::<()>(a,l,4096,4096,z,ptr::null_mut(),z,ptr::null_mut());
        let before=fixture_result(0);
        assert!(!c.stop());
        assert_eq!(fixture_result(0)-before, if cfg!(feature="npe-revoke"){1}else{0});
        assert_eq!(weak.strong_count(),1);
        unmap_cb::<()>(b,child,4096,12288,z,ptr::null_mut(),z,ptr::null_mut());
        assert_eq!(weak.strong_count(),0);
        assert!(c.stop());
        #[cfg(feature="npe-revoke")] assert!(c.live.lock().head.is_none());
        println!("parent, fork, split, veto, final unmap and linkage PASS");
    }
}
