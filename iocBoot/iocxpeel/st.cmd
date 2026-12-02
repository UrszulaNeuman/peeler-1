#!../../bin/linux-x86_64/xpeel
#
# Example IOC for the Azenta Automated Plate Seal Remover (XPeel),
# connected via a serial terminal server (e.g. Moxa).
#
# The terminal-server port must be set to 9600 baud, 8N1, no flow control.
#
# Override any of these from the environment, e.g.
#   XPEEL_HOST=172.23.1.2:4001 ./st.cmd

< envPaths

epicsEnvSet("P",          "$(P=BL99I-EA-XPEEL-01:)")
epicsEnvSet("XPEEL_HOST", "$(XPEEL_HOST=127.0.0.1:4001)")

cd "$(TOP)"

dbLoadDatabase "dbd/xpeel.dbd"
xpeel_registerRecordDeviceDriver pdbbase

epicsEnvSet("STREAM_PROTOCOL_PATH", "$(TOP)/db")

# --- Terminal server (TCP) --------------------------------------------------
drvAsynIPPortConfigure("XPEEL", "$(XPEEL_HOST)", 0, 0, 0)

# --- Or, for a local serial port, use this instead ----------------------------
#drvAsynSerialPortConfigure("XPEEL", "/dev/ttyUSB0", 0, 0, 0)
#asynSetOption("XPEEL", 0, "baud",   "9600")
#asynSetOption("XPEEL", 0, "bits",   "8")
#asynSetOption("XPEEL", 0, "parity", "none")
#asynSetOption("XPEEL", 0, "stop",   "1")
#asynSetOption("XPEEL", 0, "clocal", "Y")
#asynSetOption("XPEEL", 0, "crtscts","N")

# Uncomment to log all traffic to/from the peeler
#asynSetTraceMask("XPEEL", 0, ERROR|DRIVER)
#asynSetTraceIOMask("XPEEL", 0, ESCAPE)

dbLoadRecords("db/xpeel.template", "P=$(P),PORT=XPEEL")

cd "$(TOP)/iocBoot/$(IOC)"
iocInit
