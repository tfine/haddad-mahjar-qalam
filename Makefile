.PHONY: build check serve clean

build:
	python3 scripts/build.py

check: build
	python3 scripts/check.py

serve: build
	python3 -m http.server 8000 --directory dist

clean:
	python3 scripts/build.py --clean

