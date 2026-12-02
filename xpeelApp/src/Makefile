TOP=../..
include $(TOP)/configure/CONFIG

# Example IOC binary for the XPeel (asyn + StreamDevice)
PROD_IOC = xpeel
DBD += xpeel.dbd

xpeel_DBD += base.dbd
xpeel_DBD += asyn.dbd
xpeel_DBD += drvAsynIPPort.dbd
xpeel_DBD += drvAsynSerialPort.dbd
xpeel_DBD += stream.dbd

xpeel_SRCS += xpeel_registerRecordDeviceDriver.cpp
xpeel_SRCS_DEFAULT += xpeelMain.cpp

xpeel_LIBS += stream
# StreamDevice built with regex support (as at DLS) needs the PCRE library.
# Define PCRE in configure/RELEASE to link it.
ifdef PCRE
xpeel_LIBS += pcre
endif
xpeel_LIBS += asyn
xpeel_LIBS += $(EPICS_BASE_IOC_LIBS)

include $(TOP)/configure/RULES
