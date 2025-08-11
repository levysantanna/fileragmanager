# FileRAGManager Makefile

PYTHON = python3
PIP = pip3
BUILD_DIR = build
INSTALL_DIR = /usr/local

.PHONY: all clean install uninstall test lint format

all: build

build: $(BUILD_DIR)
	$(PYTHON) setup.py build_ext --inplace

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

install: build
	$(PYTHON) setup.py install --prefix=$(INSTALL_DIR)
	install -d $(INSTALL_DIR)/share/fileragmanager
	install -d $(INSTALL_DIR)/share/applications
	install -m 644 resources/fileragmanager.desktop $(INSTALL_DIR)/share/applications/

uninstall:
	$(PYTHON) setup.py uninstall
	rm -f $(INSTALL_DIR)/share/applications/fileragmanager.desktop

clean:
	rm -rf $(BUILD_DIR)
	rm -rf *.egg-info
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -delete
	find . -name "*.so" -delete

test:
	$(PYTHON) -m pytest tests/ -v --cov=fileragmanager

lint:
	$(PYTHON) -m flake8 fileragmanager/ tests/
	$(PYTHON) -m mypy fileragmanager/

format:
	$(PYTHON) -m black fileragmanager/ tests/
	$(PYTHON) -m isort fileragmanager/ tests/

deps:
	$(PIP) install -r requirements.txt

dev-deps:
	$(PIP) install -r requirements.txt
	$(PIP) install -e .

run-gui:
	$(PYTHON) -m fileragmanager.gui

run-cli:
	$(PYTHON) -m fileragmanager.cli --help
