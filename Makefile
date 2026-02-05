.PHONY: setup install test test-basic test-durability bench server clean help

help:
	@echo "NoSQL KV Store - Available commands:"
	@echo ""
	@echo "  make setup          - Install dependencies"
	@echo "  make install        - Alias for setup"
	@echo "  make test           - Run all tests"
	@echo "  make test-basic     - Run basic tests only"
	@echo "  make test-durability - Run durability tests only"
	@echo "  make bench          - Run benchmarks"
	@echo "  make server         - Start a single server on port 5001"
	@echo "  make server-p       - Start multiple servers (5001, 5002, 5003) for cluster testing"
	@echo "  make clean          - Clean up data files and cache"
	@echo "  make help           - Show this help message"
	@echo ""

setup:
	@echo "Installing dependencies..."
	pip install -q -r requirements.txt
	@echo "✓ Setup complete"

install: setup

test:
	@echo "Running all tests..."
	python3 -m pytest -q tests/

test-basic:
	@echo "Running basic tests..."
	python3 -m pytest -q tests/test_basic.py -v

test-durability:
	@echo "Running durability tests..."
	python3 -m pytest -q tests/test_durability.py -v

bench:
	@echo "Running benchmarks..."
	python3 benchmarks/bench_write_throughput.py

server:
	@echo "Starting server on port 5001..."
	python3 app/server.py --host 127.0.0.1 --port 5001 --data data/data_5001.json --wal data/wal_5001.log

server-p:
	@echo "Starting 3 servers for cluster testing..."
	python3 app/server.py --port 5001 --data data/data_5001.json --wal data/wal_5001.log &
	sleep 1
	python3 app/server.py --port 5002 --data data/data_5002.json --wal data/wal_5002.log &
	sleep 1
	python3 app/server.py --port 5003 --data data/data_5003.json --wal data/wal_5003.log &
	@echo "Servers started on ports 5001, 5002, 5003"
	@echo "Run 'pkill -f app/server.py' to stop them"

clean:
	@echo "Cleaning up..."
	rm -rf data/*.json data/*.log __pycache__ .pytest_cache tests/__pycache__ benchmarks/__pycache__ app/__pycache__
	@echo "✓ Clean complete"
