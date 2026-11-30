.PHONY: build serve check clean

build:
	hugo --minify

serve:
	hugo server

check:
	rm -rf public-check
	hugo --destination public-check
	python3 scripts/check_site.py public-check
	npx html-validate "public-check/**/*.html"

clean:
	rm -rf public public-check resources
