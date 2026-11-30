.PHONY: build serve check clean

build:
	hugo --minify

scholar:
	python3 scripts/fetch_scholar.py
	python3 scripts/build_publications.py

serve:
	hugo server

check:
	rm -rf public-check
	hugo --destination public-check
	python3 scripts/check_site.py public-check
	npx html-validate "public-check/**/*.html"

clean:
	rm -rf public public-check resources
