PYTHON ?= python3
GO ?= go
JAVAC ?= javac
JAVA ?= java

.PHONY: test-python test-go test-java demo-python demo-mcp demo-go demo-java test-all

test-python:
	PYTHONPATH=python/src $(PYTHON) -m unittest discover -s python/tests -v

demo-python:
	PYTHONPATH=python/src $(PYTHON) python/examples/quickstart.py

demo-mcp:
	PYTHONPATH=python/src $(PYTHON) python/examples/mcp_software_agent.py

test-go:
	cd go && $(GO) test -v ./...

demo-go:
	cd go && $(GO) run ./cmd/quickstart

test-java:
	mkdir -p java/out
	$(JAVAC) -d java/out java/src/main/java/dev/agentharness/*.java java/src/test/java/dev/agentharness/*.java
	$(JAVA) -ea -cp java/out dev.agentharness.AgentHarnessTest

demo-java: test-java
	$(JAVA) -cp java/out dev.agentharness.QuickstartMain

test-all: test-python test-go test-java
