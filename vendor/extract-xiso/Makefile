CC ?= cc
CFLAGS ?= -O2
BUILD_DIR := build
TARGET := $(BUILD_DIR)/extract-xiso
OS_DEFINE := -D__$(shell uname -s | tr '[:lower:]' '[:upper:]')__

.PHONY: all clean

all: $(TARGET)

$(TARGET): extract-xiso.c | $(BUILD_DIR)
	$(CC) $(OS_DEFINE) $(CFLAGS) -o $@ $<

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

clean:
	rm -rf $(BUILD_DIR)
