TOP=..
include $(TOP)/configure/CONFIG
TARGETS = $(CONFIG_TARGETS)
TARGETS += $(subst ../,,$(wildcard $(CONFIG)/os/CONFIG*))
include $(TOP)/configure/RULES
