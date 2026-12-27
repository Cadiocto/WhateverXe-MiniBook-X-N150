// SPDX-License-Identifier: MIT
type Handle = *mut c_void;
type Slot = *mut Handle;
unsafe extern "C" {
    fn fixture_type(i:u32) -> u32;
    fn fixture_trim(cb:unsafe extern "C" fn(Handle,Handle,i64,usize,Handle,Slot,Handle,Slot))
        -> Handle;
}
fn main() {
    let c=Arc::new(Core{stats:Stats::default(),dev:Dev,map_gate:MapGate(AtomicU32::new(0)),
        #[cfg(feature="npe-revoke")] live:Lock(std::sync::Mutex::new(LiveMaps{head:None})),
        marker:std::marker::PhantomData});
    let obj=GemRef(Arc::new(Inner{core:c.clone(),maps:Maps,obj:()}));
    let weak=Arc::downgrade(&obj.0);
    let z=ptr::null_mut();
    unsafe {
        let [access,prot,lock,unlock]=[0,1,2,3].map(|i|fixture_type(i));
        assert_eq!([access,prot,lock,unlock],[0,1,2,3]);
        assert_eq!([sys::DEVMAP_LOCK,sys::DEVMAP_UNLOCK],[lock,unlock]);
        let a=fixture_handle(0,z,4096,12288);
        let p=record(obj,a,4096,4096,12288,&Sleepable).unwrap().as_ptr().cast();
        assert_eq!(fixture_handle(0,p,4096,12288),a);
        let observed=[access,prot].map(|mode|access_cb::<()>(a,p,4096,4096,mode,0));
        println!("C enum ACCESS={} PROT={} -> Rust callback {:?}",access,prot,observed);
        if HISTORICAL {
            assert_eq!(observed,[6,0]);
            unmap_cb::<()>(a,p,4096,12288,z,ptr::null_mut(),z,ptr::null_mut());
            assert_eq!(weak.strong_count(),0);
            return;
        }
        assert_eq!(observed,[0,6]);
        assert_eq!([access,prot,lock,unlock],DDI_TYPES);
        let b=fixture_handle(1,z,4096,12288);
        let d=fixture_handle(2,z,4096,12288);
        let (mut child,mut sibling)=(z,z);
        assert_eq!(dup_cb::<()>(a,p,b,&mut child),0);
        assert_eq!(dup_cb::<()>(a,p,d,&mut sibling),0);
        assert_eq!(fixture_handle(2,sibling,4096,12288),d);
        assert_eq!(fixture_handle(1,child,4096,12288),b);
        assert_eq!(weak.strong_count(),3);
        // Keep the cookie but lose its private owner. Never pass the wrong
        // pointer to a Rust callback. Gate must reject before devmap_unload.
        assert_eq!(fixture_handle(1,z,4096,12288),b);
        let sweep=|veto:i32, tries:i32, successes:i32| {
            fixture_error(veto);
            let before=(fixture_result(1),fixture_result(0));
            let rc=c.revoke_mappings();
            #[cfg(feature="npe-revoke")] {
                assert_eq!(rc,Err(if veto!=0 {Errno::EIO} else {Errno::EBUSY}));
                assert_eq!((fixture_result(1)-before.0,fixture_result(0)-before.1),
                    (tries,successes));
            }
            #[cfg(not(feature="npe-revoke"))] {
                assert_eq!(rc,Ok(false));
                assert_eq!((fixture_result(1),fixture_result(0)),(0,0));
            }
        };
        // Failure before or after a busy entry must still be EIO.
        sweep(1,2,1);
        sweep(3,2,1);
        assert_eq!(access_cb::<()>(d,sibling,4096,4096,access,0),5);
        let mut late=p;
        let mut unused=0u32;
        let next=ptr::from_mut(&mut unused).cast();
        assert_eq!(dup_cb::<()>(a,p,next,&mut late),5);
        assert!(late.is_null());
        // Actual C head callback calls the Rust partial unmap while the
        // old geometry is still visible, then reduces the same handle.
        let tail=fixture_trim(unmap_cb::<()>);
        assert_eq!(weak.strong_count(),3);
        assert_eq!(c.stats.mappings.load(Ordering::Acquire),3);
        assert_eq!(UNLOAD.load(Ordering::Acquire),1);
        assert_eq!(WARN.load(Ordering::Acquire),1);
        assert_eq!(access_cb::<()>(a,tail,4096,4096,access,0),6);
        assert_eq!(access_cb::<()>(a,tail,8192,4096,access,0),5);
        sweep(0,2,2);
        unmap_cb::<()>(d,sibling,4096,12288,z,ptr::null_mut(),z,ptr::null_mut());
        unmap_cb::<()>(a,tail,8192,8192,z,ptr::null_mut(),z,ptr::null_mut());
        sweep(0,0,0);
        assert_eq!(weak.strong_count(),1);
        assert_eq!(c.stats.mappings.load(Ordering::Acquire),1);
        // Only Gate's real final callback with the original identity may
        // retire the last piece. A successful unload alone cannot do so.
        assert_eq!(fixture_handle(1,child,4096,12288),b);
        assert_eq!(c.revoke_mappings(),Ok(false));
        assert_eq!(weak.strong_count(),1);
        unmap_cb::<()>(b,child,4096,12288,z,ptr::null_mut(),z,ptr::null_mut());
        assert_eq!(weak.strong_count(),0);
        assert_eq!(c.stats.mappings.load(Ordering::Acquire),0);
        assert!(c.stop() && c.stop());
        #[cfg(feature="npe-revoke")] assert!(c.live.lock().head.is_none());
        let totals=(fixture_result(1),fixture_result(0));
        assert_eq!(totals,if cfg!(feature="npe-revoke"){(7,5)}else{(0,0)});
        println!("lost child owner + mixed EBUSY/EIO + c893 head trim: {} attempts {} completions, refs 3 -> 1 -> 0 PASS",
            fixture_result(1),fixture_result(0));
    }
}
