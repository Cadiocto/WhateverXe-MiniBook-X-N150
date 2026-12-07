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
MAPFILES        += ddi i2c

.KEEP_STATE:

def:            $(DEF_DEPS)
all:            $(ALL_DEPS)
clean:          $(CLEAN_DEPS)
clobber:        $(CLOBBER_DEPS)
install:        $(INSTALL_DEPS)

include $(UTSBASE)/Makefile.mapfile
include $(UTSBASE)/intel/Makefile.targ
