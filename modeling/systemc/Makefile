# Build the SystemC model.   make          ->  ./pipeline
#                            make run      ->  the average page, both ways of speaking
#                            make compare  ->  model against the 50 captures on the Pi
# SystemC elsewhere:   make SYSTEMC_HOME=/path/to/systemc
SYSTEMC_HOME ?= /usr/local/systemc-3.0.2
LIBDIR := $(firstword $(wildcard $(SYSTEMC_HOME)/lib-linux64 $(SYSTEMC_HOME)/lib-linux-aarch64 \
                                 $(SYSTEMC_HOME)/lib64 $(SYSTEMC_HOME)/lib))
CXXFLAGS = -std=c++17 -O2 -Wall -I$(SYSTEMC_HOME)/include
LDLIBS   = -L$(LIBDIR) -Wl,-rpath,$(LIBDIR) -lsystemc

pipeline: pipeline.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ $(LDLIBS)

run: pipeline
	./pipeline params_pi.txt
	./pipeline params_pi.txt mode=sequential

compare: pipeline
	../../.venv/bin/python compare.py

clean:
	rm -f pipeline

.PHONY: run compare clean
