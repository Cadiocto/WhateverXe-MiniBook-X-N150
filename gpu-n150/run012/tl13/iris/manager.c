/* SPDX-License-Identifier: MIT
 * Linux test for the actual Mesa cache lookup with a one-entry list.
 * No graphics device. Confirm identity before returning a cached manager.
 */
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <linux/kcmp.h>
#include <unistd.h>
#ifndef F_DUPFD_QUERY
#define F_DUPFD_QUERY 1027
#endif
#define DETECT_OS_LINUX 1
#define INTEL_USE_ELK 1
#define INTEL_PLATFORM_CHV 999
struct intel_device_info { int ver, platform, pci_device_id; };
struct iris_bufmgr {
   int fd;
   bool bo_reuse;
   struct intel_device_info devinfo;
};
static struct iris_bufmgr mgr;
static unsigned refs, locked, created, compares;
static bool unknown;
static void lock(void) { assert(!locked++); }
static void unlock_list(void) { assert(locked-- == 1); }
#define simple_mtx_lock(x) lock()
#define simple_mtx_unlock(x) unlock_list()
#define list_for_each_entry(type,iter,head,link) for (type *iter=&mgr;iter;iter=NULL)
#define list_addtail(link,head) assert(0)
static struct iris_bufmgr *iris_bufmgr_ref(struct iris_bufmgr *m)
{
   assert(locked && m==&mgr);
   ++refs;
   return m;
}
static bool intel_get_device_info_from_fd(int fd, struct intel_device_info *di, int v, int engine)
{
   (void)fd; (void)di; (void)v; (void)engine;
   assert(locked);
   ++created;
   return false;
}
static struct iris_bufmgr *iris_bufmgr_create(struct intel_device_info *di, int fd, bool reuse)
{
   (void)di; (void)fd; (void)reuse;
   assert(0);
}
#include "description.inc"
static int compare_open(int fd, int other)
{
   ++compares;
   return unknown ? -1 : os_same_file_description(fd,other);
}
#define os_same_file_description compare_open
#include "lookup.inc"

static void check(int fd, bool reuse, bool accept)
{
   unsigned before = refs;
   struct iris_bufmgr *found = iris_bufmgr_get_for_fd(fd,reuse);
   assert(found==(accept ? &mgr : NULL));
   assert(!locked && refs==before+(unsigned)accept && !created);
}

int main(void)
{
   int fd = open("/dev/null", O_RDWR);
   int second = open("/dev/null", O_RDWR);
   mgr.fd = dup(fd);
   assert(fd>=0 && second>=0 && mgr.fd>=0);
   mgr.devinfo.pci_device_id=0x46d4;
   mgr.bo_reuse=true;
   assert(compare_open(mgr.fd,fd)==0 && compare_open(mgr.fd,second)>0);
   compares=0;
   check(fd,true,true);
#ifdef BEFORE
   check(second,true,true);
   assert(dup2(second,fd)==fd);
   check(fd,true,true);
   assert(!compares);
   puts("Prior cache accepted independent open and same-number reopen");
#else
   check(second,true,false);
   unknown=true;
   check(fd,true,false);
   unknown=false;
   check(fd,false,false);
   assert(dup2(second,fd)==fd);
   check(fd,true,false);
   int alias=dup(mgr.fd);
   assert(alias>=0);
   check(alias,true,true);
   assert(!close(alias));
   mgr.devinfo.pci_device_id=0x1234;
   unsigned n=compares;
   check(second,true,true);
   assert(compares==n);
   puts("46D4 cache: dup accepted, distinct, unknown, reuse mismatch and reopen refused. Other device unchanged.");
#endif
   assert(!close(fd) && !close(second) && !close(mgr.fd));
   return 0;
}
