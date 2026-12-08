#
# CHUWI MiniBook X N150 native HID-over-I2C client.
#
UTSBASE = ../..

MODULE          = tp_iichid
OBJECTS         = $(TP_IICHID_OBJS:%=$(OBJS_DIR)/%)
ROOTMODULE      = $(ROOT_DRV_DIR)/$(MODULE)

include $(UTSBASE)/intel/Makefile.intel

ALL_TARGET      = $(BINARY)
INSTALL_TARGET  = $(BINARY) $(ROOTMODULE)
LDFLAGS         += -N drv/i2cnex

.KEEP_STATE:

def:            $(DEF_DEPS)
all:            $(ALL_DEPS)
clean:          $(CLEAN_DEPS)
clobber:        $(CLOBBER_DEPS)
install:        $(INSTALL_DEPS)

# This is a STREAMS input publisher. Its STREAMS entry points (WR, putnext,
# qprocson/qprocsoff and flushq) are kernel STREAMS interfaces, not part of
# the strict DDI/I2C mapfile set. Match the normal UTS link model used by
# existing STREAMS drivers such as ecpp; retain the explicit i2cnex dep.
include $(UTSBASE)/intel/Makefile.targ
