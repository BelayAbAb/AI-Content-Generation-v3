.PHONY: film validate test clean-cache
film:
	python pipeline/run.py
validate:
	python pipeline/script.py
test:
	pytest -q
clean-cache:
	python -c "import shutil; shutil.rmtree('.cache', ignore_errors=True)"
