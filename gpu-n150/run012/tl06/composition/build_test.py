"""Reuse the unchanged display CPU oracle. Replace its output with an EGLImage."""
from pathlib import Path
import sys
s=Path('../display/rotate/cpu.c').read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
replace('#include "hostgl.h"', '#include "composition.h"')
replace('	for (int top=0; top<=1; top++) {', '''	PFNEGLCREATEIMAGEKHRPROC create =
	    (PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
	PFNEGLDESTROYIMAGEKHRPROC destroy =
	    (PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
	assert(create && destroy);
	const int preserve[] = {0x30D2, 1, EGL_NONE};
	EGLImageKHR image = create(d,ctx,0x30B1,(void *)(uintptr_t)tex[1],preserve);
	assert(image);
	struct n150_frame frame = {0};
	assert(n150_gl_init(&frame,image) == 0);
	assert(n150_gl_init(&frame,image) != 0);
	assert(n150_bind(&frame,NULL,d,NULL,0) != 0);
	assert(n150_present(&frame) != 0);
	/* A stale 16x16 source must retire behind the producer wait. */
	unsigned small;
	glGenTextures(1,&small);
	glBindTexture(GL_TEXTURE_2D,small);
	glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,16,16);
	EGLImageKHR stale = create(d,ctx,0x30B1,(void *)(uintptr_t)small,preserve);
	GLsync pending = glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);
	glFlush();
	assert(stale && pending);
	assert(n150_draw_image(&frame,&pass,stale,pending,true,true) < 0);
	assert(frame.phase == N150_DISCARDING && frame.fence && frame.src_rb && frame.src_fb);
	assert(n150_discard(&frame) == 1 && n150_gl_fini(&frame) < 0);
	assert(n150_present(&frame) < 0 && n150_draw(&frame,&pass,tex[0],true,true) < 0);
	void *foreign = eglCreateContext(d,cfg,ctx,version);
	assert(foreign && eglMakeCurrent(d,NULL,NULL,foreign));
	assert(n150_poll(&frame) < 0 && frame.phase == N150_DISCARDING && frame.fence);
	assert(eglMakeCurrent(d,NULL,NULL,ctx));
	int dropped = 0;
	for (int i=0; i<5000000 && !dropped; ++i)
		dropped = n150_poll(&frame);
	assert(dropped == N150_DROPPED && frame.phase == N150_FREE && !frame.fence);
	assert(!frame.src_rb && !frame.src_fb && n150_present(&frame) < 0);
	glDeleteSync(pending);
	assert(destroy(d,stale));
	glDeleteTextures(1,&small);
	puts("Resized source discarded after fence, foreign context blocked PASS");
	for (int top=0; top<=1; top++) {''')
replace('		glBindTexture(GL_TEXTURE_2D,tex[0]);', '''		assert(eglMakeCurrent(d,NULL,NULL,foreign));
		glBindTexture(GL_TEXTURE_2D,tex[0]);''')
replace('			assert(!n150_rotate_draw(&pass,tex[0],tex[1],top,otop));','''			assert(eglMakeCurrent(d,NULL,NULL,foreign));
			EGLImageKHR source = create(d,foreign,0x30B1,(void *)(uintptr_t)tex[0],preserve);
			assert(source);
			GLsync producer = glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);
			glFlush();
			assert(producer && !glGetError() && eglMakeCurrent(d,NULL,NULL,ctx));
			assert(n150_draw_image(&frame,&pass,source,NULL,top,otop) != 0);
			assert(n150_draw_image(&frame,&pass,image,producer,top,otop) != 0);
			assert(!n150_draw_image(&frame,&pass,source,producer,top,otop));
			assert(n150_draw(&frame,&pass,tex[0],top,otop) != 0);
			assert(n150_present(&frame) != 0);
			GLsync keep = frame.fence;
			assert(n150_discard(&frame) == 1 && n150_discard(&frame) == 1);
			assert(frame.phase == N150_DISCARDING && keep && keep == frame.fence);
			assert(n150_present(&frame) < 0 && n150_gl_fini(&frame) < 0);
			int cancel = 0;
			for (int i=0; i<5000000 && !cancel; ++i)
				cancel = n150_poll(&frame);
			assert(cancel == N150_DROPPED && frame.phase == N150_FREE && !frame.fence);
			assert(!frame.src_fb && !frame.src_rb && n150_present(&frame) < 0);
			assert(!n150_draw_image(&frame,&pass,source,producer,top,otop));
			assert(n150_gl_fini(&frame) != 0);
			int result = 0;
			for (int i=0; i<5000000 && !result; ++i)
				result = n150_poll(&frame);
			assert(result == 1 && frame.phase == N150_READY && !frame.fence);
			assert(!frame.src_fb && !frame.src_rb);
			glDeleteSync(producer);
			assert(destroy(d,source));
			assert(n150_draw(&frame,&pass,tex[0],top,otop) != 0);
			assert(n150_present(&frame) != 0); /* no X connection */
			assert(!n150_discard(&frame));''')
replace('	n150_rotate_fini(&pass);\n	n150_rotate_fini(&pass);','''	assert(!n150_gl_fini(&frame));
	assert(destroy(d,image));
	assert(eglDestroyContext(d,foreign));
	puts("Shared EGL contexts, producer wait, GLsync cancellation, redraw and teardown PASS");

	/* Additional negative cases after the XCB wire test. */
	xcb_connection_t *c = (xcb_connection_t *)&frame;
	struct n150_frame held = { .phase=N150_PRESENT, .selector=11,
	    .window=21,.pixmap=22,.serial=9,.connection=c };
	xcb_present_idle_notify_event_t e = { .response_type=35, .extension=128,
	    .event_type=2,.event=11,.window=21,.pixmap=22,.serial=9 };
	assert(!n150_idle(&held,NULL,128,&e));
	assert(!n150_idle(&held,c,129,&e));
	e.event_type = 1;
	assert(!n150_idle(&held,c,128,&e));
	e.event_type = 2;
	e.serial = 8;
	assert(!n150_idle(&held,c,128,&e));
	e.serial = 9;
	e.event = 12;
	assert(!n150_idle(&held,c,128,&e));
	e.event = 11;
	e.pixmap = 23;
	assert(!n150_idle(&held,c,128,&e));
	e.pixmap = 22;
	assert(held.phase == N150_PRESENT);
	assert(n150_discard(&held) < 0);
	assert(n150_idle(&held,c,128,&e));
	assert(!n150_idle(&held,c,128,&e));
	puts("Present IdleNotify correlation only PASS");
	n150_rotate_fini(&pass);
	n150_rotate_fini(&pass);''')
replace('int main(void)\n{', '#include "wire.h"\nint main(void)\n{\n\twire_test();')
Path(sys.argv[1]).write_text(s)
