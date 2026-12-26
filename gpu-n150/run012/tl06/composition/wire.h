// SPDX-License-Identifier: MIT
/* Test only, little-endian Linux host. The client uses unmodified libxcb and
 * libxcb-present. The peer acknowledges one request, rejects one and loses
 * transport on a third. No X server, device, framebuffer or network needed. */
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>
extern xcb_connection_t *xcb_connect_to_fd(int, void *);
extern void xcb_disconnect(xcb_connection_t *);
extern void *xcb_poll_for_event(xcb_connection_t *);

static void get_bytes(int fd, uint8_t *p, size_t n)
{
	while (n) {
		ssize_t got = read(fd, p, n);
		assert(got > 0);
		p += got;
		n -= (size_t)got;
	}
}

static void test_peer(int fd)
{
	uint8_t packet[256];
	get_bytes(fd, packet, 12);
	assert(packet[0] == 'l' && packet[2] == 11 && !packet[6] && !packet[8]);
	const uint8_t setup[40] = {
	    [0]=1, [2]=11, [6]=8, [15]=1, [16]=255, [17]=255,
	    [26]=255, [27]=255, [32]=32, [33]=32, [34]=8, [35]=255
	};
	assert(write(fd,setup,40) == 40);
	int submitted = 0;
	for (unsigned seq=1; seq<12; ++seq) {
		get_bytes(fd,packet,4);
		size_t n = 4U * (packet[2] + 256U * packet[3]);
		assert(n >= 4 && n <= sizeof(packet));
		get_bytes(fd,packet+4,n-4);
		uint8_t reply[32] = {1,0,seq};
		if (packet[0] == 98) {
			assert(n == 16 && !memcmp(packet+8,"Present",7));
			reply[8] = 1;
			reply[9] = 128;
		} else if (packet[0] == 128) {
			assert(packet[1] == 1 && n == 72);
			uint32_t ids[3];
			memcpy(ids,packet+4,sizeof(ids));
			++submitted;
			assert(ids[0] == 21 && ids[1] == 22 && ids[2] == (unsigned)submitted);
			if (submitted == 3)
				return; /* No reply. Consumer state unknown. */
			if (submitted == 1) {
				reply[0] = 0;
				reply[1] = 8; /* BadMatch */
				reply[8] = 1;
				reply[10] = 128;
			} else {
				/* XGE IdleNotify, queued before the synchronous reply. */
				reply[0] = 35;
				reply[1] = 128;
				reply[8] = 2;
				reply[12] = 11;
				reply[16] = 21;
				reply[20] = 2;
				reply[24] = 22;
			}
		} else {
			assert(packet[0] == 43 && n == 4); /* GetInputFocus barrier */
		}
		assert(write(fd,reply,32) == 32);
	}
	abort();
}

static void wire_test(void)
{
	int pair[2], status;
	assert(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));
	pid_t child = fork();
	assert(child >= 0);
	if (!child) {
		close(pair[0]);
		alarm(10);
		test_peer(pair[1]);
		close(pair[1]);
		_exit(0);
	}
	close(pair[1]);
	alarm(12);
	xcb_connection_t *c = xcb_connect_to_fd(pair[0],NULL);
	assert(c && !xcb_connection_has_error(c));
	struct n150_frame frame = {
	    .phase=N150_READY, .selector=11, .window=21, .pixmap=22, .connection=c
	};
	assert(n150_present(&frame) < 0 && frame.phase == N150_READY && frame.serial == 1);
	assert(!n150_discard(&frame) && frame.phase == N150_FREE);
	frame.phase = N150_READY; /* Another locally completed frame */
	assert(!n150_present(&frame) && frame.phase == N150_PRESENT && frame.serial == 2);
	assert(n150_discard(&frame) < 0);
	xcb_present_idle_notify_event_t *idle = xcb_poll_for_event(c);
	assert(idle && n150_idle(&frame,c,128,idle) && frame.phase == N150_FREE);
	free(idle);
	frame.phase = N150_READY;
	assert(n150_present(&frame) < 0 && frame.phase == N150_HOLD && frame.serial == 3);
	assert(n150_discard(&frame) < 0 && n150_unbind(&frame) < 0);
	xcb_disconnect(c);
	assert(waitpid(child,&status,0) == child && WIFEXITED(status) && !WEXITSTATUS(status));
	alarm(0);
	puts("libxcb Present socketpair: BadMatch discard, accepted IdleNotify, lost connection HOLD PASS");
}
